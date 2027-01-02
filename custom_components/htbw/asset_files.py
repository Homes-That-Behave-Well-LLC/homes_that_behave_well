"""The files of an Asset's documents on Connected Storage, and how one is opened (DL-335; WP-50).

Artifact lifecycle (DL-43):

- **Type and owner:** a document of an Asset; created by this capability, on the branch
  ``asset_documents`` of the storage the household connected.
- **Anchor and governing parent:** the document's entry on its Asset's record. It is kept while that
  exists, and deleted with it or with the Asset.
- **Storage unavailable:** the record stays and says so. Nothing is added, and neither a file nor
  an Asset that has files is deleted, so a deletion is never claimed that did not happen (DL-45).
- **Access:** only through this module, asked again each time. A path is never shown or logged.
- **Backup:** it is not part of Home Assistant's backup.

A file is sent with Home Assistant's own ``file_upload``, and opened with an address that Home
Assistant signs for a short time (``auth/sign_path``).
"""

from __future__ import annotations

import os
import re
import shutil
import uuid
from collections.abc import Iterable, Mapping
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from aiohttp import web
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from homeassistant.core import HomeAssistant

from .asset_documents import SIZE_MAX, kind_of
from .assets import ASSET_ID_PREFIX, ERR_INVALID, AssetError
from .external_storage import ExternalStorageUnavailableError
from .subjects import household_entry

if TYPE_CHECKING:
    from .runtime import HTBWConfigEntry

STORAGE_CAPABILITY = "asset_documents"
DOCUMENT_URL = "/api/htbw/assets/document/{asset_id}/{document_id}"

ERR_STORAGE = "asset_storage_unavailable"
ERR_FILE_TYPE = "asset_file_type"
ERR_FILE_LARGE = "asset_file_large"
ERR_FILE_GONE = "asset_file_gone"

_OPAQUE = re.compile(r"[0-9a-f]{32}")


def storage_root(entry: HTBWConfigEntry) -> str | None:
    """The storage that is connected and working now, or None."""
    storage = entry.runtime_data.external_storage
    return storage.root_id if storage is not None and storage.is_available() else None


async def _branch(entry: HTBWConfigEntry) -> Path:
    storage = entry.runtime_data.external_storage
    if storage is None:
        raise AssetError(ERR_STORAGE)
    try:
        branch: Path = (await storage.async_provision_capability(STORAGE_CAPABILITY)).path
    except (ExternalStorageUnavailableError, OSError) as err:
        raise AssetError(ERR_STORAGE) from err
    return branch


def _place(branch: Path, asset_id: str, document_id: str) -> Path:
    """Where one file is: identifiers only, never a name somebody gave."""
    folder = asset_id.removeprefix(ASSET_ID_PREFIX)
    if not _OPAQUE.fullmatch(folder) or not _OPAQUE.fullmatch(document_id):
        raise AssetError(ERR_INVALID)
    return branch / folder / document_id


def _keep(hass: HomeAssistant, file_id: str, target: Path) -> dict[str, Any]:
    """Check what was sent and put it in place whole, or not at all. Runs in the executor."""
    try:
        with process_uploaded_file(hass, file_id) as sent:
            kind = kind_of(sent.name)
            size = sent.stat().st_size
            with sent.open("rb") as file:
                start = file.read(16)
            if kind is None or (kind.starts and not start.startswith(kind.starts)):
                raise AssetError(ERR_FILE_TYPE)
            if size > SIZE_MAX:
                raise AssetError(ERR_FILE_LARGE)
            waiting = target.with_name(f"{target.name}.part")
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                with sent.open("rb") as source, waiting.open("wb") as kept:
                    shutil.copyfileobj(source, kept)
                    kept.flush()
                    os.fsync(kept.fileno())
                waiting.replace(target)
            except OSError as err:
                _gone([waiting])
                raise AssetError(ERR_STORAGE) from err
            return {"name": sent.name, "media": kind.media, "size": size}
    except ValueError as err:
        raise AssetError(ERR_FILE_GONE) from err


def _gone(paths: Iterable[Path]) -> bool:
    """Delete files and the folders that are empty then; whether all of them are gone."""
    done = True
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            done = False
            continue
        try:
            path.parent.rmdir()
        except OSError:
            # Another document is in it, or it was never there.
            continue
    return done


async def async_keep_file(
    hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str, file_id: Any
) -> dict[str, Any]:
    """Put a file that was sent on Connected Storage: ``{"id", "file"}`` for its document."""
    if not isinstance(file_id, str):
        raise AssetError(ERR_INVALID)
    branch, document_id = await _branch(entry), uuid.uuid4().hex
    target = _place(branch, asset_id, document_id)
    root = storage_root(entry)
    if root is None:
        raise AssetError(ERR_STORAGE)
    kept = await hass.async_add_executor_job(_keep, hass, file_id, target)
    return {"id": document_id, "file": {**kept, "root": root}}


async def async_delete_files(
    hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str, documents: Mapping[str, Any]
) -> None:
    """Delete these documents' files; refused, with nothing deleted, while one can't be reached."""
    files = {key: one["file"] for key, one in documents.items() if one["file"]}
    if not files:
        return
    branch, root = await _branch(entry), storage_root(entry)
    if any(file["root"] != root for file in files.values()):
        raise AssetError(ERR_STORAGE)
    places = [_place(branch, asset_id, key) for key in files]
    if not await hass.async_add_executor_job(_gone, places):
        raise AssetError(ERR_STORAGE)


class AssetDocumentView(HomeAssistantView):
    """Open one document. Who may is asked now, not when the address was made."""

    url = DOCUMENT_URL
    name = "api:htbw:assets:document"

    async def get(
        self, request: web.Request, asset_id: str, document_id: str
    ) -> web.StreamResponse:
        """The file, or the same answer for none and for one that isn't theirs."""
        # Here, since asset_records keeps files through this module.
        from .asset_records import document_for  # noqa: PLC0415

        hass = request.app[KEY_HASS]
        entry = household_entry(hass)
        found = (
            document_for(hass, entry, request[KEY_HASS_USER], asset_id, document_id)
            if entry is not None
            else None
        )
        if entry is None or found is None or not (file := found["file"]):
            return web.Response(status=HTTPStatus.NOT_FOUND, text="There is no such document.")
        try:
            path = _place(await _branch(entry), asset_id, document_id)
            there = await hass.async_add_executor_job(path.is_file)
        except AssetError, OSError:
            there = False
        if not there or file["root"] != storage_root(entry):
            return web.Response(
                status=HTTPStatus.SERVICE_UNAVAILABLE,
                text="This document can't be reached. Check the home's Connected Storage.",
            )
        kind = kind_of(file["name"])
        shown = kind is not None and kind.shown
        headers = {
            "Content-Type": file["media"],
            "Content-Disposition": f"{'inline' if shown else 'attachment'}; "
            f"filename*=UTF-8''{quote(file['name'], safe='')}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        }
        # A browser's own PDF viewer doesn't work in a sandbox; anything else gets one.
        if file["media"] != "application/pdf":
            headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return web.FileResponse(path, headers=headers)
