"""Tests of the ClickUp integration."""

from datetime import date, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.clickup.api import ClickUpAuthError, ClickUpClient, ClickUpError
from custom_components.clickup.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

ROOM = "todo.clickup_chambre"


@pytest.fixture
async def entry(hass, clickup):
    await hass.config.async_set_time_zone("Europe/Paris")
    entry = MockConfigEntry(domain=DOMAIN, unique_id="7", title="Alex", data={"token": "x"}, options={"lists": ["11", "12"]})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def items(hass, entity=ROOM):
    answer = await hass.services.async_call("todo", "get_items", {"status": ["needs_action", "completed"]}, target={"entity_id": entity}, blocking=True, return_response=True)
    return answer[entity]["items"]


async def update(hass, **data):
    await hass.services.async_call("todo", "update_item", data, target={"entity_id": ROOM}, blocking=True)
    await hass.async_block_till_done()


async def test_config_flow(hass, clickup):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    clickup.fail = ClickUpAuthError("no")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": "bad"})
    assert result["errors"] == {"base": "invalid_auth"}
    clickup.fail = ClickUpError("down")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": "x"})
    assert result["errors"] == {"base": "cannot_connect"}
    clickup.fail = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": " x "})
    assert result["step_id"] == "lists"
    options = result["data_schema"].schema["lists"].config["options"]
    assert [o["label"] for o in options] == ["Maison › Chambre", "Maison › Dehors › Portail"]
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"lists": []})
    assert result["errors"] == {"base": "no_selection"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"lists": ["11"]})
    assert result["type"] == "create_entry"
    assert result["data"] == {"token": "x"} and result["options"] == {"spaces": [], "lists": ["11"]}
    await hass.async_block_till_done()
    assert hass.states.get(ROOM).state == "3"


async def test_items(hass, entry):
    assert [i["summary"] for i in await items(hass)] == ["Peindre", "Peindre › Acheter la peinture", "Poser le volet"]
    assert (await items(hass))[2]["description"] == "Moteur"
    assert hass.states.get("todo.clickup_portail").state == "0"


async def test_complete_then_reopen(hass, entry, clickup, freezer: FrozenDateTimeFactory):
    await update(hass, item="Poser le volet", status="completed")
    assert ("PUT", "/task/t1", {"status": "terminé"}) in clickup.calls
    assert clickup.tasks["t1"]["status"]["type"] == "closed"
    assert hass.states.get(ROOM).state == "2"
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert {i["summary"]: i["status"] for i in await items(hass)}["Poser le volet"] == "completed"
    await update(hass, item="Poser le volet", status="needs_action")
    assert clickup.tasks["t1"]["status"]["status"] == "à faire"
    assert hass.states.get(ROOM).state == "3"
    await update(hass, item="Poser le volet", status="completed")
    freezer.tick(timedelta(hours=25))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert "Poser le volet" not in [i["summary"] for i in await items(hass)]


async def test_reopened_in_clickup(hass, entry, clickup, freezer):
    from tests.conftest import STATUSES

    await update(hass, item="Poser le volet", status="completed")
    assert hass.states.get(ROOM).state == "2"
    clickup.tasks["t1"]["status"] = STATUSES[1]
    freezer.tick(timedelta(minutes=2))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(ROOM).state == "3"


async def test_only_changes_are_sent(hass, entry, clickup):
    def sent():
        return [c for c in clickup.calls if c[0] == "PUT"][-1][2]

    await update(hass, item="Peindre › Acheter la peinture", rename="Peindre › Acheter 5 L")
    assert sent() == {"name": "Acheter 5 L"}
    await update(hass, item="Peindre", due_date="2027-01-15")
    assert sent() == {"due_date": int(datetime(2027, 1, 15, 4, tzinfo=dt_util.get_default_time_zone()).timestamp() * 1000), "due_date_time": False}
    assert (await items(hass))[0]["due"] == "2027-01-15"
    await update(hass, item="Peindre", due_datetime="2027-01-15 18:30:00")
    assert sent()["due_date_time"] is True
    assert (await items(hass))[0]["due"] == "2027-01-15T18:30:00+01:00"
    await update(hass, item="Peindre", due_date=None)
    assert sent() == {"due_date": None}
    await update(hass, item="Poser le volet", description=None)
    assert sent() == {"description": " "}
    assert "description" not in (await items(hass))[2]


