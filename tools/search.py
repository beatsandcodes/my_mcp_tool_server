"""MCP tool for searching notes."""

import logging
from typing import Any

from fastmcp import FastMCP

from services import note_service
from services.note_service import NoteError
from utils.storage import StorageError

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    @mcp.tool(name="search_notes")
    def search_notes(query: str) -> dict[str, Any]:
        """Search titles, content, and tags using case-insensitive keywords.

        All whitespace-separated terms in the query must match somewhere in a
        note for that note to be returned.

        Args:
            query: One or more keywords to search for.
        """
        try:
            notes = note_service.search_notes(query=query)
        except NoteError as exc:
            return {"success": False, "error": str(exc)}
        except StorageError:
            logger.exception("Storage failure while searching notes")
            return {
                "success": False,
                "error": "Unable to access notes storage. Please try again.",
            }
        except Exception:
            logger.exception("Unexpected error while searching notes")
            return {
                "success": False,
                "error": "An unexpected server error occurred.",
            }

        return {
            "success": True,
            "count": len(notes),
            "notes": notes,
        }
