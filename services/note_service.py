"""Business logic for managing notes.

The service validates raw inputs, applies note rules, and calls the storage
layer. It knows nothing about MCP or FastMCP.
"""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from utils.storage import load_notes, save_notes, storage_lock


class NoteError(Exception):
    """Base class for expected, client-safe note errors."""


class NoteValidationError(NoteError):
    """Raised when caller input is invalid."""


class NoteNotFoundError(NoteError):
    """Raised when a requested note does not exist."""


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_non_empty_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise NoteValidationError(f"{field_name} must be a string.")
    cleaned = value.strip()
    if not cleaned:
        raise NoteValidationError(f"{field_name} must not be empty.")
    return cleaned


def _normalize_tags(tags: list[str] | None) -> list[str]:
    if tags is None:
        return []
    if not isinstance(tags, list):
        raise NoteValidationError("tags must be a list of strings.")

    normalized: list[str] = []
    seen: set[str] = set()
    for raw_tag in tags:
        if not isinstance(raw_tag, str):
            raise NoteValidationError("Each tag must be a string.")
        tag = raw_tag.strip().lower()
        if tag and tag not in seen:
            seen.add(tag)
            normalized.append(tag)
    return normalized


def _find_note_index(notes: list[dict[str, Any]], note_id: str) -> int:
    for index, note in enumerate(notes):
        if note["id"] == note_id:
            return index
    raise NoteNotFoundError(f"No note found with id '{note_id}'.")


def create_note(
    title: str,
    content: str,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Create and persist a new note."""
    clean_title = _require_non_empty_text(title, "title")
    clean_content = _require_non_empty_text(content, "content")
    clean_tags = _normalize_tags(tags)
    timestamp = _now_utc_iso()

    note = {
        "id": str(uuid4()),
        "title": clean_title,
        "content": clean_content,
        "tags": clean_tags,
        "created_at": timestamp,
        "updated_at": timestamp,
    }

    with storage_lock():
        notes = load_notes()
        notes.append(note)
        save_notes(notes)

    return note


def list_notes(tag: str | None = None) -> list[dict[str, Any]]:
    """Return all notes, optionally filtered by a single tag."""
    clean_tag: str | None = None
    if tag is not None:
        clean_tag = _require_non_empty_text(tag, "tag").lower()

    with storage_lock():
        notes = load_notes()

    if clean_tag is None:
        return notes

    return [
        note
        for note in notes
        if any(note_tag.casefold() == clean_tag for note_tag in note["tags"])
    ]


def get_note(note_id: str) -> dict[str, Any]:
    """Return one note by its ID."""
    clean_id = _require_non_empty_text(note_id, "note_id")

    with storage_lock():
        notes = load_notes()

    index = _find_note_index(notes, clean_id)
    return notes[index]


def search_notes(query: str) -> list[dict[str, Any]]:
    """Find notes whose title, content, or tags match every query term.

    Matching is case-insensitive. Multiple whitespace-separated terms must all
    match somewhere in the note.
    """
    clean_query = _require_non_empty_text(query, "query")
    terms = [term.casefold() for term in clean_query.split()]

    with storage_lock():
        notes = load_notes()

    matches: list[dict[str, Any]] = []
    for note in notes:
        searchable = "\n".join(
            [note["title"], note["content"], *note["tags"]]
        ).casefold()
        if all(term in searchable for term in terms):
            matches.append(note)
    return matches


def update_note(
    note_id: str,
    title: str | None = None,
    content: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Update only the fields that were provided and return the updated note."""
    clean_id = _require_non_empty_text(note_id, "note_id")

    if title is None and content is None and tags is None:
        raise NoteValidationError(
            "Provide at least one of title, content, or tags to update."
        )

    updates: dict[str, Any] = {}
    if title is not None:
        updates["title"] = _require_non_empty_text(title, "title")
    if content is not None:
        updates["content"] = _require_non_empty_text(content, "content")
    if tags is not None:
        updates["tags"] = _normalize_tags(tags)

    with storage_lock():
        notes = load_notes()
        index = _find_note_index(notes, clean_id)
        notes[index].update(updates)
        notes[index]["updated_at"] = _now_utc_iso()
        save_notes(notes)
        return notes[index]


def delete_note(note_id: str) -> dict[str, Any]:
    """Delete an existing note and return the deleted record."""
    clean_id = _require_non_empty_text(note_id, "note_id")

    with storage_lock():
        notes = load_notes()
        index = _find_note_index(notes, clean_id)
        deleted_note = notes.pop(index)
        save_notes(notes)

    return deleted_note
