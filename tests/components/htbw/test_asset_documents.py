"""The documents of an Asset and their files (DL-335; WP-50).

Verifies BW-REQ-2721, BW-REQ-2722, BW-REQ-2723 and BW-REQ-2724. Synthetic data only.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from aiohttp import FormData
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.htbw import asset_files
from custom_components.htbw.asset_documents import (
    DOCUMENTS_MAX,
    document_saved,
    document_texts,
    documents_valid,
)
from custom_components.htbw.asset_files import (
    ERR_FILE_GONE,
    ERR_FILE_LARGE,
    ERR_FILE_TYPE,
    ERR_STORAGE,
)
from custom_components.htbw.asset_worth import WorthError
from custom_components.htbw.assets import ERR_INVALID, ERR_LINK, ERR_NO_ASSET, assets
from custom_components.htbw.const import CONF_EXTERNAL_STORAGE_PATH
from custom_components.htbw.person_setup import household_content
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_REMOVE,
    COMMAND_ASSETS_SAVE,
)

from .test_asset_research import _piano, asked  # noqa: F401
from .test_assets import _allow
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

_MINUTE = timedelta(minutes=1)
AT = "2027-01-01T00:00:00+00:00"
LINK = "https://example.com/manual"
PDF = b"%PDF-1.7 synthetic"


def _document(**more: Any) -> dict[str, Any]:
    return {
        "title": "Manual",
        "type": "manual",
        "date": None,
        "notes": "",
        "link": LINK,
        "file": None,
        "visit": None,
        "shared": False,
        "added": {"at": AT, "actor": "synthetic"},
        **more,
    }


FILE = {"name": "a.pdf", "media": "application/pdf", "size": 3, "root": "one"}


def test_what_may_be_kept() -> None:
    """A file or a link, and nothing that isn't known."""
    assert documents_valid({}) and documents_valid({"a": _document()})
    assert documents_valid({"a": _document(link=None, file=FILE)})
    for wrong in (
        "words",
        {"": _document()},
        {"a": _document(title="")},
        {"a": _document(type="novel")},
        {"a": _document(date="May")},
        {"a": _document(file=FILE)},
        {"a": _document(link=None)},
        {"a": _document(link=None, file={**FILE, "path": "/synthetic"})},
        {"a": _document(link=None, file={**FILE, "size": -1})},
        {"a": _document(shared="yes")},
        {"a": _document(extra=1)},
    ):
        assert not documents_valid(wrong), wrong
    many = {str(n): _document() for n in range(DOCUMENTS_MAX)}
    with pytest.raises(WorthError):
        document_saved(
            many, {"title": "More", "link": LINK}, belongs=(), stored=None, actor="a", at=AT
        )
    twice = {"a": _document(shared=True), "b": _document(type="condition", notes="Fine")}
    assert document_texts(twice) == {
        "Manual": "manual, example.com, shared; condition report, example.com, Fine"
    }


async def _save(client: Any, asset_id: str, **changes: Any) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
    )


async def _add(client: Any, asset_id: str, **document: Any) -> dict[str, Any]:
    return await _save(client, asset_id, document=document)


