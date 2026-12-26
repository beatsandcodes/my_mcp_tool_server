"""Configuration values for the Notes Manager MCP server.

Reads simple settings from environment variables so the same code can run
locally, under a test harness, or inside an MCP client.
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

SERVER_NAME = os.getenv("SERVER_NAME", "Notes Manager")

_default_notes_file = PROJECT_ROOT / "notes.json"
_configured_notes_file = Path(
    os.getenv("NOTES_FILE", str(_default_notes_file))
).expanduser()

# A relative NOTES_FILE is resolved from this project's directory, not from
# whatever working directory the MCP client happens to launch the server in.
NOTES_FILE = (
    _configured_notes_file
    if _configured_notes_file.is_absolute()
    else PROJECT_ROOT / _configured_notes_file
)
