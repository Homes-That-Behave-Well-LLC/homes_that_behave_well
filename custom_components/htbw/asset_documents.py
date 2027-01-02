"""The documents of an Asset: what each one is, and where it is kept (DL-335; WP-50).

Part of the Asset's record in ``htbw.household``; a file itself is on Connected Storage
(``asset_files.py``) and never in the record:

.. code-block:: text

    {"documents": {"<id>": {
        "title": "<text>", "type": "<one of TYPES>", "date": "<date>" | null, "notes": "<text>",
        "link": "<web address>" | null,
        "file": {"name", "media", "size", "root"} | null,
        "visit": "<what it belongs to>" | null, "shared": false, "added": {"at", "actor"}}}}

- **Either a file or a link**, never both. ``root`` is the storage it was put on, so a file is never
  said to be there, or to be deleted, while another storage is connected (DL-45).
- **What it belongs to** is a care visit ("<duty>/<visit>") or a check-out ("custody/<period>"), or
  nothing (DL-337, DL-338).
- **Private until it is shared.** Whoever may change Assets sees every document; anybody else who
  may see the Asset sees those that were shared.
- **What a file is** comes from the short list here, never from what the sender claims.

This module is pure.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePath
from typing import Any
from urllib.parse import urlsplit

from .asset_worth import INVALID, WorthError, day, text

TYPES = (
    "manual",
    "receipt",
    "warranty",
    "appraisal",
    "certificate",
    "insurance",
    "agreement",
    "condition",
    "service",
    "photo",
    "other",
)
TITLE_MAX = 120
DOCUMENTS_MAX = 200
# How many files can come with one visit, check-out or check-in at once.
PAPERS_MAX = 10
# No duty has this identifier: theirs are made by uuid4.
CUSTODY = "custody"
SIZE_MAX = 25 * 1024 * 1024
_OFFICE = "application/vnd.openxmlformats-officedocument."
_OPEN = "application/vnd.oasis.opendocument."
_ZIP, _OLD_OFFICE = (b"PK\x03\x04",), (b"\xd0\xcf\x11\xe0",)


@dataclass(frozen=True, slots=True)
class Kind:
    """A kind of file that is accepted: how it is sent, how it starts, and if a browser shows it."""

    media: str
    starts: tuple[bytes, ...] = ()
    shown: bool = False


KINDS: dict[str, Kind] = {
    ".pdf": Kind("application/pdf", (b"%PDF-",), shown=True),
    ".jpg": Kind("image/jpeg", (b"\xff\xd8\xff",), shown=True),
    ".jpeg": Kind("image/jpeg", (b"\xff\xd8\xff",), shown=True),
    ".png": Kind("image/png", (b"\x89PNG",), shown=True),
    ".webp": Kind("image/webp", (b"RIFF",), shown=True),
    ".heic": Kind("image/heic"),
    ".txt": Kind("text/plain"),
    ".csv": Kind("text/csv"),
    ".docx": Kind(f"{_OFFICE}wordprocessingml.document", _ZIP),
    ".xlsx": Kind(f"{_OFFICE}spreadsheetml.sheet", _ZIP),
    ".pptx": Kind(f"{_OFFICE}presentationml.presentation", _ZIP),
    ".odt": Kind(f"{_OPEN}text", _ZIP),
    ".ods": Kind(f"{_OPEN}spreadsheet", _ZIP),
    ".doc": Kind("application/msword", _OLD_OFFICE),
    ".xls": Kind("application/vnd.ms-excel", _OLD_OFFICE),
}
_DOCUMENT = {"title", "type", "date", "notes", "link", "file", "visit", "shared", "added"}
_FILE = {"name", "media", "size", "root"}
_ASKED = {"id", "title", "type", "date", "notes", "link", "visit", "shared"}


def kind_of(name: str) -> Kind | None:
    """What kind of file this name is for, or None if it isn't accepted."""
    return KINDS.get(PurePath(name).suffix.lower())


def _file_valid(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == _FILE
        and all(isinstance(raw[key], str) and raw[key] for key in ("name", "media", "root"))
        and isinstance(raw["size"], int)
        and not isinstance(raw["size"], bool)
        and raw["size"] >= 0
    )


def _day_valid(raw: Any) -> bool:
    try:
        return raw is None or bool(day(raw) == raw)
    except WorthError:
        return False


def _valid(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == _DOCUMENT
        and isinstance(raw["title"], str)
        and bool(raw["title"])
        and raw["type"] in TYPES
        and _day_valid(raw["date"])
        and isinstance(raw["notes"], str)
        and (raw["link"] is None) != (raw["file"] is None)
        and (raw["link"] is None or isinstance(raw["link"], str))
        and (raw["file"] is None or _file_valid(raw["file"]))
        and (raw["visit"] is None or isinstance(raw["visit"], str))
        and isinstance(raw["shared"], bool)
        and isinstance(raw["added"], dict)
        and set(raw["added"]) == {"at", "actor"}
    )


def documents_valid(raw: Any) -> bool:
    """Whether an Asset's stored documents are well formed."""
    return isinstance(raw, dict) and all(
        isinstance(key, str) and key and _valid(one) for key, one in raw.items()
    )


def _link(raw: Any) -> str:
    """A web address that can be opened; one with a password in it is not kept."""
    value = text(raw)
    try:
        parts = urlsplit(value)
        fine = parts.scheme in ("http", "https") and parts.hostname and parts.username is None
    except ValueError:
        fine = False
    if not fine or any(char.isspace() for char in value):
        raise WorthError("link")
    return value


