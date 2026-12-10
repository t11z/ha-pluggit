"""Constants for the Pluggit integration."""

from datetime import timedelta
import logging

DOMAIN = "pluggit"
LOGGER = logging.getLogger(__package__)

DEFAULT_PORT = 502
# The unit answers on any unit ID.
UNIT_ID = 1
SCAN_INTERVAL = timedelta(seconds=30)
