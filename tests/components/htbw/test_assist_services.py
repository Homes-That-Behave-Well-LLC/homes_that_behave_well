"""Calendars, mail, news, weather and lists through Assist, and other names (WP-60; DL-288).

Home Assistant's own actions are synthetic, so what BehavesWell asks of them is seen. Verifies
BW-REQ-2577 to BW-REQ-2583. Synthetic data only.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import llm
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw import assist_services, news_feed
from custom_components.htbw import conversation as assistant
from custom_components.htbw.assist_requests import Asker, Result, source_of
from custom_components.htbw.assist_service_words import Ask, ServiceAsked, read_service
from custom_components.htbw.assist_tools import HANDLING, BehavesWellAPI, Handling
from custom_components.htbw.assist_words import stems
from custom_components.htbw.commissioning import Holder, union_groups
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.vocabulary import (
    ALSO_CALLED_MAX,
    VocabularyError,
    VocabularyGroup,
    checked_also_called,
)
from custom_components.htbw.websocket import (
    COMMAND_CONNECTIONS_SAVE,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_HOME_SAVE,
)

from .test_assist import ALEX, PIN, SAM, House, _call, _ok, _permit, _pin
from .test_assist import house as with_house  # noqa: F401

NOW = "2026-12-30T15:00:00+00:00"  # A Wednesday.
TODAY = date(2026, 12, 30)
NAMES = {
    stems("Shopping List"): "todo",
    stems("Work Calendar"): "calendar",
    stems("Groceries"): "todo",
}


def test_a_headline_is_what_the_feed_says_as_plain_text() -> None:
    """DL-291: no markup, a safe link, and the caption or story beside the description."""
    made = news_feed.headline(
        {
            "title": "Ninety &amp; <b>nine</b>",
            "description": "<p>A measure of distance.</p>",
            "content": [{"value": "A caption."}],
            "link": "https://example.com/a_(b)",
            "published_parsed": (2026, 12, 30, 9, 0, 0, 2, 364, 0),
        }
    )
    assert made is not None and made.at is not None
    assert (made.title, made.summary) == ("Ninety & nine", "A measure of distance. A caption.")
    assert made.link == "https://example.com/a_%28b%29" and made.at.hour == 9
    whole = news_feed.headline({"title": "T", "summary": "Short", "content": "Short and long"})
    assert whole is not None and whole.summary == "Short and long"
    long = news_feed.headline({"title": "T", "summary": "word " * 400, "published_parsed": "bad"})
    assert long is not None and long.summary.endswith("word\u2026") and long.at is None
    for link in ("javascript:alert(1)", "https://a b", None):
        one = news_feed.headline({"title": "T", "link": link})
        assert one is not None and one.link is None
    assert news_feed.headline({"title": None}) is None


async def test_the_last_headlines_are_kept_and_the_ai_can_say_more(
    served: tuple[House, Actions],
) -> None:
    """DL-291: ten of each feed, newest first; links in writing, titles aloud, summaries for AI."""
    house, _actions = served
    hass = house.hass
    feed = MockConfigEntry(domain="feedreader", data={"url": "https://example.com/feed"})
    feed.add_to_hass(hass)
    er.async_get(hass).async_update_entity("event.feed", config_entry_id=feed.entry_id)
    for hour in (*range(3, 15), 14):
        hass.bus.async_fire(
            "feedreader",
            {
                "feed_url": "https://example.com/feed",
                "title": f"Story [{hour}]",
                "description": f"Summary {hour}",
                "link": f"https://example.com/{hour}",
                "published_parsed": (2026, 12, 30, hour, 0, 0, 2, 364, 0),
            },
        )
    hass.bus.async_fire("feedreader", {"feed_url": "https://example.com/feed"})
    hass.states.async_set("event.feed", NOW, {"title": "Story [14]", "friendly_name": "feed"})
    asked = await house.say("What's the news?")
    assert asked.text.splitlines()[:2] == [
        "The latest from feed:",
        "- [Story \\[14\\]](https://example.com/14)",
    ]
    assert len(asked.text.splitlines()) == 6
    state = hass.states.get("event.feed")
    assert state is not None
    kept = news_feed.headlines(hass, state)
    assert [h.title for h in kept] == [f"Story [{h}]" for h in range(14, 4, -1)]
    aloud = assist_services._news(
        hass, Asker(voice=True), state, "news", details=False, several=True
    )
    assert aloud == "The latest from feed: Story [14]. Story [13]. Story [12]."
    told = assist_services._news(hass, Asker(SAM), state, "news", details=True, several=False)
    assert "1. Story [14] (Wednesday, December 30, 2:00 PM). Summary: Summary 14 Link: " in told
    assert "10. Story [5]" in told


async def test_that_story_means_the_news_they_were_just_told(
    served: tuple[House, Actions], monkeypatch: pytest.MonkeyPatch
) -> None:
    """DL-291: the AI didn't hear BehavesWell's own answer, so it is told there was one."""
    house, _actions = served
    monkeypatch.setattr(
        assistant.BehavesWellAssistant,
        "_agent",
        lambda _s, asker: f"conversation.{asker.person_id}",
    )
    monkeypatch.setattr(assistant, "_HEARD_KEPT", 1)
    await house.say("Tell me more about that story")
    assert house.told is None
    first = await house.say("What's the news?")
    await house.say("Tell me more about that story", "sam", first.window)
    assert house.told is not None and "just told" in house.told
    # Two people at one shared screen, one after the other, in the same window.
    assert (await _pin(house.sam, SAM, PIN))["success"]
    assert (await _pin(house.alex, ALEX, "5937"))["success"]
    shared = await house.say("What's the news?", "tablet")
    assert "Synthetic headline" in (await house.say(PIN, "tablet", shared.window)).text
    await house.say("Tell me more about that story", "tablet", shared.window)
    assert house.told is not None and "just told" in house.told
    await house.say("5937", "tablet", shared.window)
    await house.say("Tell me more about that story", "tablet", shared.window)
    assert house.told is None, "somebody else didn't hear it"
    await house.say("What's the news?")
    await house.say("Tell me more about that story", "sam", first.window)
    assert house.told is None, "only the latest conversations are remembered"


# The words (pure) ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "capability", "first", "days"),
    [
        ("What's on my calendar?", "calendar", None, None),
        ("Do I have any meetings tomorrow morning?", "calendar", 31, 1),
        ("What's on the work calendar on Friday", "calendar", 1, 1),
        ("What's on my schedule this week?", "calendar", 30, 7),
        ("What appointments do we have next week", "calendar", 4, 7),
        ("Any events this weekend?", "calendar", 2, 2),
        ("What's the weather?", "weather", None, None),
        ("Will it rain or snow tomorrow?", "weather", 31, 1),
        ("How hot is it outside", "weather", None, None),
        ("Do I have any new e-mails?", "mail", None, None),
        ("How many emails do I have", "mail", None, None),
        ("What's the latest news?", "news", None, None),
        ("What's on the shopping lists?", "todo", None, None),
        ("Read my to-do list", "todo", None, None),
        ("groceries", "todo", None, None),
        ("Check what's on the shopping list", "todo", None, None),
    ],
)
def test_a_service_is_asked_about(
    said: str, capability: str, first: int | None, days: int | None
) -> None:
    """In the household's names or everybody's words, for the days that were named."""
    asked = read_service(said, NAMES, set(), TODAY)
    assert asked is not None and asked.capability == capability
    when = asked.when
    assert (when.first.day if when else None, when.days if when else None) == (first, days)


@pytest.mark.parametrize(
    "said",
    [
        "Open the calendar",
        "Set up a meeting tomorrow",
        "Is milk on the shopping list?",
        "What's on Alex's calendar?",
        "What's on my calendar next Monday",
        "Add milk to the sauce",
        "Add  to the shopping list",
        "Check milk on the shopping list",
        "How are you",
        "",
    ],
)
def test_what_is_only_partly_understood_is_left_to_the_ai(said: str) -> None:
    """Nothing is guessed from half a sentence."""
    assert read_service(said, NAMES, set(), TODAY) is None


def test_outside_may_be_a_room() -> None:
    """A Room's own name comes first."""
    assert read_service("How hot is it outside", {}, {"outside"}, TODAY) is None


