"""FastMCP entry point for the Notes Manager server.

Run locally over stdio with:

    uv run python server.py
"""

from fastmcp import FastMCP

from config import SERVER_NAME
from tools import create, delete, read, search, update

mcp = FastMCP(
    SERVER_NAME,
    instructions=(
        "Manage the user's local notes. Use create_note to add a note, "
        "list_notes to see all notes or filter by tag, get_note to read one "
        "note by ID, search_notes to find notes by keywords, update_note to "
        "change provided fields only, and delete_note to remove a note by ID. "
        "Tags are normalized to lowercase and searches are case-insensitive."
    ),
)

for tool_module in (create, read, search, update, delete):
    tool_module.register(mcp)

if __name__ == "__main__":
    mcp.run(transport="stdio")
