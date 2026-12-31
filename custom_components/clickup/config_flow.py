"""Set up ClickUp from the interface."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_TOKEN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import ClickUpAuthError, ClickUpClient, ClickUpError
from .const import CONF_LISTS, CONF_SPACES, DOMAIN
from .coordinator import ClickUpConfigEntry

TOKEN_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_TOKEN): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
    }
)


def _client(hass: HomeAssistant, token: str) -> ClickUpClient:
    return ClickUpClient(async_get_clientsession(hass), token)


def _selector(options: dict[str, str]) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[
                SelectOptionDict(value=value, label=label)
                for value, label in sorted(
                    options.items(), key=lambda item: item[1].lower()
                )
            ],
            multiple=True,
        )
    )


@dataclass
class Choices:
    """The spaces and lists of a ClickUp account."""

    spaces: dict[str, str]
    lists: dict[str, str]

    @classmethod
    async def read(cls, client: ClickUpClient) -> Choices:
        """Ask ClickUp."""
        spaces = await client.get_spaces()
        lists = {
            list_id: f"{name} › {label}"
            for space_id, name in spaces.items()
            for list_id, label in (await client.get_space_lists(space_id)).items()
        }
        return cls(spaces, lists)

    def schema(self, options: Mapping[str, Any]) -> vol.Schema:
        """Return the form, filled with what is chosen now."""
        return vol.Schema(
            {
                vol.Optional(
                    key, default=[i for i in options.get(key, []) if i in choices]
                ): _selector(choices)
                for key, choices in (
                    (CONF_SPACES, self.spaces),
                    (CONF_LISTS, self.lists),
                )
            }
        )


class ClickUpConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the token, then for the lists."""

    VERSION = 1

    def __init__(self) -> None:
        """Start empty."""
        self._token = ""
        self._title = ""
        self._choices = Choices({}, {})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ClickUpConfigEntry) -> ClickUpOptionsFlow:
        """Choose other lists later."""
        return ClickUpOptionsFlow()

    async def _check(self, token: str, errors: dict[str, str]) -> dict[str, Any] | None:
        try:
            return await _client(self.hass, token).get_user()
        except ClickUpAuthError:
            errors["base"] = "invalid_auth"
        except ClickUpError:
            errors["base"] = "cannot_connect"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the token."""
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            if user := await self._check(token, errors):
                await self.async_set_unique_id(str(user["id"]))
                self._abort_if_unique_id_configured()
                try:
                    self._choices = await Choices.read(_client(self.hass, token))
                except ClickUpError:
                    errors["base"] = "cannot_connect"
                else:
                    if not self._choices.spaces:
                        return self.async_abort(reason="no_lists")
                    self._token = token
                    self._title = user.get("username") or "ClickUp"
                    return await self.async_step_lists()
        return self.async_show_form(
            step_id="user", data_schema=TOKEN_SCHEMA, errors=errors
        )

    async def async_step_lists(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the lists."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONF_SPACES) or user_input.get(CONF_LISTS):
                return self.async_create_entry(
                    title=self._title,
                    data={CONF_TOKEN: self._token},
                    options=user_input,
                )
            errors["base"] = "no_selection"
        return self.async_show_form(
            step_id="lists", data_schema=self._choices.schema({}), errors=errors
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Ask for a new token when the old one is refused."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Check the new token."""
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            if user := await self._check(token, errors):
                await self.async_set_unique_id(str(user["id"]))
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(), data_updates={CONF_TOKEN: token}
                )
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=TOKEN_SCHEMA, errors=errors
        )


class ClickUpOptionsFlow(OptionsFlowWithReload):
    """Choose other lists."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the lists."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONF_SPACES) or user_input.get(CONF_LISTS):
                return self.async_create_entry(data=user_input)
            errors["base"] = "no_selection"
        try:
            choices = await Choices.read(
                _client(self.hass, self.config_entry.data[CONF_TOKEN])
            )
        except ClickUpError:
            return self.async_abort(reason="cannot_connect")
        return self.async_show_form(
            step_id="init",
            data_schema=choices.schema(self.config_entry.options),
            errors=errors,
        )
