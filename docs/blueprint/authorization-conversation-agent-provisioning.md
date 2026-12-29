# Native-First Deviation Record: Conversation Agent Provisioning

> **Document status: Active — deviation record required by §6.2 of the
> [distribution and quality standard](../governance/home-assistant-distribution-and-quality-standard.md)
> (DL-175).** Owner approved 2026-12-28 for this use case only
> ([DL-243](../governance/decision-ledger.md) clause 6). Creates no other authority.

| Field | Content |
|---|---|
| A. Requirement | One conversation agent per permitted Person and one for Guest, carrying that Person's Persona, so a household without Home Assistant skills never sets one up by hand (DL-243 clause 5) |
| B. Native mechanism | A conversation agent is a config subentry of type `conversation` of the AI provider's config entry, added and changed by the provider's own subentry flow, normally run by a person in Settings |
| C. Evidence | Home Assistant Core 2026.12.4 source: `config_entries.ConfigSubentryFlowManager`; the `config_flow.py` of `openai_conversation`, `anthropic`, `google_generative_ai_conversation`, `ollama`, `open_router`, `llama_cpp`, `litellm` and `ovhcloud_ai_endpoints` |
| D. Why native use alone is not enough | Home Assistant has no per-Person agent setting, and its conversation action takes no instructions for one request; the household would have to create and maintain every agent by hand |
| E. Alternatives investigated | AI Task instructions per request (no conversation); a BehavesWell conversation agent in front of the provider (replaces a native component); writing the subentry directly (skips the provider's validation). None chosen |
| F. Deviation | BehavesWell, on an administrator's save, starts and completes the provider's own flow in code, and removes the subentries it created |
| G. Functional differences | None in the result: an ordinary agent, visible and editable in Home Assistant |
| H. Security | Administrators only. The agent is given no Home Assistant control access, checked after every write. Template code in a Persona is refused, because the instructions field is a template. No provider credential is read or stored. The Persona is sent to the provider, and the screen says so |
| I. Compatibility | *Documented internal implementation*: a provider may change its form. A form BehavesWell does not recognize stops the change and is reported; nothing is guessed |
| J. Maintenance | Check the providers' flows at each Home Assistant release that changes them |
| K. Performance | One short flow per change; the provider's entry may reload after it |
| L. Gold / Platinum | No rule is claimed from this; no effect identified on an existing rule |
| M. Required tests | Create, update, remove, no control access, template refusal, unrecognized form, provider unavailable, changed in Home Assistant, role loses the permission, reset |
| N. Approval | **Approved by the Owner, 2026-12-28:** "I approve the ledger entry" (DL-243) |
| O. Exact scope | Conversation agents for Persons and Guest on the Home's AI source. No other integration's settings, no other kind of subentry |
| P. Renewed approval | Any other integration or subentry kind; giving an agent control access; writing provider records without the provider's flow |
