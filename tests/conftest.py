"""A fake ClickUp for the tests."""

import re

import pytest

from custom_components.clickup.api import (
    ClickUpAuthError,
    ClickUpClient,
    ClickUpError,
    ClickUpNotFoundError,
)

STATUSES = [
    {"status": "à faire", "orderindex": 0, "color": "#ccc", "type": "open"},
    {"status": "en cours", "orderindex": 1, "color": "#00f", "type": "custom"},
    {"status": "terminé", "orderindex": 2, "color": "#0f0", "type": "closed"},
]


class FakeClickUp:
    """Answers like the ClickUp API."""

    def __init__(self):
        self.calls = []
        self.fail = None
        self.missing = set()
        self.names = {"11": "Chambre", "12": "Portail"}
        self.tasks = {}
        self.next_id = 100
        self.add("t1", "Poser le volet", 2, description="Moteur\n")
        self.add("t2", "Peindre", 1)
        self.add("t3", "Acheter la peinture", 1, parent="t2")

    def add(self, tid, name, order, list_id="11", **extra):
        self.tasks[tid] = {
            "id": tid, "name": name, "orderindex": f"{order}.000", "status": STATUSES[0],
            "due_date": None, "parent": None, "description": None, "list": {"id": list_id},
        } | extra

    async def request(self, _self, method, path, params=None, json=None):
        self.calls.append((method, path, json))
        if self.fail:
            raise self.fail
        if path == "/user":
            return {"user": {"id": 7, "username": "Simon"}}
        if path == "/team":
            return {"teams": [{"id": "1", "name": "Maison"}]}
        if path == "/team/1/space":
            return {"spaces": [{"id": "5", "name": "Maison"}]}
        if path == "/space/5/list":
            return {"lists": [{"id": i, "name": n} for i, n in self.names.items() if i != "12"]}
        if path == "/space/5/folder":
            return {"folders": [{"name": "Dehors", "lists": [{"id": "12", "name": "Portail"}]}]}
        if m := re.fullmatch(r"/list/(\d+)(/task)?", path):
            list_id = m[1]
            if list_id in self.missing:
                raise ClickUpNotFoundError(path)
            if not m[2]:
                return {"id": list_id, "name": self.names[list_id], "space": {"id": "5", "name": "Maison"}, "statuses": STATUSES}
            if method == "POST":
                self.next_id += 1
                tid = f"n{self.next_id}"
                self.add(tid, json["name"], 50, list_id, **{k: json[k] for k in ("parent", "due_date", "description") if k in json})
                return self.tasks[tid]
            found = [t for t in self.tasks.values() if t["list"]["id"] == list_id and t["status"]["type"] != "closed"]
            page = int(params["page"])
            return {"tasks": found[page * 100 : page * 100 + 100], "last_page": len(found) <= page * 100 + 100}
        if m := re.fullmatch(r"/task/(\w+)", path):
            changes = dict(json)
            if "status" in changes:
                changes["status"] = next(s for s in STATUSES if s["status"] == changes["status"])
            self.tasks[m[1]] = self.tasks[m[1]] | changes
            return self.tasks[m[1]]
        raise AssertionError(path)


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    """Load the integration of this repository."""


@pytest.fixture
def clickup(monkeypatch):
    """Replace the network by the fake ClickUp."""
    fake = FakeClickUp()

    async def request(self, *args, **kwargs):
        return await fake.request(self, *args, **kwargs)

    monkeypatch.setattr(ClickUpClient, "_request", request)
    return fake


@pytest.fixture
def mock_bluetooth_adapters():
    """Not needed here, and broken by the current habluetooth."""
