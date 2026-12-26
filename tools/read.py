"""MCP tools for listing and reading notes."""

import logging
from typing import Any

from fastmcp import FastMCP

from services import note_service
from services.note_service import NoteError
from utils.storage import StorageError

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="list_notes")
    def list_notes(tag: str | None = None) -> dict[str, Any]:
        """List saved notes, optionally filtered by one tag (case-insensitive).

        Args:
            tag: Optional tag to filter by, for example "python".
        """
        try:
            notes = note_service.list_notes(tag=tag)
        except NoteError as exc:
            return {"success": False, "error": str(exc)}
        except StorageError:
            logger.exception("Storage failure while listing notes")
            return {
                "success": False,
                "error": "Unable to access notes storage. Please try again.",
            }
        except Exception:
            logger.exception("Unexpected error while listing notes")
            return {
                "success": False,
                "error": "An unexpected server error occurred.",
            }

        return {
            "success": True,
            "count": len(notes),
            "notes": notes,
        }

    @mcp.tool(name="get_note")
    def get_note(note_id: str) -> dict[str, Any]:
        """Retrieve a single note by its unique ID.

        Args:
            note_id: The UUID of the note to retrieve.
        """
        try:
            note = note_service.get_note(note_id=note_id)
        except NoteError as exc:
            return {"success": False, "error": str(exc)}
        except StorageError:
            logger.exception("Storage failure while reading a note")
            return {
                "success": False,
                "error": "Unable to access notes storage. Please try again.",
            }
        except Exception:
            logger.exception("Unexpected error while reading a note")
            return {
                "success": False,
                "error": "An unexpected server error occurred.",
            }

        return {
            "success": True,
            "note": note,
        }
