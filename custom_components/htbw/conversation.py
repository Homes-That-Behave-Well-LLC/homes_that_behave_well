"""BehavesWell Core as a Home Assistant assistant (WP-60; DL-285, DL-286, DL-287).

Every request typed in Assist or spoken to a voice device comes here first once the household
chooses BehavesWell Core as its assistant. In order: who is asking and where; what was meant
(the home's own words, then its AI source); whether they may; what is true now. What
BehavesWell doesn't recognize may go to the assistant the household chose. A refusal never does.

- **Signed in** is known. **A shared screen** is asked for a PIN only when it matters.
  **A voice** is the one Person whose allowed devices are in that Room, never surer than
  Moderate (DL-289), or whose voiceprint matched, surer when both agree (DL-293). Otherwise Guest.
- **A PIN is never kept or passed on**: a message of digits is masked before Home Assistant
  sees it as conversation, and other assistants have conversations of their own.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, replace
from typing import Literal, override

from homeassistant.components import conversation
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import intent, llm
from homeassistant.helpers.chat_session import async_get_chat_session
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.start import async_at_started

from .asset_requests import async_asset_by_words
from .assist_api import API_ID, NOT_AVAILABLE
from .assist_pin import PIN_MAX, PIN_MIN, pins
from .assist_requests import (
    Asker,
    Reply,
    Result,
    Room,
    allowed,
    async_by_words,
    people_names,
    room_of,
    rooms,
)
from .assist_service_words import NEWS
from .assist_services import async_service_by_words
from .assist_setup import ASSISTANT_NAME, fallback, not_permitted
from .assist_tools import HANDLING, BehavesWellAPI, Handling
from .assist_words import plain, the
from .authorization import linked_person_id
from .concierge_profiles import KEY_GUEST, agents, person_key
from .conversation_agents import FUNCTION_AI_CONVERSATION, async_sync_agents, called
from .function_permissions import OPERATION_CONTROL
from .models import HTBWConfigEntry
from .music_picks import async_about
from .music_requests import (
    async_music,
    async_music_by_words,
    called_in_full,
    picks,
    suggested,
)
from .music_source import Item
from .music_words import Pick, asks_another
from .person_lifecycle import ACTOR_HOME_ASSISTANT
from .person_setup import household_content
from .room_audio import async_answer_in_place, async_ask_in_place
from .room_controls import async_control_by_words
from .room_presence import likely_area
from .security_levels import OWNER_GUEST, own_resource
from .speaker import recognize_speaker
from .stt import async_heard_voice, claim_voice
from .voice_learning import learn_from

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

_MASK = "\u2022\u2022\u2022\u2022"
# What a voice device says itself after a question on the Place's speaker, so that it listens.
_CUE = "Go ahead."
_DONT_KNOW = "I don't know how to do that yet."
_HEARD_KEPT = 50
# Seconds in which "something else" means another pick (DL-319).
_AGAIN = 600.0
_HEARD_NEWS = (
    "They were just told the first headlines of the news. If they ask about a story, get the news "
    "with htbw__get_service first and use its summary."
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HTBWConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the assistant, and offer BehavesWell's tools to the agents it made."""
    entry.async_on_unload(
        llm.async_register_api(hass, BehavesWellAPI(hass=hass, id=API_ID, name=ASSISTANT_NAME))
    )
    async_add_entities([BehavesWellAssistant(entry)])

    async def _async_sync(_hass: HomeAssistant) -> None:
        if entry.runtime_data.assist:
            await async_sync_agents(hass, entry, actor=ACTOR_HOME_ASSISTANT)

    if hass.state is CoreState.running:
        entry.async_create_task(hass, _async_sync(hass), "htbw assist agents")
    else:
        entry.async_on_unload(async_at_started(hass, _async_sync))


@dataclass(frozen=True, slots=True)
class _Said:
    text: str
    more: bool = False  # An answer is expected.
    aloud: str | None = None  # What a voice request hears instead (DL-302).