@pytest.mark.parametrize(
    ("said", "add", "done"),
    [
        ("Add milk to the shopping list.", ("milk",), ()),
        ("Please put milk, eggs, and coffee on my list", ("milk", "eggs", "coffee"), ()),
        ("Add macaroni and cheese to groceries", ("macaroni and cheese",), ()),
        ("add a trip to the store to our shopping list please", ("a trip to the store",), ()),
        ("Check milk off the shopping list", (), ("milk",)),
        ("Check off milk on the shopping list", (), ("milk",)),
        ("Mark milk as done on the shopping list", (), ("milk",)),
        ("Take milk off of the grocery", (), ("milk",)),
    ],
)
def test_a_list_is_changed(said: str, add: tuple[str, ...], done: tuple[str, ...]) -> None:
    """Things keep the words they were said in; only commas part them."""
    asked = read_service(said, NAMES, set(), TODAY)
    assert asked is not None and (asked.capability, asked.add, asked.done) == ("todo", add, done)


@pytest.mark.parametrize(
    ("several", "one"),
    [("shelves", "shelf"), ("movies", "movie"), ("knives", "knife"), ("boxes", "box")],
)
def test_irregular_words_are_one_or_several(several: str, one: str) -> None:
    """BW-REQ-2577."""
    assert stems(several) == stems(one)