def belongings(record: Mapping[str, Any]) -> set[str]:
    """What a document of this Asset can belong to: each care visit, and each check-out."""
    return {
        f"{key}/{visit}" for key, one in record.get("duties", {}).items() for visit in one["done"]
    } | {f"{CUSTODY}/{key}" for key in record.get("custody", {})}


def document_saved(
    documents: Mapping[str, Any],
    raw: Any,
    *,
    belongs: Collection[str],
    stored: Mapping[str, Any] | None,
    actor: str,
    at: str,
) -> dict[str, Any]:
    """One document added, or what is said about the one with that ``id`` changed.

    ``stored`` is ``{"id", "file"}`` of a file that was just put on Connected Storage. What an
    existing document holds is never replaced: another file is another document. ``belongs`` is
    what it can belong to.
    """
    if not isinstance(raw, Mapping) or not set(raw) <= _ASKED:
        raise WorthError(INVALID)
    held: Mapping[str, Any] | None = None
    if document_id := raw.get("id"):
        held = documents.get(document_id) if isinstance(document_id, str) else None
        if held is None or stored is not None:
            raise WorthError(INVALID)
    elif len(documents) >= DOCUMENTS_MAX:
        raise WorthError(INVALID)
    title = " ".join(text(raw.get("title"), TITLE_MAX).split())
    kind = raw.get("type") or "other"
    visit = raw.get("visit") or None
    shared = raw.get("shared") or False
    if (
        not title
        or kind not in TYPES
        or not isinstance(shared, bool)
        or (visit is not None and visit not in belongs)
    ):
        raise WorthError(INVALID)
    file = held["file"] if held else stored["file"] if stored else None
    if file is not None and raw.get("link"):
        raise WorthError(INVALID)
    when = text(raw.get("date"))
    return {
        **documents,
        document_id or (stored["id"] if stored else uuid.uuid4().hex): {
            "title": title,
            "type": kind,
            "date": day(when) if when else None,
            "notes": text(raw.get("notes")),
            "link": None if file is not None else _link(raw.get("link")),
            "file": dict(file) if file is not None else None,
            "visit": visit,
            "shared": shared,
            "added": held["added"] if held else {"at": at, "actor": actor},
        },
    }


def papers_saved(
    documents: Mapping[str, Any],
    papers: Sequence[Mapping[str, Any]],
    *,
    visit: str | None,
    loose: bool,
    stored: Sequence[Mapping[str, Any]],
    actor: str,
    at: str,
) -> Mapping[str, Any]:
    """The files that came with ``visit``, a care visit or a check-out, each as its document.

    ``loose`` ones, the photos of the Asset itself, belong to neither (DL-339).
    """
    if (visit is None) is not loose or len(papers) != len(stored):
        raise WorthError(INVALID)
    for paper, file in zip(papers, stored, strict=True):
        if not set(paper) <= {"title", "type"}:
            raise WorthError(INVALID)
        documents = document_saved(
            documents,
            {**paper, "visit": visit} if visit else paper,
            belongs={visit} if visit else set(),
            stored=file,
            actor=actor,
            at=at,
        )
    return documents


def document_dropped(documents: Mapping[str, Any], document_id: Any) -> dict[str, Any]:
    """Without one document."""
    if not isinstance(document_id, str) or document_id not in documents:
        raise WorthError(INVALID)
    return {key: one for key, one in documents.items() if key != document_id}


def documents_seen(documents: Mapping[str, Any], *, full: bool) -> dict[str, Any]:
    """Those somebody may see: every one for whoever may change Assets, else the shared ones."""
    return {key: one for key, one in documents.items() if full or one["shared"]}


def documents_view(
    documents: Mapping[str, Any], belongs: Collection[str], *, root: str | None, full: bool
) -> list[dict[str, Any]]:
    """What its page shows, the newest first. ``root`` is the storage that is connected now."""
    shown = []
    for key, one in documents_seen(documents, full=full).items():
        file = one["file"]
        row = {
            "id": key,
            "title": one["title"],
            "type": one["type"],
            "date": one["date"],
            "link": one["link"],
            "file": {"name": file["name"], "size": file["size"]} if file else None,
            "available": file is None or file["root"] == root,
        }
        if full:
            row |= {
                "notes": one["notes"],
                "shared": one["shared"],
                "visit": one["visit"] if one["visit"] in belongs else None,
            }
        shown.append(row)
    return sorted(
        sorted(shown, key=lambda d: str(d["title"]).casefold()),
        key=lambda d: d["date"] or "",
        reverse=True,
    )


_TYPE_TEXTS = {"certificate": "certificate", "condition": "condition report"}


def document_texts(documents: Mapping[str, Any]) -> dict[str, str | None]:
    """The documents by title, as the history compares them. A web address isn't told whole."""
    result: dict[str, str | None] = {}
    for one in documents.values():
        kept = one["file"]["name"] if one["file"] else urlsplit(one["link"]).hostname
        kind = _TYPE_TEXTS.get(one["type"], one["type"])
        shared = "shared" if one["shared"] else None
        said = ", ".join(filter(None, (kind, one["date"], kept, one["notes"], shared)))
        result[one["title"]] = "; ".join(filter(None, (result.get(one["title"]), said)))
    return result
