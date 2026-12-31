"""ClickUp to-do lists."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import ClickUpError
from .const import DOMAIN, SUBTASK_SEPARATOR
from .coordinator import (
    ClickUpConfigEntry,
    ClickUpCoordinator,
    ClickUpList,
    is_done,
)

PARALLEL_UPDATES = 1

# ClickUp stores a date without a time as 4 am in the time zone of its user.
NO_TIME = time(4, 0)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ClickUpConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one to-do list per ClickUp list."""
    coordinator = entry.runtime_data
    registry = er.async_get(hass)
    known: set[str] = set()

    @callback
    def follow_lists() -> None:
        """Add the new lists, remove the ones that are gone or not chosen."""
        if not coordinator.last_update_success:
            return
        current = set(coordinator.list_ids)
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.unique_id not in current:
                registry.async_remove(entity.entity_id)
        new = [i for i in coordinator.list_ids if i not in known]
        known.clear()
        known.update(current)
        if new:
            async_add_entities(ClickUpTodoList(coordinator, i) for i in new)

    follow_lists()
    entry.async_on_unload(coordinator.async_add_listener(follow_lists))


def due_from_clickup(value: str | int | None) -> date | datetime | None:
    """Convert a ClickUp date."""
    if not value:
        return None
    when = dt_util.as_local(dt_util.utc_from_timestamp(int(value) / 1000))
    return when.date() if when.time() == NO_TIME else when


def due_to_clickup(due: date | datetime | None) -> dict[str, Any]:
    """Convert a Home Assistant date."""
    if due is None:
        return {"due_date": None}
    if isinstance(due, datetime):
        return {"due_date": int(due.timestamp() * 1000), "due_date_time": True}
    when = datetime.combine(due, NO_TIME, dt_util.get_default_time_zone())
    return {"due_date": int(when.timestamp() * 1000), "due_date_time": False}


def _order(task: dict[str, Any]) -> float:
    try:
        return float(task.get("orderindex") or 0)
    except ValueError:
        return 0


class ClickUpTodoList(CoordinatorEntity[ClickUpCoordinator], TodoListEntity):
    """A ClickUp list.

    Tasks cannot be deleted from here on purpose: "Remove completed items" in
    Home Assistant would erase them in ClickUp too.
    """

    _attr_has_entity_name = True
    _attr_icon = "mdi:format-list-checks"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
        | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, coordinator: ClickUpCoordinator, list_id: str) -> None:
        """Link the entity to its list."""
        super().__init__(coordinator)
        self._list_id = list_id
        self._attr_unique_id = list_id
        self._last_name = list_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
            name="ClickUp",
            manufacturer="ClickUp",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://app.clickup.com",
        )

    @property
    def _list(self) -> ClickUpList | None:
        return self.coordinator.data.get(self._list_id)

    @property
    def name(self) -> str:
        """Return the name of the list, with its space if it is not unique."""
        if clickup_list := self._list:
            title = clickup_list.title
            same = [i for i in self.coordinator.data.values() if i.title == title]
            if len(same) > 1 and title != clickup_list.space:
                title = f"{clickup_list.space} {title}"
            self._last_name = title
        return self._last_name

    @property
    def available(self) -> bool:
        """Return if the list could be read."""
        return super().available and self._list is not None

    @property
    def todo_items(self) -> list[TodoItem] | None:
        """Return the tasks, each one followed by its subtasks."""
        if (clickup_list := self._list) is None:
            return None
        tasks = clickup_list.tasks
        children: dict[str | None, list[dict[str, Any]]] = {}
        for task in sorted(tasks.values(), key=_order):
            parent = task.get("parent")
            children.setdefault(parent if parent in tasks else None, []).append(task)

        items: list[TodoItem] = []

        def add(parent: str | None, prefix: str) -> None:
            for task in children.get(parent, []):
                summary = prefix + task["name"]
                items.append(
                    TodoItem(
                        uid=task["id"],
                        summary=summary,
                        status=(
                            TodoItemStatus.COMPLETED
                            if is_done(task)
                            else TodoItemStatus.NEEDS_ACTION
                        ),
                        due=due_from_clickup(task.get("due_date")),
                        description=(task.get("description") or "").strip() or None,
                    )
                )
                add(task["id"], summary + SUBTASK_SEPARATOR)

        add(None, "")
        return items

    def _require_list(self) -> ClickUpList:
        if (clickup_list := self._list) is None:
            raise HomeAssistantError("This ClickUp list is not available")
        return clickup_list

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create a task. "Task › Step" creates a step of an existing task."""
        self._require_list()
        name = (item.summary or "").strip()
        data: dict[str, Any] = {}
        # The longest matching task wins, so that steps of steps work too.
        for other in sorted(
            self.todo_items or [], key=lambda i: len(i.summary or ""), reverse=True
        ):
            prefix = f"{other.summary}{SUBTASK_SEPARATOR}"
            if other.status == TodoItemStatus.NEEDS_ACTION and name.startswith(prefix):
                data["parent"] = other.uid
                name = name[len(prefix) :].strip()
                break
        data["name"] = name
        if item.description:
            data["description"] = item.description
        if item.due:
            data |= due_to_clickup(item.due)
        try:
            await self.coordinator.client.create_task(self._list_id, data)
        except ClickUpError as err:
            raise HomeAssistantError(f"ClickUp: {err}") from err
        await self.coordinator.async_request_refresh()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Send only what changed to ClickUp."""
        clickup_list = self._require_list()
        old = next((i for i in self.todo_items or [] if i.uid == item.uid), None)
        if old is None or item.uid is None:
            raise HomeAssistantError("This task does not exist any more in ClickUp")
        task = clickup_list.tasks[item.uid]

        data: dict[str, Any] = {}
        if item.summary and item.summary != old.summary:
            prefix = (old.summary or "").removesuffix(task["name"])
            data["name"] = item.summary.removeprefix(prefix).strip()
        if (item.description or None) != old.description:
            data["description"] = item.description or " "
        if item.due != old.due:
            data |= due_to_clickup(item.due)
        completed = item.status == TodoItemStatus.COMPLETED
        if item.status is not None and item.status != old.status:
            status = clickup_list.done_status if completed else clickup_list.open_status
            if status is None:
                raise HomeAssistantError("This ClickUp list has no matching status")
            data["status"] = status
        if not data:
            return

        try:
            updated = await self.coordinator.client.update_task(item.uid, data)
        except ClickUpError as err:
            raise HomeAssistantError(f"ClickUp: {err}") from err
        if "status" in data:
            if completed:
                self.coordinator.remember_completed(self._list_id, updated)
            else:
                self.coordinator.forget_completed(self._list_id, item.uid)
        clickup_list.tasks[item.uid] = updated
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
