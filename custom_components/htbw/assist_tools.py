"""What the home's AI source may do for whoever is asking (WP-60; DL-285, DL-287).

Home Assistant's own way to give an AI tools (``helpers.llm``). The AI only works out what was
meant: each tool runs ``assist_requests``, which decides permission as everywhere else.

The tools exist only while BehavesWell itself is handling a request, and work for that asker
alone. The same AI agent used any other way gets none.
"""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, override

import probatio
from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm

from .assist_api import NOT_AVAILABLE
from .assist_requests import (
    Asker,
    Reply,
    Result,
    async_change_posture,
    async_find,
    posture_names,
    room_of,
    room_posture,
    room_values,
    rooms,
)
from .assist_words import plain
from .const import DOMAIN
from .models import HTBWConfigEntry


@dataclass
class Handling:
    """The request BehavesWell is handling now, and what its tools did."""

    entry: HTBWConfigEntry
    asker: Asker
    refused: bool = False
    identify: bool = False
    not_available: bool = False
    answered: bool = False


HANDLING: ContextVar[Handling | None] = ContextVar("htbw_assist_handling", default=None)


class _Tool(llm.Tool):
    integration = DOMAIN

    def __init__(self, handling: Handling) -> None:
        """Work for this request only."""
        self.handling = handling

    async def _async_reply(self, hass: HomeAssistant, args: dict[str, Any]) -> Reply:
        raise NotImplementedError

    @override
    async def async_call(
        self, hass: HomeAssistant, tool_input: llm.ToolInput, llm_context: llm.LLMContext
    ) -> llm.ToolResult:
        """Do it as the asker, and keep whether it was refused."""
        reply = await self._async_reply(hass, self.parameters(tool_input.tool_args))
        if reply.result is Result.REFUSED:
            self.handling.refused = True
            self.handling.identify |= reply.identify
        elif reply.result is Result.ANSWERED:
            self.handling.answered = True
        return llm.ToolResult(
            {"result": reply.result.value, "say": reply.text or "BehavesWell doesn't know that."}
        )

    def _room(self, hass: HomeAssistant, name: str | None) -> Any:
        entry, asker = self.handling.entry, self.handling.asker
        if not name:
            return room_of(hass, entry, asker.area_id)
        wanted = plain(name).removeprefix("the ")
        return next((r for r in rooms(hass, entry) if wanted in {plain(n) for n in r.names}), None)


_NO_ROOM = Reply(Result.ANSWERED, "Which room do you mean?")


class FindTool(_Tool):
    """Where something is."""

    name = "htbw__find_item"
    description = "Find which room something with a tracker is in, such as a watch, phone or bag."
    parameters = probatio.Schema({probatio.Required("item"): str})
    annotations = llm.ToolAnnotations(read_only=True)

    @override
    async def _async_reply(self, hass: HomeAssistant, args: dict[str, Any]) -> Reply:
        return await async_find(hass, self.handling.entry, self.handling.asker, args["item"])


class RoomValuesTool(_Tool):
    """What a Room's devices say now."""

    name = "htbw__get_room_values"
    description = (
        "Get what the devices in a room say now, such as its temperature, and its Room Posture. "
        "Leave room out for the room the request came from; leave what out for everything. "
        "When what isn't found, leave it out and answer from everything there."
    )
    parameters = probatio.Schema({probatio.Optional("room"): str, probatio.Optional("what"): str})
    annotations = llm.ToolAnnotations(read_only=True)

    @override
    async def _async_reply(self, hass: HomeAssistant, args: dict[str, Any]) -> Reply:
        entry, asker = self.handling.entry, self.handling.asker
        if (room := self._room(hass, args.get("room"))) is None:
            return _NO_ROOM
        if "posture" in args.get("what", "").casefold():
            return room_posture(hass, entry, asker, room)
        return room_values(hass, entry, asker, room, args.get("what") or None)


class PostureTool(_Tool):
    """Change a Room's posture."""

    name = "htbw__set_room_posture"
    description = "Change a room's Room Posture: what the room is being used for right now."

    @property
    def parameters(self) -> probatio.Schema:  # type: ignore[override]
        """The household's own postures."""
        names = sorted(posture_names(self.handling.entry).values())
        return probatio.Schema(
            {probatio.Optional("room"): str, probatio.Required("posture"): probatio.In(names)}
        )

    @override
    async def _async_reply(self, hass: HomeAssistant, args: dict[str, Any]) -> Reply:
        entry, asker = self.handling.entry, self.handling.asker
        if (room := self._room(hass, args.get("room"))) is None:
            return _NO_ROOM
        chosen = next(p for p, n in posture_names(entry).items() if n == args["posture"])
        return await async_change_posture(hass, entry, asker, room, chosen)


class NotAvailableTool(_Tool):
    """Nothing here does what was asked."""

    name = "htbw__not_available"
    description = "Call this when somebody asks for something in the home that no other tool does."
    annotations = llm.ToolAnnotations(read_only=True)

    @override
    async def _async_reply(self, hass: HomeAssistant, args: dict[str, Any]) -> Reply:
        self.handling.not_available = True
        return Reply(Result.UNKNOWN, NOT_AVAILABLE)


class BehavesWellAPI(llm.API):
    """BehavesWell's tools, for the request it is handling."""

    @override
    async def async_get_api_instance(self, llm_context: llm.LLMContext) -> llm.APIInstance:
        """Its tools, or none when BehavesWell isn't handling a request."""
        handling = HANDLING.get()
        tools: list[llm.Tool] = []
        if handling is not None:
            tools = [FindTool(handling), RoomValuesTool(handling)]
            if posture_names(handling.entry):
                tools.append(PostureTool(handling))
            tools.append(NotAvailableTool(handling))
        return llm.APIInstance(api=self, api_prompt="", llm_context=llm_context, tools=tools)