# Other names --------------------------------------------------------------------------------


def test_other_names_are_checked() -> None:
    """BW-REQ-2578: tidied, limited, and never meaning two things."""
    taken = {"shade", "lamp"}
    assert checked_also_called([" Blind ", "blind", "Shade", ""], "Shade", taken) == ("Blind",)
    assert "blind" in taken
    assert checked_also_called(None, "Shade", taken) == ()
    for raw, code in (
        (["Lamp"], "duplicate_name"),
        (["x" * 101], "name_too_long"),
        ([str(n) for n in range(ALSO_CALLED_MAX + 1)], "too_many_names"),
        ("Blind", "invalid"),
    ):
        with pytest.raises(VocabularyError) as err:
            checked_also_called(raw, "Shade", taken)
        assert err.value.code == code


def test_a_group_without_other_names_is_stored_as_before() -> None:
    """BW-REQ-2578: nothing already saved changes."""
    plain = {"name": "Shade", "capability": "covers", "entity_ids": ["cover.a"]}
    assert VocabularyGroup.from_dict(plain).to_dict() == plain
    named = {**plain, "also_called": ["Blind"]}
    assert VocabularyGroup.from_dict(named).to_dict() == named
    with pytest.raises(TypeError):
        VocabularyGroup.from_dict({**plain, "also_called": "Blind"})


def test_a_merged_place_keeps_every_members_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """BW-REQ-2578: except one that is another entry's own name there."""

    def _holder(*groups: VocabularyGroup) -> Holder:
        holder = object.__new__(Holder)
        object.__setattr__(holder, "groups", list(groups))
        return holder

    found = union_groups(
        [
            _holder(VocabularyGroup("Shade", "covers", ("cover.a",), (), ("Blind", "Lamp"))),
            _holder(
                VocabularyGroup("shade", "covers", ("cover.b",), (), ("blind", "Curtain")),
                VocabularyGroup("Lamp", "lighting", ("light.a",)),
            ),
        ]
    )
    assert [(g.name, g.entity_ids, g.also_called) for g in found] == [
        ("Shade", ("cover.a", "cover.b"), ("Blind", "Curtain")),
        ("Lamp", ("light.a",), ()),
    ]


# With Home Assistant ------------------------------------------------------------------------


