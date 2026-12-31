"""Small client for the ClickUp API."""

from __future__ import annotations

from typing import Any

import aiohttp

BASE_URL = "https://api.clickup.com/api/v2"
TIMEOUT = aiohttp.ClientTimeout(total=30)
MAX_PAGES = 10


class ClickUpError(Exception):
    """ClickUp could not answer."""


class ClickUpAuthError(ClickUpError):
    """The token was refused."""


class ClickUpNotFoundError(ClickUpError):
    """The list or task does not exist any more, or is not accessible."""


class ClickUpClient:
    """Read and change ClickUp tasks."""

    def __init__(self, session: aiohttp.ClientSession, token: str) -> None:
        """Keep the session and the token."""
        self._session = session
        self._token = token

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                f"{BASE_URL}{path}",
                params=params,
                json=json,
                headers={"Authorization": self._token},
                timeout=TIMEOUT,
            ) as response:
                if response.status == 401:
                    raise ClickUpAuthError("Token refused by ClickUp")
                if response.status in (403, 404):
                    raise ClickUpNotFoundError(f"{path}: HTTP {response.status}")
                if response.status == 429:
                    raise ClickUpError("Too many requests to ClickUp")
                if response.status >= 400:
                    raise ClickUpError(f"{path}: HTTP {response.status}")
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise ClickUpError(f"Cannot reach ClickUp: {type(err).__name__}") from err

    async def get_user(self) -> dict[str, Any]:
        """Return the owner of the token."""
        return (await self._request("GET", "/user"))["user"]

    async def get_all_lists(self) -> dict[str, str]:
        """Return every open list as {id: "Space › Folder › List"}."""
        result: dict[str, str] = {}
        active = {"archived": "false"}
        for team in (await self._request("GET", "/team"))["teams"]:
            spaces = await self._request("GET", f"/team/{team['id']}/space", active)
            for space in spaces["spaces"]:
                path = f"/space/{space['id']}"
                for item in (await self._request("GET", f"{path}/list", active))[
                    "lists"
                ]:
                    result[str(item["id"])] = f"{space['name']} › {item['name']}"
                for folder in (await self._request("GET", f"{path}/folder", active))[
                    "folders"
                ]:
                    for item in folder.get("lists", []):
                        result[str(item["id"])] = (
                            f"{space['name']} › {folder['name']} › {item['name']}"
                        )
        return result

    async def get_list(self, list_id: str) -> dict[str, Any]:
        """Return a list, with its statuses."""
        return await self._request("GET", f"/list/{list_id}")

    async def get_tasks(self, list_id: str) -> list[dict[str, Any]]:
        """Return the open tasks and subtasks of a list."""
        tasks: list[dict[str, Any]] = []
        for page in range(MAX_PAGES):
            data = await self._request(
                "GET",
                f"/list/{list_id}/task",
                {"page": str(page), "subtasks": "true", "archived": "false"},
            )
            tasks.extend(data["tasks"])
            if data.get("last_page", len(data["tasks"]) < 100):
                break
        return tasks

    async def create_task(self, list_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Create a task."""
        return await self._request("POST", f"/list/{list_id}/task", json=data)

    async def update_task(self, task_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Change some fields of a task."""
        return await self._request("PUT", f"/task/{task_id}", json=data)
