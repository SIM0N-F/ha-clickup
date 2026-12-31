"""ClickUp lists as Home Assistant to-do lists."""

from __future__ import annotations

from homeassistant.const import CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ClickUpClient
from .coordinator import ClickUpConfigEntry, ClickUpCoordinator

PLATFORMS = [Platform.TODO]


async def async_setup_entry(hass: HomeAssistant, entry: ClickUpConfigEntry) -> bool:
    """Set up ClickUp."""
    client = ClickUpClient(async_get_clientsession(hass), entry.data[CONF_TOKEN])
    coordinator = ClickUpCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ClickUpConfigEntry) -> bool:
    """Unload ClickUp."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
