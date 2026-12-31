"""Fetch the ClickUp lists."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import ceil
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ClickUpAuthError, ClickUpClient, ClickUpError, ClickUpNotFoundError
from .const import (
    CONF_LISTS,
    CONF_SPACES,
    DEFAULT_LIST_NAMES,
    DOMAIN,
    KEEP_COMPLETED,
    LIST_REFRESH_INTERVAL,
    LOGGER,
    MAX_REQUESTS_PER_MINUTE,
    SPACE_REFRESH_INTERVAL,
    UPDATE_INTERVAL,
)

type ClickUpConfigEntry = ConfigEntry[ClickUpCoordinator]

DONE_TYPES = ("closed", "done")


def is_done(task: dict[str, Any]) -> bool:
    """Return if a task is finished."""
    return task["status"].get("type") in DONE_TYPES


@dataclass
class ClickUpList:
    """A list and its tasks."""

    name: str
    space: str
    statuses: list[dict[str, Any]]
    read_at: datetime
    tasks: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def title(self) -> str:
        """Return a useful name: the first list of a space is just "List"."""
        if self.space and self.name.strip().lower() in DEFAULT_LIST_NAMES:
            return self.space
        return self.name

    @property
    def done_status(self) -> str | None:
        """Return the status that means finished."""
        for wanted in DONE_TYPES:
            for status in reversed(self.statuses):
                if status["type"] == wanted:
                    return status["status"]
        return None

    @property
    def open_status(self) -> str | None:
        """Return the status of a task that is not started."""
        for status in self.statuses:
            if status["type"] == "open":
                return status["status"]
        for status in self.statuses:
            if status["type"] not in DONE_TYPES:
                return status["status"]
        return None


class ClickUpCoordinator(DataUpdateCoordinator[dict[str, ClickUpList]]):
    """Read all the chosen lists together."""

    config_entry: ClickUpConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ClickUpConfigEntry, client: ClickUpClient
    ) -> None:
        """Prepare the updates."""
        self.client = client
        self.list_ids: list[str] = list(entry.options.get(CONF_LISTS, []))
        self._space_lists: dict[str, list[str]] = {}
        self._spaces_read_at: datetime | None = None
        # Tasks finished from Home Assistant: {list: {task: (time, task)}}
        self._completed: dict[str, dict[str, tuple[datetime, dict[str, Any]]]] = {}
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )

    def remember_completed(self, list_id: str, task: dict[str, Any]) -> None:
        """Keep a task that was just finished visible for a day."""
        self._completed.setdefault(list_id, {})[task["id"]] = (dt_util.utcnow(), task)

    def forget_completed(self, list_id: str, task_id: str) -> None:
        """Stop showing a finished task, because it was reopened."""
        self._completed.get(list_id, {}).pop(task_id, None)

    async def _async_update_data(self) -> dict[str, ClickUpList]:
        try:
            await self._find_lists()
        except ClickUpAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ClickUpError as err:
            raise UpdateFailed(str(err)) from err

        result: dict[str, ClickUpList] = {}
        for list_id in self.list_ids:
            try:
                result[list_id] = await self._read_list(list_id)
            except ClickUpAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except ClickUpNotFoundError as err:
                # Only this list becomes unavailable.
                if self.data is None or list_id in self.data:
                    LOGGER.warning(
                        "ClickUp list %s is not accessible: %s", list_id, err
                    )
            except ClickUpError as err:
                raise UpdateFailed(str(err)) from err
        return result

    async def _find_lists(self) -> None:
        """Update the lists to read: the chosen ones and those of the spaces."""
        options = self.config_entry.options
        now = dt_util.utcnow()
        if (
            self._spaces_read_at is None
            or now - self._spaces_read_at >= SPACE_REFRESH_INTERVAL
        ):
            for space_id in options.get(CONF_SPACES, []):
                try:
                    lists = await self.client.get_space_lists(space_id)
                except ClickUpNotFoundError as err:
                    LOGGER.warning("ClickUp space %s: %s", space_id, err)
                    continue
                self._space_lists[space_id] = list(lists)
            self._spaces_read_at = now
        self.list_ids = list(
            dict.fromkeys(
                [
                    *options.get(CONF_LISTS, []),
                    *(i for lists in self._space_lists.values() for i in lists),
                ]
            )
        )
        minutes = max(1, ceil(len(self.list_ids) / MAX_REQUESTS_PER_MINUTE))
        self.update_interval = UPDATE_INTERVAL * minutes

    async def _read_list(self, list_id: str) -> ClickUpList:
        now = dt_util.utcnow()
        old = (self.data or {}).get(list_id)
        if old is None or now - old.read_at >= LIST_REFRESH_INTERVAL:
            info = await self.client.get_list(list_id)
            new = ClickUpList(
                info["name"],
                (info.get("space") or {}).get("name", ""),
                info.get("statuses", []),
                now,
            )
        else:
            new = ClickUpList(old.name, old.space, old.statuses, old.read_at)

        tasks = {task["id"]: task for task in await self.client.get_tasks(list_id)}
        kept = self._completed.get(list_id, {})
        for task_id, (when, task) in list(kept.items()):
            if now - when > KEEP_COMPLETED or (
                task_id in tasks
                and not is_done(tasks[task_id])
                and now - when > timedelta(seconds=30)
            ):
                # Too old, or opened again in ClickUp.
                del kept[task_id]
            else:
                tasks[task_id] = task
        new.tasks = tasks
        return new