class Actions:
    """Home Assistant's own actions, and what they were asked."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any], str | None]] = []
        self.fail = False
        self.events: dict[str, list[dict[str, Any]]] = {}
        self.items: list[dict[str, Any]] = [{"summary": "Milk", "uid": "1"}]
        self.forecast: list[dict[str, Any]] = []

    async def handle(self, call: ServiceCall) -> Any:
        self.calls.append((call.service, dict(call.data), call.context.user_id))
        if self.fail:
            raise HomeAssistantError("synthetic")
        entity_id = call.data["entity_id"]
        if call.service == "get_events":
            start, end = call.data["start_date_time"], call.data["end_date_time"]
            return {
                entity_id: {
                    "events": [
                        e
                        for e in self.events.get(entity_id, [])
                        if e["start"] < end and e["end"] > start[: len(e["end"])]
                    ]
                }
            }
        if call.service == "get_items":
            return {entity_id: {"items": self.items}}
        if call.service == "get_forecasts":
            return {entity_id: {"forecast": self.forecast}}
        return None


@pytest.fixture
async def served(
    with_house: House,  # noqa: F811
    hass: HomeAssistant,
    freezer: Any,
) -> tuple[House, Actions]:
    """A home calendar, weather, news and shopping list; Sam's own calendar and mailbox."""
    house = with_house
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to(NOW)
    actions = Actions()
    for domain, name, answer in (
        ("calendar", "get_events", True),
        ("todo", "get_items", True),
        ("weather", "get_forecasts", True),
        ("todo", "add_item", False),
        ("todo", "update_item", False),
    ):
        hass.services.async_register(
            domain,
            name,
            actions.handle,
            supports_response=SupportsResponse.ONLY if answer else SupportsResponse.NONE,
        )
    registry = er.async_get(hass)
    ids: dict[str, str] = {}
    for domain, platform, name, state, attributes in (
        ("calendar", "synthetic", "family", "off", {}),
        ("calendar", "synthetic", "sam", "off", {}),
        ("todo", "synthetic", "shopping", "1", {"supported_features": 5}),
        (
            "weather",
            "synthetic",
            "home",
            "sunny",
            {"temperature": 40.6, "temperature_unit": "\u00b0F", "supported_features": 1},
        ),
        ("event", "feedreader", "feed", NOW, {"title": "Synthetic headline."}),
        ("sensor", "imap", "sam_mail", "3", {}),
    ):
        made = registry.async_get_or_create(
            domain,
            platform,
            name,
            suggested_object_id=name,
            supported_features=attributes.get("supported_features", 0),
        )
        hass.states.async_set(made.entity_id, state, {"friendly_name": name, **attributes})
        ids[name] = made.id
    await _ok(house.sam, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    for capability, place in (
        ("calendar", "person"),
        ("mail", "person"),
        ("todo", "home"),
        ("weather", "home"),
        ("news", "home"),
    ):
        control = ["household"] if capability == "todo" else []
        await _permit(house.sam, capability, ["household"], control, placements={capability: place})
    await _ok(
        house.sam,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {
                "vocabulary": [
                    {
                        "name": "Shopping List",
                        "capability": "todo",
                        "resources": [ids["shopping"]],
                        "also_called": ["Groceries"],
                    },
                    {"name": "Weather", "capability": "weather", "resources": [ids["home"]]},
                    {"name": "News", "capability": "news", "resources": [ids["feed"]]},
                ]
            },
        },
    )
    await _ok(
        house.sam,
        {
            "type": COMMAND_CONNECTIONS_SAVE,
            "person_id": SAM,
            "vocabulary": [
                {
                    "name": "My Calendar",
                    "capability": "calendar",
                    "resources": [ids["sam"]],
                    "also_called": ["Work diary"],
                },
                {"name": "My Email", "capability": "mail", "resources": [ids["sam_mail"]]},
            ],
        },
    )
    actions.calls.clear()
    return house, actions


