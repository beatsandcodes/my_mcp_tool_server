"""MCP tool for creating a note."""

import logging
from typing import Any

from fastmcp import FastMCP

from services import note_service
from services.note_service import NoteError
from utils.storage import StorageError

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="create_note")
    def create_note(
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create and save a new note with a generated UUID and UTC timestamps.

        Args:
            title: Non-empty title for the note.
            content: Non-empty body of the note.
            tags: Optional list of tags; tags are lowercased and de-duplicated.
        """
        try:
            note = note_service.create_note(
                title=title,
                content=content,
                tags=tags,
            )
        except NoteError as exc:
            return {"success": False, "error": str(exc)}
        except StorageError:
            logger.exception("Storage failure while creating a note")
            return {
                "success": False,
                "error": "Unable to access notes storage. Please try again.",
            }
        except Exception:
            logger.exception("Unexpected error while creating a note")
            return {
                "success": False,
                "error": "An unexpected server error occurred.",
            }

        return {
            "success": True,
            "message": "Note created successfully.",
            "note": note,
        }
