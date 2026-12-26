# Notes Manager MCP Server

A local Notes Manager MCP server built with [FastMCP](https://gofastmcp.com). It lets MCP clients such as Claude Desktop manage notes through natural language, with notes stored in a local JSON file.

## Features

- Six MCP tools: create, list, get, search, update, and delete notes
- Persistent JSON storage with atomic file writes
- UUID note IDs and UTC ISO-8601 timestamps
- Input validation with clear success and error responses
- Case-insensitive tag filtering and keyword search
- Storage layer isolated so JSON can later be replaced with SQLite

## Architecture

```
AI Client (Claude Desktop, MCP Inspector, etc.)
        |
        v
MCP protocol (JSON-RPC over stdio)
        |
        v
FastMCP Server (server.py)
        |
        v
MCP Tool Functions (tools/)
        |
        v
Note Service (services/note_service.py)
        |
        v
Storage Layer (utils/storage.py)
        |
        v
notes.json
```

- `tools/`: thin MCP wrappers that register tools and format responses
- `services/note_service.py`: validation and note business rules
- `utils/storage.py`: JSON loading, validation, locking, and atomic saving
- `config.py`: server name and notes file location from environment variables

## Project Structure

```
.
├── server.py
├── config.py
├── pyproject.toml
├── requirements.txt
├── .env.example
├── tools/
│   ├── create.py
│   ├── read.py
│   ├── search.py
│   ├── update.py
│   └── delete.py
├── services/
│   └── note_service.py
└── utils/
    └── storage.py
```

`notes.json` is created automatically on the first write and is intentionally ignored by git because it contains personal notes.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/) (recommended) or `pip`

## Setup

### Option 1: uv (recommended)

```bash
uv sync
```

### Option 2: pip

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

## Configuration

The server reads optional environment variables:

| Variable | Default | Description |
|---|---|---|
| `SERVER_NAME` | `Notes Manager` | Display name exposed to MCP clients |
| `NOTES_FILE` | `notes.json` next to `server.py` | Path to the JSON notes file; relative paths resolve from the project directory |

`.env.example` documents these variables. The server reads normal process environment variables; it does not automatically load `.env` files. Set them in your shell or in your MCP client configuration.

## Run

With uv:

```bash
uv run python server.py
```

With an activated venv:

```bash
python server.py
```

The server uses the stdio transport, so it waits silently for an MCP client to connect. Press `Ctrl+C` to stop it.

### MCP Inspector

```bash
uv run fastmcp dev inspector server.py
```

or, with the venv activated:

```bash
fastmcp dev inspector server.py
```

## Connect to Claude Desktop (Simple Guide)

Claude Desktop does not automatically know about this project. You need to add
a small entry to Claude's config file that tells Claude:

1. **Which Python to use** — the Python inside this project's virtual environment.
2. **Which file to run** — the full path to `server.py`.
3. **What to call this tool** — here we use the name `notes-manager`.

That's all the config does. Claude starts the server in the background when
needed and talks to it using MCP.

### Step 1: Find two paths on your computer

Write down the full paths to:

- **Python in your virtual environment**
  - Windows: `<project-folder>\.venv\Scripts\python.exe`
  - macOS/Linux: `<project-folder>/.venv/bin/python`
- **This server file**
  - `<project-folder>/server.py`

In JSON, every backslash in a Windows path must be written as `\\`.

### Step 2: Open Claude's config file

Open the Claude Desktop config file with a text editor (Notepad, VS Code, etc.).

| Platform / install | Config file location |
|---|---|
| Windows (standard installer) | `%APPDATA%\Claude\claude_desktop_config.json` |
| Windows (Microsoft Store install) | `%LOCALAPPDATA%\Claude-Data\<package-folder>\claude_desktop_config.json` |
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Linux | `~/.config/Claude/claude_desktop_config.json` |

Tips:

- On Windows, paste the folder path into File Explorer's address bar to find it.
- If Claude Desktop has **Settings → Developer → Edit Config**, use that button:
  it opens the correct file for you.