async def test_create(hass, entry, clickup):
    async def add(**data):
        await hass.services.async_call("todo", "add_item", data, target={"entity_id": ROOM}, blocking=True)
        await hass.async_block_till_done()
        return [c for c in clickup.calls if c[0] == "POST"][-1][2]

    assert await add(item="Rubans LED") == {"name": "Rubans LED"}
    assert await add(item="Peindre › Poncer") == {"parent": "t2", "name": "Poncer"}
    assert await add(item="Peindre › Acheter la peinture › Choisir la teinte") == {"parent": "t3", "name": "Choisir la teinte"}
    assert "due_date" in await add(item="Avec date", due_date=date(2027, 7, 1))


async def test_more_than_one_page(hass, clickup):
    for n in range(150):
        clickup.add(f"p{n}", f"Tâche {n}", n, "12")
    client = ClickUpClient(async_get_clientsession(hass), "x")
    assert len(await client.get_tasks("12")) == 150


async def test_errors(hass, entry, clickup, freezer):
    async def tick():
        freezer.tick(timedelta(minutes=2))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    clickup.fail = ClickUpError("down")
    with pytest.raises(HomeAssistantError):
        await update(hass, item="Peindre", status="completed")
    await tick()
    assert hass.states.get(ROOM).state == "unavailable"
    clickup.fail = None
    await tick()
    assert hass.states.get(ROOM).state == "3"
    clickup.missing.add("12")
    await tick()
    assert hass.states.get("todo.clickup_portail").state == "unavailable"
    assert hass.states.get(ROOM).state == "3"
    clickup.fail = ClickUpAuthError("no")
    await tick()
    flows = hass.config_entries.flow.async_progress()
    assert flows[0]["step_id"] == "reauth_confirm"
    clickup.fail = None
    result = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], {"token": "new"})
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry.data["token"] == "new" and hass.states.get(ROOM).state == "3"


async def test_change_lists(hass, entry, clickup):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"lists": ["11"]})
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("todo.clickup_portail") is None
    assert hass.states.get(ROOM).state == "3"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_whole_space(hass, clickup, freezer):
    async def tick(minutes=6):
        freezer.tick(timedelta(minutes=minutes))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    clickup.names["11"] = "List"
    entry = MockConfigEntry(domain=DOMAIN, unique_id="7", data={"token": "x"}, options={"spaces": ["5"]})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("todo.clickup_maison").state == "3"
    assert hass.states.get("todo.clickup_portail").state == "0"
    clickup.names["13"] = "Terrasse"
    clickup.add("z1", "Lames", 1, "13")
    await tick()
    assert hass.states.get("todo.clickup_terrasse").state == "1"
    clickup.fail = ClickUpError("down")
    await tick()
    assert hass.states.get("todo.clickup_terrasse").state == "unavailable"
    clickup.fail = None
    del clickup.names["13"]
    await tick()
    assert hass.states.get("todo.clickup_terrasse") is None
    clickup.names["13"] = "Terrasse"
    await tick()
    assert hass.states.get("todo.clickup_terrasse").state == "1"
    clickup.names["11"] = "Travaux"
    await tick(61)
    assert hass.states.get("todo.clickup_maison").name == "ClickUp Travaux"


async def test_same_names(hass, clickup):
    clickup.names["12"] = "Chambre"
    entry = MockConfigEntry(domain=DOMAIN, unique_id="7", data={"token": "x"}, options={"spaces": ["5"]})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("todo.clickup_maison_chambre")


async def test_icon(hass, entry):
    from homeassistant.loader import async_get_integration

    assert (await async_get_integration(hass, DOMAIN)).has_branding


async def test_card(hass, entry, hass_client):
    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL

    [url] = [u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if "clickup" in u]
    answer = await (await hass_client()).get(url)
    assert answer.status == 200
    assert "clickup-tasks-card" in await answer.text()


async def test_http(hass, aioclient_mock):
    client = ClickUpClient(async_get_clientsession(hass), "secret")
    url = "https://api.clickup.com/api/v2/user"
    aioclient_mock.get(url, json={"user": {"id": 1}})
    assert await client.get_user() == {"id": 1}
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == "secret"
    for status, error in ((401, ClickUpAuthError), (429, ClickUpError), (500, ClickUpError)):
        aioclient_mock.clear_requests()
        aioclient_mock.get(url, status=status)
        with pytest.raises(error):
            await client.get_user()
    aioclient_mock.clear_requests()
    aioclient_mock.get(url, exc=TimeoutError)
    with pytest.raises(ClickUpError) as err:
        await client.get_user()
    assert "secret" not in str(err.value)
