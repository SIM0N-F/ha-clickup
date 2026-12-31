"""Constants for the ClickUp integration."""

import logging
from datetime import timedelta

DOMAIN = "clickup"
LOGGER = logging.getLogger(__package__)

CONF_LISTS = "lists"
CONF_SPACES = "spaces"

UPDATE_INTERVAL = timedelta(seconds=60)
# ClickUp allows 100 requests a minute: stay well below it.
MAX_REQUESTS_PER_MINUTE = 40
# Lists (name, statuses) change rarely, so they are read less often than tasks.
LIST_REFRESH_INTERVAL = timedelta(hours=1)
# Tasks ticked in Home Assistant stay visible for a while, to undo a mistake.
KEEP_COMPLETED = timedelta(hours=24)

# New lists of a chosen space show up by themselves.
SPACE_REFRESH_INTERVAL = timedelta(minutes=5)
# Name that ClickUp gives to the first list of a space.
DEFAULT_LIST_NAMES = ("list", "liste")

SUBTASK_SEPARATOR = " › "
