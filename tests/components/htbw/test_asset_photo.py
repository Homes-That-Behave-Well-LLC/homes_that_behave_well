"""Photos of an Asset, a new one that is researched, and an estimated value (DL-339; WP-50).

Verifies BW-REQ-2732, BW-REQ-2733 and BW-REQ-2734. Synthetic data only.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.components import ai_task
from homeassistant.components.media_source import (
    Unresolvable,
    async_browse_media,
    async_get_media_image,
    async_resolve_media,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_RESEARCH,
    COMMAND_ASSETS_SAVE,
)

from .test_asset_documents import _files, _send, storage  # noqa: F401
from .test_asset_research import _piano, asked  # noqa: F401
from .test_assets import _add, _allow
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

PHOTO = b"\xff\xd8\xff\xe0\x00\x10JFIF synthetic picture"
BOTH = int(ai_task.AITaskEntityFeature.GENERATE_DATA) | int(
    ai_task.AITaskEntityFeature.SUPPORT_ATTACHMENTS
)


@pytest.fixture
async def seeing(
    hass: HomeAssistant,
    asked: SimpleNamespace,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> SimpleNamespace:
    """The AI source can see photos; what it gets to see is kept."""
    assert await async_setup_component(hass, "media_source", {})
    hass.states.async_set(asked.entity, "unknown", {"supported_features": BOTH})
    asked.seen = []
    answer = ai_task.async_generate_data

    async def _generate(_hass: HomeAssistant, **task: Any) -> Any:
        for one in task["attachments"] or []:
            image = await async_get_media_image(hass, one["media_content_id"])
            asked.seen.append((one["media_content_id"], image))
            with pytest.raises(Unresolvable):
                await async_resolve_media(hass, one["media_content_id"], None)
        return await answer(_hass, **task)

    monkeypatch.setattr(ai_task, "async_generate_data", _generate)
    return asked


def _ask(asset_id: str | None, **more: Any) -> dict[str, Any]:
    return {"type": COMMAND_ASSETS_RESEARCH, "asset_id": asset_id, **more}


async def test_a_new_asset_is_suggested_from_its_photo(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    home: Home,  # noqa: F811
    seeing: SimpleNamespace,
) -> None:
    """BW-REQ-2732: the photo is shown only while the AI answers, and nothing is saved."""
    http = await hass_client()
    before = await _ok(home.admin, {"type": COMMAND_ASSETS_LIST})
    assert before["can_research"] and before["can_show_photos"] and before["currency"]
    seeing.answer = {
        "name": "Synthetic grand piano",
        "type": "Musical instrument",
        "detail_maker": "A Maker",
        "detail_serial_number": "SYN-12345",
        "detail_model": "Number syn-12345",
        "detail_year": "1918",
        "value": 12000,
        "value_reason": "Similar ones sell for 10,000 to 14,000.",
        "value_source": "https://synthetic.example/sales",
    }
    types = {one["type"]: one for one in before["types"]}
    photo = await _send(http, "small.jpg", PHOTO)
    answer = await _ok(
        home.admin, _ask(None, said={"name": "", "about": "  From  a\n sale "}, photos=[photo])
    )
    ((address, image),) = seeing.seen
    assert image.content == PHOTO and image.mime_type == "image/jpeg"
    assert await async_get_media_image(hass, address) is None, "gone once it has answered"
    listed = await async_browse_media(hass, "media-source://htbw")
    assert listed.children == []
    (task,) = seeing.tasks
    assert "From a sale" in task["instructions"] and "called" not in task["instructions"]
    assert hass.config.currency in task["instructions"]
    options = task["structure"].schema["type"].config["options"]
    assert len(options) == len(types)
    found = {one["field"]: one for one in answer["suggestions"]}
    assert "detail:model" not in found, "others may see it, so it can't repeat the serial number"
    assert found["name"]["value"] == "Synthetic grand piano"
    assert found["detail:serial_number"]["value"] == "SYN-12345"
    assert found["value"] == {
        "field": "value",
        "value": "12000",
        "source": "https://synthetic.example/sales",
        "reason": "Similar ones sell for 10,000 to 14,000.",
    }
    seeing.answer = {"type": options[0]}
    answer = await _ok(home.admin, _ask(None, said={"name": "A piano"}))
    (chosen,) = answer["suggestions"]
    assert chosen["field"] == "type" and chosen["value"] in types
    assert "called: A piano" in seeing.tasks[-1]["instructions"]
    assert seeing.tasks[-1]["attachments"] is None
    assert await _ok(home.admin, {"type": COMMAND_ASSETS_LIST}) == before


async def test_only_a_picture_without_camera_details_is_shown(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    home: Home,  # noqa: F811
    seeing: SimpleNamespace,
) -> None:
    """BW-REQ-2732: where a photo was taken never leaves the home."""
    http = await hass_client()
    for content in (b"%PDF-1.7", PHOTO + b"Exif\x00\x00GPS", PHOTO + b"0" * 4 * 1024 * 1024):
        photo = await _send(http, "one.jpg", content)
        answer = await _call(home.admin, _ask(None, photos=[photo]))
        assert answer["error"]["code"] == "asset_photo"
        answer = await _call(home.admin, _ask(None, photos=[photo]))
        assert answer["error"]["code"] == "asset_photo", "it isn't kept waiting either"
    for wrong in (
        {"said": {}},
        {"said": {"name": " "}},
        {"said": {"room": "Den"}},
        {"said": {"about": "x" * 501}},
        {"said": {"name": 3}},
        {"photos": ["a"] * 5},
    ):
        answer = await _call(home.admin, _ask(None, **wrong))
        assert answer["error"]["code"] in ("research_too_little", "invalid_asset"), wrong
    assert not seeing.tasks
    photo = await _send(http, "one.jpg", PHOTO)
    seeing.answer = HomeAssistantError("no")
    answer = await _call(home.admin, _ask(None, photos=[photo]))
    assert answer["error"]["code"] == "research_failed"
    assert await async_get_media_image(hass, seeing.seen[0][0]) is None, "also after a failure"


async def test_an_ai_that_cannot_see_is_not_offered_photos(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,  # noqa: F811
) -> None:
    page = await _ok(home.admin, {"type": COMMAND_ASSETS_LIST})
    assert page["can_research"] and not page["can_show_photos"]
    answer = await _call(home.admin, _ask(None, photos=["synthetic"]))
    assert answer["error"]["code"] == "research_unavailable"
    await _allow(home.admin, ["household"], [])
    page = await _ok(home.alex, {"type": COMMAND_ASSETS_LIST})
    assert "can_research" not in page and "currency" not in page
    answer = await _call(home.alex, _ask(None, said={"name": "A piano"}))
    assert answer["error"]["code"] == "asset_not_allowed"


async def test_an_asset_that_is_there_can_be_researched_by_photo(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    home: Home,  # noqa: F811
    seeing: SimpleNamespace,
) -> None:
    """BW-REQ-2732 and BW-REQ-2734: a photo is enough, and what was paid is never sent."""
    http = await hass_client()
    plain = (await _add(home.admin, name="Synthetic Family Vase"))["asset_id"]
    asset_id = await _piano(home.admin, maker="A Maker", serial_number="SYN-12345")
    await _ok(
        home.admin,
        {"type": COMMAND_ASSETS_SAVE, "asset_id": plain, "changes": {"worth": {"price": "4321"}}},
    )
    seeing.answer = {"detail_serial_number": "V-98765", "name": "Another", "type": "Art"}
    answer = await _ok(home.admin, _ask(plain, photos=[await _send(http, "a.jpg", PHOTO)]))
    assert [one["field"] for one in answer["suggestions"]] == ["detail:serial_number"]
    sent = seeing.tasks[-1]["instructions"]
    assert "4321" not in sent and "Family" not in sent
    answer = await _ok(home.admin, _ask(asset_id, photos=[await _send(http, "a.jpg", PHOTO)]))
    assert answer["suggestions"] == [], "its serial number is known already"


@pytest.mark.parametrize(
    "value", [True, None, "10,000-14,000", "about 5", -3, 0, 1e15, float("inf"), float("nan"), []]
)
async def test_only_one_plain_amount_is_an_estimate(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,  # noqa: F811
    value: Any,
) -> None:
    """BW-REQ-2734."""
    asked.answer = {"value": value}
    answer = await _ok(home.admin, _ask(None, said={"name": "A piano"}))
    assert answer["suggestions"] == []


async def test_an_asset_is_added_with_its_photos_or_not_at_all(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    home: Home,  # noqa: F811
    storage: Path,  # noqa: F811
) -> None:
    """BW-REQ-2733: the photo is a private document of the Asset, saved with it."""
    http = await hass_client()

    def _save(asset_id: str | None, **changes: Any) -> dict[str, Any]:
        return {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}

    async def _photos(*names: str) -> dict[str, Any]:
        return {
            "photos": [
                {"upload": await _send(http, name, PHOTO), "title": "Photo", "type": "photo"}
                for name in names
            ]
        }

    value = {"date": "2027-01-02", "amount": "12000", "method": "ai", "notes": "An estimate"}
    saved = await _ok(
        home.admin,
        _save(None, name="Synthetic Piano", value=value, papers=await _photos("a.jpg", "b.jpg")),
    )
    assert [(one["type"], one["shared"]) for one in saved["documents"]] == [("photo", False)] * 2
    assert all(one["visit"] is None for one in saved["documents"])
    assert saved["worth"]["values"][0]["method"] == "ai"
    assert len(_files(storage)) == 2
    taken = await _call(
        home.admin, _save(None, name="Synthetic Piano", papers=await _photos("c.jpg"))
    )
    assert taken["error"]["code"] and len(_files(storage)) == 2, "nothing of it is left"
    bad = await _photos("c.jpg")
    bad["photos"][0]["visit"] = "custody/x"
    assert not (await _call(home.admin, _save(None, name="Two", papers=bad)))["success"]
    visit = {"visit": (await _photos("c.jpg"))["photos"]}
    answer = await _call(home.admin, _save(None, name="Two", visit={"name": "x"}, papers=visit))
    assert answer["error"]["code"] == "no_such_asset"
    assert len(_files(storage)) == 2
    later = await _ok(home.admin, _save(saved["asset_id"], papers=await _photos("d.jpg")))
    assert len(later["documents"]) == 3 and len(_files(storage)) == 3
    assert (await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": saved["asset_id"]}))[
        "documents"
    ] == later["documents"]