async def test_ones_own_calendar(served: tuple[House, Actions]) -> None:
    """BW-REQ-2579, BW-REQ-2580: today, another day, what is next, and as the one who asked."""
    house, actions = served
    entity = "calendar.sam"
    actions.events[entity] = [
        {
            "start": "2026-12-31T17:00:00+00:00",
            "end": "2026-12-31T18:00:00+00:00",
            "summary": "Dentist.",
            "location": "Main Street",
        }
    ]
    assert (await house.say("What's on my calendar?")).text == (
        "Nothing is on your Calendar today. Next is Dentist tomorrow at 5:00 PM."
    )
    assert actions.calls[-1][2] == house.users["sam"].id, "Home Assistant's permission applies"
    assert (await house.say("When is my next appointment?")).text == (
        "Next on your Calendar: Dentist tomorrow at 5:00 PM."
    )
    actions.events[entity] += [
        {"start": "2026-12-30", "end": "2026-12-31", "summary": "Trash day"},
        {
            "start": "2026-12-30T14:00:00+00:00",
            "end": "2026-12-30T16:30:00+00:00",
            "summary": "",
        },
    ]
    assert (await house.say("What's on my work diary today?")).text == (
        "On your Calendar today: Trash day (all day), an untitled event until 4:30 PM."
    )
    assert (await house.say("How many events are on my calendar this week?")).text.startswith(
        "There are 3 events on your Calendar in the next 7 days: Trash day today (all day)"
    )
    assert (await house.say("Do I have any meetings tomorrow?")).text == (
        "On your Calendar tomorrow: Dentist at 5:00 PM."
    )
    assert (await house.say("What's on my calendar on Saturday?")).text == (
        "Nothing is on your Calendar on Saturday."
    )
    actions.events.clear()
    assert "Nothing is coming up" in (await house.say("What's my next meeting?")).text
    actions.fail = True
    assert (await house.say("What's on my calendar?")).text == (
        "I can't reach your Calendar right now."
    )


async def test_a_persons_own_is_only_for_them(served: tuple[House, Actions]) -> None:
    """BW-REQ-2580: nobody else is answered, and a shared screen asks for the PIN first."""
    house, actions = served
    actions.events["calendar.sam"] = [
        {"start": "2026-12-30", "end": "2026-12-31", "summary": "Secret plan"}
    ]
    for said in (
        "What's on my calendar?",
        "What's on Sam's calendar?",
        "How many emails do I have",
    ):
        assert "Secret" not in (await house.say(said, "alex")).text
    assert (await house.say("What's on my calendar?", None)).text == (
        "I need to know who you are for that."
    )
    assert (await _pin(house.sam, SAM, PIN))["success"]
    asked = await house.say("What's on my calendar?", "tablet")
    assert (asked.text, asked.more) == ("What's your PIN?", True)
    told = await house.say(PIN, "tablet", asked.window)
    assert told.text == "Thanks, Sam. On your Calendar today: Secret plan (all day)."
    # Without the right, there is no answer, and nobody else is asked.
    await _permit(house.sam, "calendar", [], [])
    house.asked.clear()
    assert (await house.say("What's on my calendar?")).text == "You can't look at your Calendar."
    assert not house.asked


async def test_mail_is_only_a_number(served: tuple[House, Actions]) -> None:
    """BW-REQ-2581: what the mail service reports, and it says so when that isn't unread mail."""
    house, _ = served
    assert (await house.say("Do I have any unread emails?")).text == "Your Email has 3 messages."
    er.async_get(house.hass).async_get("sensor.sam_mail")
    house.hass.states.async_set("sensor.sam_mail", "1")
    assert (await house.say("Do I have any mail?")).text == "Your Email has 1 message."
    house.hass.states.async_set("sensor.sam_mail", "0")
    assert (await house.say("Do I have any mail?")).text == "Your Email has no messages."
    house.hass.states.async_set("sensor.sam_mail", "unavailable")
    assert "can't reach" in (await house.say("Do I have any mail?")).text
    state = house.hass.states.get("weather.home")
    assert state is not None
    house.hass.states.async_set("sensor.other", "2")
    other = house.hass.states.get("sensor.other")
    assert other is not None
    said = assist_services._mail(house.hass, other, "your Email", ServiceAsked("mail", unread=True))
    assert said.endswith("that's the number your mail service gives me.")