async def test_a_link_needs_no_storage_and_is_private_until_shared(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """Verifies BW-REQ-2722, BW-REQ-2723."""
    piano = await _piano(home.admin)
    await _allow(home.admin, ["household"], ["household"])
    await _save(home.admin, piano, duty={"name": "Tuning", "count": "1", "unit": "years"})
    duty = (await _save(home.admin, piano, type="instrument"))["result"]["duties"][0]["id"]
    held = await _save(home.admin, piano, visit={"duty": duty, "date": "2026-12-01"})
    visit = f"{duty}/{held['result']['duties'][0]['done'][0]['id']}"
    added = await _add(
        home.admin, piano, title=" A  receipt ", type="receipt", link=LINK, visit=visit
    )
    (one,) = added["result"]["documents"]
    assert (one["title"], one["visit"], one["shared"]) == ("A receipt", visit, False)
    assert added["result"]["edit"]["storage"] is False

    for wrong, code in (
        ({"title": "X", "link": "javascript:alert(1)"}, ERR_LINK),
        ({"title": "X", "link": "https://a:b@example.com"}, ERR_LINK),
        ({"title": "X", "link": "https://[example"}, ERR_LINK),
        ({"title": "X"}, ERR_LINK),
        ({"title": "", "link": LINK}, ERR_INVALID),
        ({"title": "X", "link": LINK, "visit": "no/body"}, ERR_INVALID),
        ({"title": "X", "link": LINK, "file": FILE}, ERR_INVALID),
        ({"title": "X", "link": LINK, "id": "gone"}, ERR_INVALID),
        ({"title": "X", "upload": "0" * 32}, ERR_STORAGE),
        ({"title": "X", "upload": 7}, ERR_INVALID),
    ):
        assert (await _add(home.admin, piano, **wrong))["error"]["code"] == code, wrong
    refused = await _add(home.admin, "asset~gone", title="X", upload="0" * 32)
    assert refused["error"]["code"] == ERR_NO_ASSET

    # Somebody who can only see it gets the shared ones, without the notes.
    await _allow(home.admin, ["household"], [])
    ask = {"type": COMMAND_ASSETS_GET, "asset_id": piano}
    assert (await _ok(home.alex, ask))["documents"] == []
    listed = await _ok(home.alex, {"type": COMMAND_ASSETS_LIST})
    assert listed["assets"][0]["documents"] == 0
    shared = {"id": one["id"], "title": "Receipt", "link": LINK, "notes": "Paid", "shared": True}
    await _add(home.admin, piano, **shared)
    (seen,) = (await _ok(home.alex, ask))["documents"]
    assert seen["title"] == "Receipt" and "notes" not in seen and "shared" not in seen
    assert not (await _save(home.alex, piano, drop_document=one["id"]))["success"]

    # A visit that was a mistake takes nothing else with it.
    await _save(home.admin, piano, drop_duty=duty)
    page = await _save(home.admin, piano, drop_document="gone")
    assert page["error"]["code"] == ERR_INVALID
    (kept,) = (await _ok(home.admin, ask))["documents"]
    assert kept["visit"] is None
    assert (await _save(home.admin, piano, drop_document=one["id"]))["result"]["documents"] == []


@pytest.fixture
async def storage(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    setup_integration: MockConfigEntry,
    tmp_path: Path,
) -> Path:
    """Connected Storage that works; returns where the documents are kept."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    hass.config_entries.async_update_entry(
        setup_integration,
        options={**setup_integration.options, CONF_EXTERNAL_STORAGE_PATH: str(tmp_path)},
    )
    await hass.async_block_till_done()
    await setup_integration.runtime_data.external_storage.async_refresh()
    return tmp_path / "HTBW" / "asset_documents"


async def _send(client: Any, name: str, content: bytes) -> str:
    # As a browser sends a name: as it is, not encoded.
    form = FormData(quote_fields=False)
    form.add_field("file", content, filename=name)
    answer = await client.post("/api/file_upload", data=form)
    assert answer.status == 200
    file_id: str = (await answer.json())["file_id"]
    return file_id


def _files(storage: Path) -> list[Path]:
    return [one for one in storage.rglob("*") if one.is_file()] if storage.exists() else []


async def test_a_file_from_sending_it_to_deleting_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    setup_integration: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    storage: Path,
) -> None:
    """Verifies BW-REQ-2721, BW-REQ-2722, BW-REQ-2724."""
    http = await hass_client()
    piano = await _piano(home.admin)
    sent = await _send(http, "Piano manual é.pdf", PDF)
    page = (await _add(home.admin, piano, title="Manual", type="manual", upload=sent))["result"]
    (one,) = page["documents"]
    assert one["file"] == {"name": "Piano manual é.pdf", "size": len(PDF)} and one["available"]
    assert page["edit"]["storage"] is True
    (kept,) = _files(storage)
    assert kept.read_bytes() == PDF and "manual" not in str(kept.relative_to(storage)).lower()
    # What it holds stays; what is said about it can change.
    again = {"id": one["id"], "title": "Owner's manual"}
    assert (await _add(home.admin, piano, **again))["success"]
    for wrong in ({"link": LINK}, {"upload": await _send(http, "b.pdf", PDF)}):
        assert (await _add(home.admin, piano, **again, **wrong))["error"]["code"] == ERR_INVALID
    assert _files(storage) == [kept], "what isn't saved isn't kept"

    address = f"/api/htbw/assets/document/{piano}/{one['id']}"
    opened = await http.get(address)
    assert opened.status == 200 and await opened.read() == PDF
    assert opened.headers["Content-Disposition"].startswith("inline; filename*=UTF-8''Piano%20")
    assert opened.headers["X-Content-Type-Options"] == "nosniff"
    assert opened.headers["Cache-Control"] == "private, no-store"
    assert (await http.get(async_sign_path(hass, address, _MINUTE))).status == 200
    assert (await http.get(f"{address[:-1]}x")).status == 404
    assert (await http.get(f"/api/htbw/assets/document/asset~gone/{one['id']}")).status == 404

    # Text is only downloaded, never shown where it could do something.
    note = await _send(http, "note.txt", b"<script>")
    page = (await _add(home.admin, piano, title="A note", upload=note))["result"]
    second = next(d for d in page["documents"] if d["title"] == "A note")
    opened = await http.get(f"/api/htbw/assets/document/{piano}/{second['id']}")
    assert opened.headers["Content-Disposition"].startswith("attachment")
    assert "sandbox" in opened.headers["Content-Security-Policy"]

    # While the storage is away nothing is said to be deleted.
    manager = setup_integration.runtime_data.external_storage
    root, manager.root_id = manager.root_id, "another"
    page = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": piano})
    assert not any(d["available"] for d in page["documents"])
    assert (await http.get(address)).status == 503
    refused = await _save(home.admin, piano, drop_document=one["id"])
    assert refused["error"]["code"] == ERR_STORAGE
    removal = {"type": COMMAND_ASSETS_REMOVE, "asset_id": piano}
    assert (await _call(home.admin, removal))["error"]["code"] == ERR_STORAGE
    manager.root_id = root
    assert len(_files(storage)) == 2

    assert (await _save(home.admin, piano, drop_document=one["id"]))["success"]
    assert not kept.exists() and len(_files(storage)) == 1
    await _ok(home.admin, removal)
    assert _files(storage) == [] and list(storage.iterdir()) == []
    content = household_content(setup_integration)
    assert content is not None and assets(content) == {}


async def test_papers_are_saved_with_their_visit_or_not_at_all(
    home: Home,  # noqa: F811
    hass_client: ClientSessionGenerator,
    storage: Path,
) -> None:
    """Verifies BW-REQ-2730."""
    http = await hass_client()
    piano = await _piano(home.admin)
    visit = {"name": "Tuning", "count": "1", "unit": "years", "date": "2026-12-01"}

    async def _paper(title: str, kind: str = "receipt", content: bytes = PDF) -> dict[str, Any]:
        return {"upload": await _send(http, f"{title}.pdf", content), "title": title, "type": kind}

    # Another document that is saved at the same time keeps its own file.
    page = (
        await _save(
            home.admin,
            piano,
            visit=visit,
            papers={"visit": [await _paper("Invoice"), await _paper("Report", "service")]},
            document={"upload": await _send(http, "c.pdf", b"%PDF-other"), "title": "Manual"},
        )
    )["result"]
    (duty,) = page["duties"]
    belongs = f"{duty['id']}/{duty['done'][0]['id']}"
    assert {(d["title"], d["type"], d["visit"], d["shared"]) for d in page["documents"]} == {
        ("Invoice", "receipt", belongs, False),
        ("Report", "service", belongs, False),
        ("Manual", "other", None, False),
    }
    assert len(_files(storage)) == 3

    fine, bad = await _paper("Fine"), await _paper("Bad", content=b"not a PDF")
    again = {"duty": duty["id"], "date": "2026-12-02"}
    for changes, code in (
        ({"visit": again, "papers": {"visit": [fine, bad]}}, ERR_FILE_TYPE),
        (
            {"visit": {**again, "duty": "gone"}, "papers": {"visit": [await _paper("A")]}},
            ERR_INVALID,
        ),
        (
            {"visit": again, "papers": {"visit": [{**await _paper("B"), "shared": True}]}},
            ERR_INVALID,
        ),
        ({"visit": again, "papers": {"visit": [{"title": "No file"}]}}, ERR_INVALID),
        ({"visit": again, "papers": {"visit": []}}, ERR_INVALID),
        ({"visit": again, "papers": {"custody": [await _paper("C")]}}, ERR_INVALID),
        ({"visit": again, "papers": [await _paper("D")]}, ERR_INVALID),
        ({"papers": {"visit": [await _paper("E")]}}, ERR_INVALID),
    ):
        assert (await _save(home.admin, piano, **changes))["error"]["code"] == code, changes
    now = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": piano})
    assert len(now["duties"][0]["done"]) == 1 and len(now["documents"]) == 3
    assert len(_files(storage)) == 3, "a visit that isn't saved leaves no file"


async def test_the_papers_of_a_check_out_and_its_return(
    home: Home,  # noqa: F811
    hass_client: ClientSessionGenerator,
    storage: Path,
) -> None:
    """Verifies BW-REQ-2731."""
    http = await hass_client()
    piano = await _piano(home.admin)

    async def _paper(title: str, kind: str) -> dict[str, Any]:
        return {"upload": await _send(http, f"{title}.pdf", PDF), "title": title, "type": kind}

    async def _kept(**changes: Any) -> tuple[dict[str, Any], dict[str, Any]]:
        answer = await _save(home.admin, piano, **changes)
        assert answer["success"], answer
        page = answer["result"]
        return page, {d["title"]: (d["type"], d["visit"]) for d in page["documents"]}

    out = {"holder": "Synthetic Museum", "begin": "2026-12-01"}
    first = {"custody": [await _paper("Agreement", "agreement")]}
    page, kept = await _kept(custody=out, papers=first)
    (period,) = page["custody"]["periods"]
    belongs = f"custody/{period['id']}"
    assert kept == {"Agreement": ("agreement", belongs)}

    # A paper that comes later, and those of its return, belong to the same check-out.
    later = {"custody": [await _paper("Insurance", "insurance")]}
    await _kept(custody={"id": period["id"], **out}, papers=later)
    back = {"checkin": [await _paper("Condition", "condition")]}
    page, kept = await _kept(checkin={"end": "2026-12-20"}, papers=back)
    assert {visit for _, visit in kept.values()} == {belongs} and len(kept) == 3
    assert not any(d["shared"] for d in page["documents"])

    # Changing what is said about one keeps what it belongs to; it can't belong to what isn't there.
    one = next(d for d in page["documents"] if d["title"] == "Agreement")
    said = {"id": one["id"], "title": "Loan agreement", "visit": belongs}
    _, kept = await _kept(document=said)
    assert kept["Loan agreement"] == ("other", belongs)
    wrong = await _save(home.admin, piano, document={**said, "visit": "custody/gone"})
    assert wrong["error"]["code"] == ERR_INVALID

    # Nothing is checked out now, so nothing can come back, and its paper isn't kept either.
    refused = {"checkin": [await _paper("Again", "condition")]}
    answer = await _save(home.admin, piano, checkin={"end": "2026-12-21"}, papers=refused)
    assert answer["error"]["code"] == ERR_INVALID and len(_files(storage)) == 3
    # A check-out that was a mistake takes no document with it.
    _, kept = await _kept(drop_custody=period["id"])
    assert len(kept) == 3 and {visit for _, visit in kept.values()} == {None}


async def test_a_file_that_is_not_kept(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_client: ClientSessionGenerator,
    storage: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifies BW-REQ-2721: what it is comes from the file, and nothing half stays."""
    http = await hass_client()
    piano = await _piano(home.admin)

    async def _code(name: str, content: bytes) -> str:
        sent = await _send(http, name, content)
        answer = await _add(home.admin, piano, title="X", upload=sent)
        code: str = answer["error"]["code"]
        return code

    assert await _code("setup.exe", b"MZ") == ERR_FILE_TYPE
    assert await _code("page.html", b"<html>") == ERR_FILE_TYPE
    assert await _code("looks-like.pdf", b"<html>") == ERR_FILE_TYPE
    gone = await _add(home.admin, piano, title="X", upload="0" * 32)
    assert gone["error"]["code"] == ERR_FILE_GONE
    with monkeypatch.context() as patched:
        patched.setattr(asset_files, "SIZE_MAX", 4)
        assert await _code("a.pdf", PDF) == ERR_FILE_LARGE
    with monkeypatch.context() as patched:

        def _full(*_: Any) -> None:
            raise OSError("synthetic")

        patched.setattr(asset_files.shutil, "copyfileobj", _full)
        assert await _code("a.pdf", PDF) == ERR_STORAGE
    assert _files(storage) == []

    sent = await _send(http, "a.pdf", PDF)
    page = (await _add(home.admin, piano, title="Kept", upload=sent))["result"]
    with monkeypatch.context() as patched:

        def _locked(*_: Any, **__: Any) -> None:
            raise OSError("synthetic")

        patched.setattr(asset_files.Path, "unlink", _locked)
        refused = await _save(home.admin, piano, drop_document=page["documents"][0]["id"])
    assert refused["error"]["code"] == ERR_STORAGE
    assert len(_files(storage)) == 1


async def test_who_may_open_is_asked_each_time(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_client: ClientSessionGenerator,
    storage: Path,
) -> None:
    """Verifies BW-REQ-2723: an address somebody was given opens nothing that isn't theirs."""
    http = await hass_client()
    piano = await _piano(home.admin)
    await _allow(home.admin, ["household"], [])
    sent = await _send(http, "a.png", b"\x89PNG synthetic")
    (one,) = (await _add(home.admin, piano, title="Picture", upload=sent))["result"]["documents"]
    address = f"/api/htbw/assets/document/{piano}/{one['id']}"
    user = next(u for u in await hass.auth.async_get_users() if u.name == "Alex")
    token = next(iter(user.refresh_tokens.values()))
    alex = await hass_client(hass.auth.async_create_access_token(token))
    assert (await alex.get(address)).status == 404
    shared = {"id": one["id"], "title": "Picture", "shared": True}
    await _add(home.admin, piano, **shared)
    assert (await alex.get(address)).status == 200
    await _allow(home.admin, [], [])
    assert (await alex.get(address)).status == 404
