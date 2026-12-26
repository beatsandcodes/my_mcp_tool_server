"""JSON persistence for the Notes Manager.

This module is the only place that knows how notes are stored on disk.
Replacing JSON with SQLite later should only require changing this file.
"""

import json
import os
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from config import NOTES_FILE


class StorageError(Exception):
    """Raised when the notes file cannot be read or written safely."""


_STORAGE_LOCK = threading.RLock()


@contextmanager
def storage_lock() -> Iterator[None]:
    """Serialize read-modify-write operations across worker threads."""
    with _STORAGE_LOCK:
        yield


def _resolve_path(path: Path | None) -> Path:
    return NOTES_FILE if path is None else path


def _validate_records(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, list):
        raise StorageError("Notes data must be a JSON list.")

    required_types: dict[str, type] = {
        "id": str,
        "title": str,
        "content": str,
        "tags": list,
        "created_at": str,
        "updated_at": str,
    }

    for record in data:
        if not isinstance(record, dict):
            raise StorageError("Each note must be a JSON object.")
        for field, expected_type in required_types.items():
            if field not in record or not isinstance(record[field], expected_type):
                raise StorageError(f"Note field '{field}' is missing or invalid.")
        if not all(isinstance(tag, str) for tag in record["tags"]):
            raise StorageError("Note tags must all be strings.")

    return data


def load_notes(path: Path | None = None) -> list[dict[str, Any]]:
    """Load all notes from JSON.

    A missing or empty file is treated as an empty notes database.
    Invalid JSON or an invalid record structure raises StorageError.
    """
    target = _resolve_path(path)

    with _STORAGE_LOCK:
        try:
            text = target.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        except OSError as exc:
            raise StorageError("Could not read the notes file.") from exc

        if not text.strip():
            return []

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise StorageError("The notes file contains invalid JSON.") from exc

        return _validate_records(data)


def save_notes(notes: list[dict[str, Any]], path: Path | None = None) -> None:
    """Atomically write notes to JSON.

    Data is written to a temporary file in the same directory, flushed to disk,
    and then moved into place with os.replace so a crash cannot leave a
    half-written notes file.
    """
    target = _resolve_path(path)
    validated = _validate_records(notes)

    with _STORAGE_LOCK:
        temp_path: Path | None = None
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=target.parent,
                prefix=f".{target.name}.",
                suffix=".tmp",
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)
                json.dump(validated, temp_file, indent=2, ensure_ascii=False)
                temp_file.write("\n")
                temp_file.flush()
                os.fsync(temp_file.fileno())
            os.replace(temp_path, target)
        except (OSError, TypeError, ValueError) as exc:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            raise StorageError("Could not write the notes file.") from exc