async def test_the_weather_and_news(served: tuple[House, Actions]) -> None:
    """BW-REQ-2579: what it is now, and the forecast of each day asked about."""
    house, actions = served
    actions.forecast = [
        {
            "datetime": "2026-12-30T12:00:00+00:00",
            "condition": "rainy",
            "temperature": 45,
            "templow": 31.4,
            "precipitation_probability": 60,
        },
        {"datetime": "2026-12-31T06:00:00+00:00", "temperature": 28},
        {"datetime": "2026-12-31T18:00:00+00:00", "temperature": 41},
        {"datetime": "2027-01-01T12:00:00+00:00"},
    ]
    assert (await house.say("What's the weather?")).text == (
        "It's sunny and 41 \u00b0F now. Today: rainy, high 45 \u00b0F, low 31 \u00b0F, "
        "60% chance of rain or snow."
    )
    assert (await house.say("Will it rain tomorrow?")).text == (
        "Tomorrow: high 41 \u00b0F, low 28 \u00b0F."
    )
    assert (await house.say("What's the weather on Friday?")).text == "Friday: no details."
    assert (await house.say("What's the weather on Saturday?")).text == (
        "I don't have a forecast for Saturday."
    )
    actions.fail = True
    assert (await house.say("What's the weather?")).text == "It's sunny and 41 \u00b0F now."
    house.hass.states.async_set("weather.home", "unavailable")
    assert "can't reach" in (await house.say("What's the weather?")).text
    assert (await house.say("What's the news?")).text == (
        "The latest from feed: Synthetic headline."
    )
    house.hass.states.async_set("event.feed", "unavailable")
    assert "nothing new" in (await house.say("What's the news?")).text
    house.hass.states.async_set("event.feed", "unknown")
    assert "nothing new" in (await house.say("What's the news?")).text


async def test_the_shopping_list(served: tuple[House, Actions]) -> None:
    """BW-REQ-2582: read, added to and checked off, by either of its names."""
    house, actions = served
    assert (await house.say("What's on the shopping list?")).text == "On the Shopping List: Milk."
    assert (await house.say("How many things are on the shopping list?")).text.startswith("I don't")
    assert (await house.say("How many are on the shopping list?")).text == (
        "There is 1 thing on the Shopping List: Milk."
    )
    assert (await house.say("Add milk, eggs and coffee, bread to groceries")).text == (
        "I added eggs and coffee and bread to the Shopping List. "
        "Milk is already on the Shopping List."
    )
    assert [c[1] for c in actions.calls if c[0] == "add_item"] == [
        {"entity_id": "todo.shopping", "item": "eggs and coffee"},
        {"entity_id": "todo.shopping", "item": "bread"},
    ]
    assert (await house.say("Check milk off my shopping list")).text == (
        "I checked milk off the Shopping List."
    )
    assert actions.calls[-1][1] == {
        "entity_id": "todo.shopping",
        "item": "1",
        "status": "completed",
    }
    assert (await house.say("Take tea off the shopping list")).text == (
        "Tea isn't on the Shopping List."
    )
    actions.items = []
    assert (await house.say("What's on the shopping list?")).text == (
        "Nothing is on the Shopping List."
    )
    actions.fail = True
    assert "can't reach" in (await house.say("What's on the shopping list?")).text
    assert "Nothing was changed" in (await house.say("Add tea to the shopping list")).text
    state = house.hass.states.get("todo.shopping")
    assert state is not None
    house.hass.states.async_set("todo.shopping", "1", {})
    assert "can't be changed" in (await house.say("Add tea to the shopping list")).text
    # Seeing it and changing it are two permissions.
    await _permit(house.sam, "todo", ["household"], [])
    assert (await house.say("Add tea to the shopping list")).text == (
        "You can't change the Shopping List."
    )
    house.hass.states.async_remove("todo.shopping")
    assert "can't reach" in (await house.say("What's on the shopping list?")).text


