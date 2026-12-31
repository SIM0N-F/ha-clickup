"""ClickUp lists as Home Assistant to-do lists."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .api import ClickUpClient
from .const import DOMAIN
from .coordinator import ClickUpConfigEntry, ClickUpCoordinator

PLATFORMS = [Platform.TODO]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD = "clickup-tasks-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Offer the dashboard card."""
    url = f"/{DOMAIN}/{CARD}"
    path = str(Path(__file__).parent / "frontend" / CARD)
    await hass.http.async_register_static_paths([StaticPathConfig(url, path, True)])
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(hass, f"{url}?v={integration.version}")
    return True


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
