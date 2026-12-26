"""MCP tool for updating a note."""

import logging
from typing import Any

from fastmcp import FastMCP

from services import note_service
from services.note_service import NoteError
from utils.storage import StorageError

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="update_note")
    def update_note(
        note_id: str,
        title: str | None = None,
        content: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Update a note without overwriting fields that were not provided.

        At least one of title, content, or tags must be supplied. Passing an
        empty list for tags clears the note's tags.

        Args:
            note_id: The UUID of the note to update.
            title: Optional new non-empty title.
            content: Optional new non-empty content.
            tags: Optional replacement tag list; [] clears all tags.
        """
        try:
            note = note_service.update_note(
                note_id=note_id,
                title=title,
                content=content,
                tags=tags,
            )
        except NoteError as exc:
            return {"success": False, "error": str(exc)}
        except StorageError:
            logger.exception("Storage failure while updating a note")
            return {
                "success": False,
                "error": "Unable to access notes storage. Please try again.",
            }
        except Exception:
            logger.exception("Unexpected error while updating a note")
            return {
                "success": False,
                "error": "An unexpected server error occurred.",
            }

        return {
            "success": True,
            "message": "Note updated successfully.",
            "note": note,
        }
