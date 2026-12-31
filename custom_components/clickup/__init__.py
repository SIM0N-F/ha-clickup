"""ClickUp lists as Home Assistant to-do lists."""

from __future__ import annotations

from homeassistant.const import CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ClickUpClient
from .const import CONF_LISTS
from .coordinator import ClickUpConfigEntry, ClickUpCoordinator

PLATFORMS = [Platform.TODO]


async def async_setup_entry(hass: HomeAssistant, entry: ClickUpConfigEntry) -> bool:
    """Set up ClickUp."""
    client = ClickUpClient(async_get_clientsession(hass), entry.data[CONF_TOKEN])
    coordinator = ClickUpCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # Remove the entities of lists that are not chosen any more.
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.unique_id not in entry.options[CONF_LISTS]:
            registry.async_remove(entity.entity_id)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ClickUpConfigEntry) -> bool:
    """Unload ClickUp."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