- **Do not** create a file named `claude_desktop_config.json` inside this
  project folder. Claude does not read that one.
- If the config file does not exist yet, create it in the correct folder above.

### Step 3: Add the server entry

If the file is **new or empty**, put this entire block in it:

```json
{
  "mcpServers": {
    "notes-manager": {
      "command": "C:\\path\\to\\notes-manager-mcp\\.venv\\Scripts\\python.exe",
      "args": [
        "C:\\path\\to\\notes-manager-mcp\\server.py"
      ]
    }
  }
}
```

On macOS/Linux, use the `.venv/bin/python` path instead:

```json
{
  "mcpServers": {
    "notes-manager": {
      "command": "/path/to/notes-manager-mcp/.venv/bin/python",
      "args": [
        "/path/to/notes-manager-mcp/server.py"
      ]
    }
  }
}
```

If the file **already has settings** in it, do not paste a second `{ ... }`
block. Keep one outer JSON object and add the `"mcpServers"` section inside it:

```json
{
  "mcpServers": {
    "notes-manager": {
      "command": "C:\\path\\to\\notes-manager-mcp\\.venv\\Scripts\\python.exe",
      "args": [
        "C:\\path\\to\\notes-manager-mcp\\server.py"
      ]
    }
  },
  "someExistingSetting": true
}
```

Common mistakes to avoid:

- Don't put two separate `{ ... }` objects in one file — that is invalid JSON.
- Don't forget the comma after the closing `}` of `"mcpServers"` when another
  setting follows it.
- Don't use `python` alone unless that Python is the virtual environment's
  Python and has the dependencies installed.
- Don't use forward slashes in Windows paths unless you escape them properly;
  backslashes must be doubled in JSON (`\\`).

### Step 4: Restart Claude Desktop

Save the file, then **fully quit** Claude Desktop (on Windows also check the
system tray) and reopen it. Claude only reads its config on startup.

### Step 5: Test it

Start a new chat and ask something natural, for example:

- "Create a note titled First note with content Hello from Claude."
- "List my notes."
- "Search my notes for Python."

Claude should ask to use the `notes-manager` tools, and the notes will be saved
in this project's `notes.json` file. Future chats can read the same notes.

If the tools don't appear:

- Re-check that the JSON file is valid and has only one outer `{ ... }` object.
- Check that both paths exist exactly as written.
- Make sure you edited Claude's config file, not a file in this project folder.
- Fully quit and restart Claude Desktop again.
- Try the command from Step 1 in a terminal to confirm Python can start
  `server.py`.

## MCP Tools

All tools return a JSON object with a `success` boolean. Failures include an `error` message and do not expose internal file paths or exception details.

| Tool | Inputs | Behavior |
|---|---|---|
| `create_note` | `title`, `content`, optional `tags` | Creates and saves a note with UUID and UTC timestamps |
| `list_notes` | optional `tag` | Lists all notes or only notes with the given tag |
| `get_note` | `note_id` | Returns one note by ID |
| `search_notes` | `query` | Case-insensitive search across title, content, and tags; all query terms must match |
| `update_note` | `note_id`, optional `title`, `content`, `tags` | Updates only provided fields; `tags: []` clears tags |
| `delete_note` | `note_id` | Deletes a note after confirming it exists |

Tags are stripped, lowercased, and de-duplicated. Empty titles, content, queries, tags, and IDs are rejected.

## Note Data Format

```json
{
  "id": "unique-uuid",
  "title": "Learning MCP",
  "content": "My notes about MCP development",
  "tags": ["python", "mcp"],
  "created_at": "2026-01-01T12:00:00+00:00",
  "updated_at": "2026-01-01T12:00:00+00:00"
}
```

- A missing or empty `notes.json` is treated as an empty database
- Corrupt JSON is reported safely without being overwritten
- Writes use a temporary file plus `os.replace` to avoid partial writes
- A lock serializes read-modify-write operations across worker threads

## Possible Next Steps

- Replace JSON storage with SQLite
- Add pagination and sorting
- Add semantic search using Qdrant
- Add automated tests
