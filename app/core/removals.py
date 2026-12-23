"""Records removed at the request of the person they describe.

Sivitas API keeps no copy of PDDikti's data, so this list is the only way to stop showing
someone. Add the record's id exactly as it appears in this API's own answers (the `id`
of a student or lecturer, as used in `/api/mhs/detail/{id}/` or `/api/dosen/profile/{id}/`),
with a comment saying when the request came in. Do not add names or any other detail
about the person: the id is enough, and this file is public.

    REMOVED_IDS = frozenset({
        "abc123",  # requested 2026-12-03
    })

An id here is answered 410 on its own pages, and dropped from search results and lists.
"""

from __future__ import annotations

from typing import Any


REMOVED_IDS: frozenset[str] = frozenset()

# The keys PDDikti uses for a person's id in lists and search results.
_ID_KEYS = ("id", "id_mhs", "id_dosen", "id_sdm")


def is_removed(record_id: str) -> bool:
    return record_id in REMOVED_IDS


def drop_removed(data: Any, removed: frozenset[str] | None = None) -> Any:
    """The same data with every listed record left out of any list, at any depth."""
    removed = REMOVED_IDS if removed is None else removed
    if not removed:
        return data
    if isinstance(data, list):
        return [
            drop_removed(item, removed)
            for item in data
            if not (isinstance(item, dict) and any(str(item.get(key)) in removed for key in _ID_KEYS if item.get(key) is not None))
        ]
    if isinstance(data, dict):
        return {key: drop_removed(value, removed) for key, value in data.items()}
    return data
