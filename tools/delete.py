"""MCP tool for deleting a note."""

import logging
from typing import Any

from fastmcp import FastMCP

from services import note_service
from services.note_service import NoteError
from utils.storage import StorageError

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="delete_note")
    def delete_note(note_id: str) -> dict[str, Any]:
        """Delete a note after confirming that it exists.

        Args:
            note_id: The UUID of the note to delete.
        """
        try:
            deleted_note = note_service.delete_note(note_id=note_id)
        except NoteError as exc:
            return {"success": False, "error": str(exc)}
        except StorageError:
            logger.exception("Storage failure while deleting a note")
            return {
                "success": False,
                "error": "Unable to access notes storage. Please try again.",
            }
        except Exception:
            logger.exception("Unexpected error while deleting a note")
            return {
                "success": False,
                "error": "An unexpected server error occurred.",
            }

        return {
            "success": True,
            "message": "Note deleted successfully.",
            "deleted_note": deleted_note,
        }