async def test_a_list_that_only_partly_changes_says_so(
    served: tuple[House, Actions], monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2582: success is never claimed for what failed."""
    house, _ = served
    act = assist_services._async_act

    async def _act(hass: Any, asker: Any, domain: str, action: str, data: Any, **more: Any) -> Any:
        if data.get("item") == "eggs":
            return None
        return await act(hass, asker, domain, action, data, **more)

    monkeypatch.setattr(assist_services, "_async_act", _act)
    assert (await house.say("Add tea, eggs to the shopping list")).text == (
        "I added tea to the Shopping List. I couldn't change the Shopping List for eggs."
    )


async def test_other_names_are_kept_and_recorded(served: tuple[House, Actions]) -> None:
    """BW-REQ-2578: changing only them is a change, for a Person too, and none means none."""
    house, _ = served
    held = [c for c in house.trust["connections"].values() if c["capability"] == "calendar"]
    assert [c["also_called"] for c in held] == [["Work diary"]]
    save = {
        "type": COMMAND_CONNECTIONS_SAVE,
        "person_id": SAM,
        "vocabulary": [
            {"name": "My Calendar", "capability": "calendar", "resources": [held[0]["resource"]]}
        ],
    }
    view = await _ok(house.sam, save)
    assert "also_called" not in view["vocabulary"][0]
    save["vocabulary"][0]["also_called"] = ["my calendar", "Diary"]
    view = await _ok(house.sam, save)
    assert view["vocabulary"][0]["also_called"] == ["Diary"]
    save["vocabulary"][0]["also_called"] = [str(n) for n in range(ALSO_CALLED_MAX + 1)]
    refused = await _call(house.sam, save)
    assert refused["error"]["code"] == "vocabulary_too_many_names"


async def test_the_ai_asks_for_services_as_the_person(served: tuple[House, Actions]) -> None:
    """BW-REQ-2583: its tools reach what the asker may, and nothing for nobody."""
    house, actions = served
    actions.events["calendar.sam"] = [
        {
            "start": "2026-12-31T17:00:00+00:00",
            "end": "2026-12-31T18:00:00+00:00",
            "summary": "Dentist.",
            "location": "Main Street",
        }
    ]
    api = BehavesWellAPI(hass=house.hass, id="x", name="x")
    context = llm.LLMContext("x", None, "en", "conversation", None)

    async def _use(asker: Asker, tool: str, **args: Any) -> tuple[str, Handling]:
        handling = Handling(house.entry, asker)
        token = HANDLING.set(handling)
        try:
            tools = {t.name: t for t in (await api.async_get_api_instance(context)).tools}
        finally:
            HANDLING.reset(token)
        found = await tools[tool].async_call(
            house.hass, llm.ToolInput(tool_name=tool, tool_args=args), context
        )
        return found.data["say"], handling

    sam = Asker(SAM, house.users["sam"])
    get, change = "htbw__get_service", "htbw__change_list"
    said, _ = await _use(sam, get, kind="calendar", day="2026-12-31")
    assert said == (
        "On your Calendar on Thursday, December 31: Dentist at 5:00 PM to 6:00 PM, at Main Street."
    )
    said, _ = await _use(sam, get, kind="calendar", name="diaries", days=3)
    assert "Dentist tomorrow" in said or "Nothing is called" in said
    said, _ = await _use(sam, get, kind="calendar", name="work diary", days=3)
    assert "from Wednesday, December 30 to Friday, January 1" in said
    assert "Nothing is called Kite" in (await _use(sam, get, kind="calendar", name="Kite"))[0]
    assert "YYYY-MM-DD" in (await _use(sam, get, kind="weather", day="soon"))[0]
    assert (await _use(sam, change, action="add", items=["tea", "jam"]))[0] == (
        "I added tea and jam to the Shopping List."
    )
    assert "checked Milk off" in (await _use(sam, change, action="check_off", items=["Milk"]))[0]
    assert (await _use(sam, change, action="add", items=[" "]))[0] == "What should it be?"
    for args in ({"kind": "calendar"}, {"kind": "calendar", "name": "Work diary"}):
        said, handling = await _use(Asker(None), get, **args)
        assert "who you are" in said and handling.refused and handling.identify


async def test_the_ai_can_say_where_an_answer_came_from(served: tuple[House, Actions]) -> None:
    """BW-REQ-2583: the integration, once each, and never a mailbox's own name."""
    house, _ = served
    api = BehavesWellAPI(hass=house.hass, id="x", name="x")
    context = llm.LLMContext("x", None, "en", "conversation", None)

    async def _get(asker: Asker, tool: str = "htbw__get_service", **args: Any) -> Any:
        token = HANDLING.set(Handling(house.entry, asker))
        try:
            tools = {t.name: t for t in (await api.async_get_api_instance(context)).tools}
        finally:
            HANDLING.reset(token)
        called = llm.ToolInput(tool_name=tool, tool_args=args)
        return (await tools[tool].async_call(house.hass, called, context)).data

    sam = Asker(SAM, house.users["sam"])
    assert (await _get(sam, kind="weather"))["sources"] == ["synthetic"]
    assert (await _get(sam, kind="email"))["sources"] == ["IMAP"]
    added = await _get(sam, "htbw__change_list", action="add", items=["tea"])
    assert added["sources"] == ["synthetic"]
    room = await _get(sam, "htbw__get_room_values", room="Den", what="temperature")
    # Not registered in Home Assistant: its own name, with no integration to add.
    assert len(room["sources"]) == 1 and "(" not in room["sources"][0]
    (sensor,) = room["sources"]
    state = next(s for s in house.hass.states.async_all() if s.name == sensor)
    registry = er.async_get(house.hass)
    made = registry.async_get_or_create("sensor", "synthetic", "x", suggested_object_id="known")
    house.hass.states.async_set(made.entity_id, "1", {"friendly_name": "Known"})
    known = house.hass.states.get(made.entity_id)
    assert known is not None
    assert source_of(house.hass, known, named=True) == "synthetic (Known)"
    assert source_of(house.hass, state) is None
    # Nothing was read, so there is nothing to name.
    assert "sources" not in await _get(Asker(None), kind="calendar")


async def test_nothing_is_said_when_records_cannot_be_read_or_nothing_is_set_up(
    served: tuple[House, Actions], monkeypatch: pytest.MonkeyPatch
) -> None:
    """What isn't set up is left to whoever else may know; two lists are asked about."""
    house, _ = served
    hass, entry = house.hass, house.entry
    alex = Asker(ALEX, house.users["alex"])
    asked = ServiceAsked("calendar", ask=Ask.VIEW)
    assert (await assist_services.async_answer(hass, entry, alex, asked)).result is Result.UNKNOWN
    real = assist_services.services
    shopping = next(s for s in real(hass, entry, alex) if s.group.capability == "todo")
    hass.states.async_set("todo.other", "0", {"supported_features": 5, "friendly_name": "Other"})
    twice = assist_services.replace(
        shopping,
        group=NamedResources("Lists", "todo", (*shopping.group.resources, "todo.other")),
    )
    monkeypatch.setattr(assist_services, "services", lambda *_: [twice])
    said = await assist_services.async_answer(hass, entry, alex, ServiceAsked("todo", add=("tea",)))
    assert said.text.startswith("Do you mean the Shopping List (shopping) or")

    def _broken(*_: Any) -> Any:
        raise ValueError("synthetic")

    monkeypatch.setattr(assist_services, "services", _broken)
    assert "can't read" in (await assist_services.async_answer(hass, entry, alex, asked)).text
    assert (
        "can't read" in (await assist_services.async_named(hass, entry, alex, asked, "Kite")).text
    )
    assert assist_services.offered(hass, entry, alex) == []
    assert "don't know how" in (await house.say("Tell me the synthetic thing")).text