def _spoken(response: intent.IntentResponse) -> str:
    return str(response.speech.get("plain", {}).get("speech") or "")


class BehavesWellAssistant(conversation.ConversationEntity):
    """The home's assistant."""

    _attr_name = ASSISTANT_NAME
    _attr_supported_features = conversation.ConversationEntityFeature.CONTROL

    def __init__(self, entry: HTBWConfigEntry) -> None:
        """One for the household."""
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}-assist"
        # Who was last told the news in which conversation, so that "that story" means something
        # to the AI source, which didn't hear BehavesWell's own answer. Memory only.
        self._heard_news: dict[str, tuple[str | None, str | None]] = {}
        # When music was last picked, by who asked and where.
        self._picked: dict[tuple[str | None, str | None], tuple[float, Pick]] = {}
        # What was suggested to them, and whether that was the last thing said (DL-320).
        self._suggested: dict[tuple[str | None, str | None], tuple[float, Item, bool]] = {}

    @property
    @override
    def supported_languages(self) -> list[str] | Literal["*"]:
        """Any the AI source understands; BehavesWell's own words are English."""
        return "*"

    @override
    async def async_process(
        self, user_input: conversation.ConversationInput
    ) -> conversation.ConversationResult:
        """Answer one message."""
        text = user_input.text
        digits = re.sub(r"[\s.-]", "", text)
        pin = digits if digits.isdigit() else None
        if pin is not None:
            user_input = replace(user_input, text=_MASK)
        with (
            async_get_chat_session(
                self.hass, user_input.conversation_id, context=user_input.context
            ) as session,
            conversation.async_get_chat_log(self.hass, session, user_input) as chat_log,
        ):
            said = await self._async_answer(user_input, session.conversation_id, text, pin)
            chat_log.async_add_assistant_content_without_tools(
                conversation.AssistantContent(agent_id=self.entity_id, content=said.text)
            )
            response = intent.IntentResponse(language=user_input.language)
            text = said.text
            if user_input.context.user_id is None and said.aloud is not None:
                text = said.aloud
            # On the Room's own speaker where there is one, and then the device stays quiet
            # (DL-300). After a question it says a few words, because it listens again only when
            # its own voice stops (DL-321).
            say = async_ask_in_place if said.more else async_answer_in_place
            elsewhere = user_input.context.user_id is None and await say(
                self.hass,
                self.entry,
                area_id=self._area(user_input),
                satellite_id=user_input.satellite_id,
                text=text,
            )
            if elsewhere:
                text = _CUE if said.more else ""
            response.async_set_speech(text)
            return conversation.ConversationResult(
                response=response,
                conversation_id=session.conversation_id,
                continue_conversation=said.more,
            )

    async def _async_answer(
        self,
        user_input: conversation.ConversationInput,
        conversation_id: str,
        text: str,
        pin: str | None,
    ) -> _Said:
        desk = self.entry.runtime_data.pin_desk
        account = user_input.context.user_id
        user = await self.hass.auth.async_get_user(account) if account else None
        person_id = linked_person_id(self.hass, user) if user is not None else None
        # A screen signed in as itself: somebody known to Home Assistant, but not a Person.
        shared = user is not None and person_id is None
        key = (account or "", conversation_id)
        thanks = ""
        if shared and user is not None:
            if pin is not None:
                if not pins(self.entry):
                    return _Said("Nobody has set a PIN yet. It's set on a person's own page.")
                found = await desk.async_identify(
                    self.hass, self.entry, user.id, conversation_id, pin
                )
                if found is None:
                    if desk.wait(user.id):
                        return _Said("That's too many tries. Please wait a minute.")
                    return _Said("I don't know that PIN. Please try again.", more=True)
                name = called(self.hass, self.entry, found) or next(
                    iter(people_names(self.hass).get(found, "").split()), None
                )
                thanks = f"Thanks, {name}. " if name else "Thanks. "
                if (held := desk.waiting.pop(key, None)) is None:
                    return _Said(f"{thanks}What can I do for you?", more=True)
                text = held
            person_id = desk.person(self.entry, user.id, conversation_id)
        elif pin is not None and PIN_MIN <= len(pin) <= PIN_MAX and pins(self.entry):
            if user is None:
                return _Said("Please don't say a PIN out loud. Type it on a screen instead.")
            return _Said("You're signed in, so I don't need a PIN.")
        area_id = self._area(user_input)
        asker = Asker(person_id, user, area_id=area_id)
        heard = claim_voice(self.entry, user_input.text)
        if user is None:
            # Nobody signed in: a voice device. The voice and who is there tell whose request it is.
            voice = await async_heard_voice(heard)
            who = recognize_speaker(self.hass, self.entry, area_id, voice)
            if who.clear and voice is not None and who.identity.person_id is not None:
                learn_from(self.hass, self.entry, who.identity.person_id, voice)
            asker = Asker(
                who.identity.person_id,
                voice=True,
                area_id=area_id,
                band=who.identity.band,
                match=who.match,
                devices=who.devices,
                satellite_id=user_input.satellite_id,
                why=who.why,
            )
        # "Which room?" is answered with just the room.
        if (asked := desk.waiting.pop(key, None)) is not None and self._is_room(text):
            text = f"{asked} in the {plain(text).removeprefix('in ').removeprefix('the ')}"
        reply = await self._async_reply(user_input, conversation_id, asker, text)
        if reply.which_room and (room := self._likely_room(asker)) is not None:
            # Nothing was done yet: where they probably are answers it (DL-319).
            text = f"{text} in the {plain(room.names[0]).removeprefix('the ')}"
            reply = await self._async_reply(user_input, conversation_id, asker, text)
        if reply.identify and shared and person_id is None and pins(self.entry):
            desk.waiting[key] = text
            return _Said("What's your PIN?", more=True)
        if reply.which_room:
            desk.waiting[key] = text
        return _Said(
            f"{thanks}{reply.text}", more=reply.which_room or reply.more, aloud=reply.aloud
        )

    def _likely_room(self, asker: Asker) -> Room | None:
        """Where somebody known who typed this probably is; a voice device's Room is known."""
        if asker.voice or asker.area_id is not None or asker.person_id is None:
            return None

        def _place(area_id: str) -> str | None:
            found = room_of(self.hass, self.entry, area_id)
            return found.place_id if found is not None else None

        return room_of(
            self.hass, self.entry, likely_area(self.hass, self.entry, asker.person_id, _place)
        )

    def _is_room(self, text: str) -> bool:
        said = plain(text).removeprefix("in ").removeprefix("the ")
        return said in {plain(n) for r in rooms(self.hass, self.entry) for n in r.names}

    def _area(self, user_input: conversation.ConversationInput) -> str | None:
        """The Area of the voice device asked, if it was one."""
        found = (
            er.async_get(self.hass).async_get(user_input.satellite_id)
            if user_input.satellite_id
            else None
        )
        if found is not None and found.area_id:
            return found.area_id
        device_id = user_input.device_id or (found.device_id if found is not None else None)
        device = dr.async_get(self.hass).async_get(device_id) if device_id else None
        return device.area_id if device is not None else None

    async def _async_reply(
        self,
        user_input: conversation.ConversationInput,
        conversation_id: str,
        asker: Asker,
        text: str,
    ) -> Reply:
        """BehavesWell's own words, the AI source, then the household's fallback."""
        who, now = (asker.person_id, asker.area_id), self.hass.loop.time()
        at, item, just_now = self._suggested.get(who, (now, None, False))
        if item is not None and now - at < _AGAIN:
            asked = suggested(self.hass, self.entry, text, item, just_now=just_now)
            if asked is not None:
                return await async_music(self.hass, self.entry, asker, asked)
            self._suggested[who] = (at, item, False)
        for by_words in (
            async_service_by_words,
            async_asset_by_words,
            async_music_by_words,
            async_by_words,
            async_control_by_words,
        ):
            reply = await by_words(self.hass, self.entry, asker, text)
            if reply.result is not Result.UNKNOWN:
                if reply.service == NEWS:
                    self._heard_news.pop(conversation_id, None)
                    self._heard_news[conversation_id] = (asker.person_id, asker.band)
                    if len(self._heard_news) > _HEARD_KEPT:
                        del self._heard_news[next(iter(self._heard_news))]
                return reply
        reply = await self._async_ask_ai(user_input, conversation_id, asker, text)
        if reply.result is not Result.UNKNOWN:
            return reply
        # What another assistant does can't be checked thing by thing, so being recognized by
        # evidence opens nothing there: a voice request is Guest's.
        passing = asker if asker.band is None else replace(asker, person_id=None, band=None)
        reply = await self._async_pass_on(user_input, conversation_id, passing, text)
        if reply.result is not Result.UNKNOWN:
            return reply
        return Reply(Result.ANSWERED, _DONT_KNOW, identify=asker.person_id is None)

    def _agent(self, asker: Asker) -> str | None:
        """The AI agent of this Person, or Guest's, while they may ask it."""
        owner = asker.person_id or OWNER_GUEST
        if not allowed(
            self.hass,
            self.entry,
            asker,
            owner=owner,
            capability=FUNCTION_AI_CONVERSATION,
            resource=own_resource(FUNCTION_AI_CONVERSATION, owner),
            operation=OPERATION_CONTROL,
        ):
            return None
        key = KEY_GUEST if asker.person_id is None else person_key(asker.person_id)
        try:
            held = agents(household_content(self.entry) or {}).get(key)
        except ValueError:
            return None
        if held is None:
            return None
        return next(
            (
                e.entity_id
                for e in er.async_get(self.hass).entities.values()
                if e.domain == "conversation" and e.config_subentry_id == held.agent
            ),
            None,
        )

    async def _async_ask(
        self,
        user_input: conversation.ConversationInput,
        agent: str,
        conversation_id: str,
        text: str,
        prompt: str | None = None,
    ) -> tuple[str | None, bool]:
        """Another agent's answer, and whether it asks something; None when it failed."""
        try:
            result = await conversation.async_converse(
                self.hass,
                text,
                conversation_id,
                user_input.context,
                user_input.language,
                agent,
                user_input.device_id,
                user_input.satellite_id,
                prompt,
            )
        except HomeAssistantError, ValueError:
            return None, False
        if result.response.response_type is intent.IntentResponseType.ERROR:
            return None, False
        return _spoken(result.response) or None, result.continue_conversation

    async def _async_ask_ai(
        self,
        user_input: conversation.ConversationInput,
        conversation_id: str,
        asker: Asker,
        text: str,
    ) -> Reply:
        # Somebody recognized but not surely enough for their own agent still has Guest's.
        agent = self._agent(asker)
        about: list[str] = []
        if agent is not None and asker.person_id is not None:
            # Only to their own agent, and only what they asked to be called (DL-291).
            if (name := called(self.hass, self.entry, asker.person_id)) is not None:
                about.append(
                    f"The person asking is called {name}. Be familiar with them and use their name "
                    "now and then, not in every answer."
                )
        if self._heard_news.get(conversation_id) == (asker.person_id, asker.band):
            about.append(_HEARD_NEWS)
        pick = picks(self.hass, self.entry, text)
        who = (asker.person_id, asker.area_id)
        now = self.hass.loop.time()
        if pick is None and asks_another(text) and who in self._picked:
            before, kind = self._picked[who]
            pick = kind if now - before < _AGAIN else None
        if pick is not None:
            self._picked[who] = (now, pick)
        # Their taste goes only to their own agent, never to Guest's (DL-318).
        known = asker if agent is not None else replace(asker, person_id=None, band=None)
        if pick is not None and (
            (told := await async_about(self.hass, self.entry, known, pick)) is not None
        ):
            about.append(told)
        if asker.voice:
            about.append("The answer is read aloud: no links, lists or markup.")
        if agent is None and asker.band is not None:
            agent = self._agent(replace(asker, person_id=None, band=None))
        if agent is None:
            return Reply(Result.UNKNOWN)
        room = room_of(self.hass, self.entry, asker.area_id)
        if room is not None:
            about.insert(0, f"The request comes from {the(room.names[0])}.")
        elif (room := self._likely_room(known)) is not None:
            about.insert(
                0,
                f"They are probably in {the(room.names[0])}: where a tool needs a room and they "
                "named none, use it without asking.",
            )
        handling = Handling(self.entry, asker)
        name = called(self.hass, self.entry, known.person_id) if known.person_id else None
        if pick is Pick.PLAY:
            handling.found_for = name or ""
        handling.suggests = pick is Pick.SUGGEST
        token = HANDLING.set(handling)
        try:
            # Its own conversation for each Person: nothing one said reaches another.
            answer, more = await self._async_ask(
                user_input,
                agent,
                f"{conversation_id}-ai-{asker.person_id or 'guest'}",
                text,
                " ".join(about) or None,
            )
        finally:
            HANDLING.reset(token)
        if (found := handling.suggestion) is not None:
            self._suggested[who] = (now, found, True)
            start = f"{name}, you" if name else "You"
            why = f" {handling.why.rstrip('.!?')}." if handling.why else ""
            say = f"{start} may like {called_in_full(found)}.{why} Shall I play it?"
            return Reply(Result.ANSWERED, say, more=True)
        unavailable = handling.not_available
        if answer is not None and NOT_AVAILABLE in answer:
            answer, unavailable = None, True
        if handling.refused:
            return Reply(
                Result.REFUSED, answer or "You can't use that here.", identify=handling.identify
            )
        if unavailable or (answer is None and not handling.answered):
            return Reply(Result.UNKNOWN)
        # Only where the music was all there was to it: anything more is the AI source's to say.
        # A pick may take several tries, and is said once.
        aloud = handling.aloud if handling.calls == 1 or handling.found_for is not None else None
        # After music was started there is nothing to ask, and nobody to listen to but the music.
        return Reply(
            Result.ANSWERED,
            answer or "Done.",
            aloud=aloud,
            more=more and aloud is None and handling.found_for is None,
        )

    async def _async_pass_on(
        self,
        user_input: conversation.ConversationInput,
        conversation_id: str,
        asker: Asker,
        text: str,
    ) -> Reply:
        """Ask the household's fallback, if this asker may use everything it can reach."""
        if (assistant := fallback(self.hass, self.entry)) is None:
            return Reply(Result.UNKNOWN)
        blocked = not_permitted(self.hass, self.entry, asker, assistant)
        if blocked is None or blocked:
            if blocked and asker.person_id is not None:
                named = ", ".join(sorted(blocked)[:3])
                return Reply(
                    Result.REFUSED,
                    f"{_DONT_KNOW} I can't pass it to {assistant.name}, because it can reach "
                    f"things you aren't permitted to use: {named}.",
                )
            return Reply(Result.UNKNOWN)
        _LOGGER.debug("A request was passed to the assistant %s", assistant.name)
        answer, more = await self._async_ask(
            user_input,
            assistant.conversation_engine,
            f"{conversation_id}-fallback-{asker.person_id or 'guest'}",
            text,
        )
        if answer is None:
            return Reply(Result.ANSWERED, f"{_DONT_KNOW} {assistant.name} couldn't help either.")
        # Said when it can be read, so it is clear who answered.
        said = answer if asker.voice else f"{assistant.name}: {answer}"
        return Reply(Result.ANSWERED, said, more=more)
