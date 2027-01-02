# Release 1.0 Implementation Baseline

> **Document status: Operational — OWNER ACCEPTED execution baseline for BehavesWell Core Release 1.0,
> Home Assistant Edition (DL-199, accepted at `4514adc`), beneath the OWNER APPROVED DESIGN BASIS
> (DEC-24, DL-198, at `def35ef7a1f989b45f565cfd6a923c9ff355ae46`).**
> Creates no architecture authority: the [decision ledger](../governance/decision-ledger.md), accepted
> contracts and [foundation-architecture.md](foundation-architecture.md) prevail
> ([authority order](../governance/authority-order.md)). Tables between `generated` markers are rebuilt
> from [registers/requirements.json](registers/requirements.json),
> [registers/work-packages.json](registers/work-packages.json) and
> [registers/code-map.json](registers/code-map.json) into
> [registers/release-1-baseline.json](registers/release-1-baseline.json) by `python
> scripts/blueprint/blueprint.py inventory`; edit the registers, not the tables. Version 1.42.0, 2027-01-02 (DL-342: what nothing measures for an Asset is kept as advice, and shown for the whole home, in Core 0.77.0; nothing is accepted); 1.41.0, 2027-01-02 (DL-341: an Asset's picture is shown with its descriptions, in Core 0.76.0; nothing is accepted); 1.40.0, 2027-01-02 (DL-340: the AI asks about an Asset and proposes for every measure, in Core 0.75.0; nothing is accepted); 1.39.0, 2027-01-02 (DL-339: an Asset researched from photos, also while it is added, in Core 0.74.0; nothing is accepted); 1.38.0, 2027-01-02 (DL-338: the papers of a check-out and its return, in Core 0.73.0; nothing is accepted); 1.37.0, 2027-01-02 (DL-337: a recorded visit plans its care and brings its papers, in Core 0.72.0; nothing is accepted); 1.36.0, 2027-01-01 (DL-336: checking an Asset out and in, in Core 0.71.0; nothing is accepted); 1.35.0, 2027-01-01 (DL-335: the documents of an Asset, in Core 0.70.0; nothing is accepted); 1.34.0, 2027-01-01 (DL-334: an Asset's regular care and its to-do list, in Core 0.69.0; nothing is accepted); 1.33.0, 2027-01-01 (DL-333: an Asset's purchase, values and insurance list, in Core 0.68.0; nothing is accepted); 1.32.0, 2027-01-01 (DL-332: an Asset's care profile, in Core 0.67.0; nothing is accepted); 1.31.0, 2027-01-01 (DL-331: an Asset's green, yellow or red status, At Risk and water, in Core 0.66.0; nothing is accepted); 1.30.0, 2027-01-01 (DL-330: each environment limit on one line with a green, yellow or red dot, in Core 0.65.0; nothing is accepted); 1.29.0, 2027-01-01 (DL-329: the household's asset types, and environment limits under Stewardship with a range bar, in Core 0.64.0; nothing is accepted); 1.28.0, 2027-01-01 (DL-328: the Assets page is one list, in Core 0.63.0; nothing is accepted); 1.27.0, 2027-01-01 (DL-327: an Asset's tracker and placement, in Core 0.62.0; nothing is accepted); 1.26.0, 2027-01-01 (DL-326: an Asset's operating conditions, with research, in Core 0.62.0; nothing is accepted); 1.25.0, 2027-01-01 (DL-325: research sends the serial number and can tell about the maker, in Core 0.61.0; nothing is accepted); 1.24.0, 2027-01-01 (DL-324: the home's AI suggests what an Asset's record is missing, in Core 0.60.0; nothing is accepted); 1.23.0, 2027-01-01 (DL-323: an Asset's descriptions are Guest, Owner and Insurance, in Core 0.59.1; nothing is accepted); 1.22.0, 2027-01-01 (DL-322: Asset records, pages, labels and what is told about them, in Core 0.59.0; nothing is accepted); 1.21.0, 2027-01-01 (DL-321: a question is asked on the room's speaker, in Core 0.58.0; nothing is accepted); 1.20.0, 2027-01-01 (DL-320: a question keeps the conversation open, in Core 0.58.0; nothing is accepted); 1.19.0, 2027-01-01 (DL-319: Assist uses the Room a Person is probably in, in Core 0.57.0; nothing is accepted); 1.18.0, 2027-01-01 (DL-318: the home picks music when asked, in Core 0.56.0; nothing is accepted); 1.17.0, 2027-01-01 (DL-317: what is playing is shown on a Place's and Entire Home's Overview, in Core 0.55.0; nothing is accepted); 1.16.0, 2027-01-01 (DL-316: how soon music follows goes by the level for where the Person is, in Core 0.54.0; nothing is accepted); 1.15.0, 2027-01-01 (DL-315: music that follows a Person is shown on their Overview under Continuity, in Core 0.53.0; nothing is accepted); 1.14.0, 2027-01-01 (DL-314: where music plays is chosen apart from spoken answers, and every speaker in a Place is lowered, in Core 0.52.0; nothing is accepted); 1.13.0, 2027-01-01 (DL-313: how soon music follows each Person, in Core 0.51.0; nothing is accepted); 1.12.0, 2027-01-01 (DL-312: music that follows a Person, in Core 0.50.0; nothing is accepted); 1.11.0, 2027-01-01 (DL-311: WP-26 accepted and closed, its open items moved); 1.10.0, 2027-01-01 (DL-310: what Setup says about an echo, in Core 0.49.1; nothing is accepted); 1.09.0, 2027-01-01 (DL-309: where a request came from, in Core 0.49.0; nothing is accepted); 1.08.0, 2027-01-01 (DL-308: a Room's speakers together, in Core 0.48.0; nothing is accepted); 1.07.0, 2027-01-01 (DL-307: music requests in Activity & Evidence, and Guest's activity, in Core 0.47.0; nothing is accepted); 1.06.0, 2027-01-01 (DL-306: what is playing in every room, in Core 0.46.1; nothing is accepted); 1.05.0, 2027-01-01 (DL-305: each light's resume level and color on its Place's Overview, in Core 0.46.0; nothing is accepted); 1.04.0, 2027-01-01 (DL-305: lights and room controls by request, with a resume level for each light, in Core 0.45.0; nothing is accepted); 1.03.0, 2027-01-01 (DL-304: the last song played in a Place, in Core 0.44.0, and the order of what follows; nothing is accepted); 1.02.0, 2027-01-01 (DL-303: Guest's music choices and the house playlist, in Core 0.43.0; nothing is accepted); 1.01.0, 2026-12-31 (DL-302: each Person chooses what is said when they ask for music, in Core 0.42.0; nothing is accepted); 1.00.0, 2026-12-31 (DL-301: music by request, My playlist, moving music and a Merged Place's own speaker group and volumes, in Core 0.41.0; nothing is accepted); 0.99.0, 2026-12-31 (DL-299, DL-300: voice enrollment and comparison are Owner accepted, and a Room's volumes, learned volume and answers on its speaker are built in Core 0.40.0); 0.98.0, 2026-12-31 (DL-298: WP-20, WP-21, WP-25 and WP-73 are Owner accepted and complete, and the Extended Intelligence permission moves to WP-80); 0.97.0, 2026-12-31 (DL-296, DL-297: how sure a voice request is, in points, and learning from everyday requests, in Core 0.39.0 and App 0.7.0; nothing is accepted); 0.96.0, 2026-12-31 (DL-295: Person Setup shows what each certainty level takes, in Core 0.38.0; nothing is accepted); 0.95.0, 2026-12-31 (DL-293, DL-294: everyday voice requests are compared, in Core 0.37.0; nothing is accepted); 0.94.0, 2026-12-31 (DL-292: calibrated Match Levels and Train your voiceprint, in Core 0.36.0 and App 0.6.0; nothing is accepted); 0.93.0, 2026-12-31 (DL-291: web search by choice, the last headlines and a preferred name, in Core 0.35.0; nothing is accepted); 0.92.0, 2026-12-31 (DL-290: "Who am I?" answered with the reason, in Core 0.34.1; nothing is accepted); 0.91.0, 2026-12-31 (DL-289: voice requests recognized by the devices a Person allowed, up to Moderate, in Core 0.34.0; nothing is accepted); 0.90.0, 2026-12-31 (DL-288: names as one or several with other names, and calendars, mail, news, weather and lists in Assist, in Core 0.33.0; nothing is accepted); 0.89.0, 2026-12-31 (DL-287: the first BehavesWell Core assistant in Assist, with the PIN and the fallback, in Core 0.32.0; nothing is accepted); 0.88.0, 2026-12-31 (DL-286: the Assist icon in the top bar, in Core 0.32.0; nothing is accepted); 0.87.0, 2026-12-31 (DL-285, documentation only: BehavesWell Core in Assist; nothing is built or accepted); 0.86.0, 2026-12-31 (DL-284: Device Detectors and which device decides the Room, in Core 0.31.0; nothing is accepted); 0.85.0, 2026-12-31 (DL-283: trackers offered for a Person, in Core 0.30.0; nothing is accepted); 0.84.0, 2026-12-31 (DL-282: Device Trackers in Person Setup, in Core 0.29.0; nothing is accepted); 0.83.0, 2026-12-31 (DL-281: a Place's Room Environment shows its Bluetooth proxies, presence sensors and who is probably there, in Core 0.28.0; nothing is accepted); 0.82.0, 2026-12-30 (DL-280: which Room a Person is probably in and who it probably was, shown only, in Core 0.27.0; nothing is accepted); 0.81.0, 2026-12-30 (DL-279: every Save recorded with its before and after, the shared details popup and the explanation standard, in Core 0.26.0; nothing is accepted); 0.80.0, 2026-12-30 (DL-278: Activity & Evidence from Core's own records, the first part of WP-30B, in Core 0.25.0; nothing is accepted); 0.79.0, 2026-12-30 (DL-277: Home Assistant's rounding and icons for readings, and accurate wording, in Core 0.24.1; nothing is accepted); 0.78.0, 2026-12-30 (DL-276: moving a capability asks first, control includes view, and the Overview and Entire Home refinements, in Core 0.24.0; nothing is accepted); 0.77.0, 2026-12-30 (DL-275: a solid background for the Voice Evidence and Explainability App icons; nothing is accepted at runtime); 0.76.0, 2026-12-30 (DL-274: the BehavesWell Core square icon; nothing is accepted at runtime); 0.75.0, 2026-12-30 (DL-273 completed in Core 0.23.0: Framework, Entire Home with Overview and Setup, and the words for the home and the household; nothing is accepted); 0.74.0, 2026-12-30 (DL-273: Overview shows everything set up, To view decides who sees its details, and the Home gets its own page; nothing is accepted); 0.73.0, 2026-12-30 (DL-272: Core Settings decides what Places and People show; new capabilities are added automatically and used only once an administrator chooses or accepts; nothing is accepted); 0.72.0, 2026-12-29 (DL-271: each Home Assistant tracker of a Person may help recognize them only once they or their caretaker turn it on; nothing is accepted); 0.71.0, 2026-12-29 (DL-270: the approved voice assistant audio capture may also be used for the household voice accuracy test; nothing is accepted); 0.70.0, 2026-12-29 (DL-269: a Voiceprint keeps improving from everyday voice requests, added to WP-91 and built after the accuracy test; nothing is built or accepted); 0.69.0, 2026-12-29 (DL-268: voice matching and its accuracy test go ahead of the Identity fusion rules, so WP-91 no longer waits for WP-23; the comparison is built in the Voice Evidence App and gives no ratings until it is calibrated; nothing is accepted); 0.68.0, 2026-12-29 (DL-267: enrollment phrases can be recorded through a voice assistant, an approved Native-First deviation; built, not tried on a real one, nothing is accepted); 0.67.0, 2026-12-29 (DL-266: who recorded each enrollment phrase and with what is kept in Core; recording through a voice assistant confirmed as Release 1.0 work, not built; nothing is accepted); 0.66.0, 2026-12-29 (DL-265: a consent with no voiceprint and no unfinished enrollment ends; built, nothing is accepted); 0.65.0, 2026-12-29 (DL-264: an enrollment can be finished within 30 days where recordings are kept, a caretaker enrolls a Minor, and a caretaker does the whole page; built, nothing is accepted); 0.64.0, 2026-12-29 (DL-263: Voice Enrollment gives consent and records the ten phrases, and Delete removes the voiceprint and the consent; built, nothing is accepted); 0.63.0, 2026-12-29 (DL-262: only an administrator changes a Person's Role and Minor; the Person and their caretakers change the rest of the page; nothing is accepted); 0.62.0, 2026-12-29 (DL-261: Confirm person is seeded from the Open, Confirm and Strict starting points: off, Moderate, and Very High with a 2nd approval; Room Posture and everyday readings are off; nothing is accepted); 0.61.0, 2026-12-29 (DL-260: how sure to be who asks is one of the five established identity levels, None, Low, Moderate, High or Very High, in place of None, Fairly sure and Very sure; nothing is accepted); 0.60.0, 2026-12-29 (DL-259: Confirm person on each capability, and None, Fairly sure or Very sure with an optional 2nd approval on each thing set up for the Home, a Room, a Person or Guest, in place of Open, Confirm and Strict; no voice request uses it yet and nothing is accepted); 0.59.0, 2026-12-29 (DL-258: a security level, Open, Confirm or Strict, on each capability in place of identity levels; voice policy is its own section in Milestone 4; no voice request uses either yet and nothing is accepted); 0.58.0, 2026-12-29 (DL-257: approval on the person's own phone or tablet approved for security and occupancy, not built or verified; temperature, humidity and air quality are Convenience; valves and water heaters need a spoken confirmation; nothing accepted); 0.57.0, 2026-12-29 (DL-256: thermostats and shades are Convenience, and door access is its own strict capability; nothing accepted); 0.56.0, 2026-12-29 (WP-24: access and disclosure are evaluated as pure rules, and an identity level a restore put back is listed; no voice request or Concierge uses the evaluation yet and nothing is accepted); 0.55.0, 2026-12-29 (WP-24: the identity level of each service a Person or the Home has set up, DL-248 clause 7; nothing evaluates it yet and nothing is accepted); 0.54.0, 2026-12-29 (WP-70: every module is more than 95 % tested; nothing accepted); 0.53.0, 2026-12-29 (DL-254: after a restore, removals stand, what was given again is paused and confirmed item by item, and only what changed is told; automated tests only, nothing accepted); 0.52.0, 2026-12-29 (DL-190 built by WP-24: a restored backup is checked against the household's revocation reference before anything sensitive is served; automated tests only, nothing accepted); 0.51.0, 2026-12-29 (DL-253: test coverage of every module is measured, a voice profile is deleted rather than removed in the interface's words, and translation of the pages is scheduled for Milestone 6; nothing accepted); 0.50.0, 2026-12-29 (DL-252: the household's energy, water and gas meters are read, never changed, from Home Assistant's Energy dashboard, a view-only capability of the Home; nothing accepted); 0.49.0, 2026-12-29 (DL-251: a capability starts with the Household role, locks and alarm panels with view only, and learned behavior starts on for lights and speakers only; nothing accepted); 0.48.0, 2026-12-29 (DL-250: the section is named Capability settings and permissions, and each capability explains its settings; nothing accepted); 0.47.0, 2026-12-29 (DL-249: Capability permissions has one card for each capability; nothing accepted); 0.46.0, 2026-12-29 (DL-248: a device or service chosen once appears in every Framework section that applies, rules in Setup and current values in Overview, and household control of learned behavior; nothing built or accepted); 0.45.0, 2026-12-29 (DL-247: an administrator chooses Home, Person, Room or Ignore beside each capability in Capability permissions, and one vocabulary pattern for Rooms, People and the Home; BW-REQ-2415 to BW-REQ-2418; nothing accepted); 0.44.0, 2026-12-28 (DL-246: the household's Areas, then Home Assistant's integration categories, decide the suggested Room, Person or Home, and household energy, water and gas use is a Home capability; every Place device offered to Rooms; nothing accepted); 0.43.0, 2026-12-28 (WP-24: the Permission Change Impact Review, BW-REQ-2343; DL-245: voice consent and capture only for the Person or their caretaker; nothing accepted); 0.42.0, 2026-12-28 (DL-244: an administrator may reset any Person's BehavesWell setup and set up any Person's calendars, lists and mailboxes, never their voice consent; WP-21 and WP-25; nothing accepted); 0.41.0, 2026-12-28 (WP-25 IN PROGRESS: a Person's own calendars, lists and mailboxes in htbw.trust, connected and seen only by that Person; DL-139, DL-242, DL-243; nothing accepted); 0.40.0, 2026-12-28 (DL-243: Persona, preferred voice, Minor instructions and one conversation agent per permitted Person and Guest in htbw.household, WP-83 IN PROGRESS; defect corrected: consent withdrawal after a native Person deletion no longer depends on the order Home Assistant removes its records; nothing accepted); 0.39.0, 2026-12-28 (DL-243: Home resources in htbw.household managed in Core Settings (WP-26 IN PROGRESS), conversation agents allocated to WP-83; BW-REQ-2390 to BW-REQ-2405; nothing accepted); 0.38.0, 2026-12-28 (DL-242: capability catalog derived from installed integrations, Person- and Place-scoped capabilities, Capability permissions, the Home mailbox and calendar in Core Settings, CAP-012 and the Person Setup part of WP-83 moved to MS-2; nothing accepted); 0.37.0, 2026-12-28 (DL-241: Core 0.18.0 Framework pages and Room Posture Owner accepted at requirement level (WP-24, WP-21); BW-REQ-2371 to BW-REQ-2378; Room Status refinement in Core 0.19.0, not accepted); 0.36.0, 2026-12-28 (DL-240: BW-REQ-2345 to BW-REQ-2370; GAP-54 corrected in Core 0.17.0 (a Place Overview that cannot change the Posture says why), function information popovers, explained Repairs recovery, Voice Identity consent disclosure; GAP-44, GAP-49, GAP-50 and GAP-55 resolved, their building left with the owning packages; nothing accepted); 0.35.0,
> 2026-12-28 (DL-239, documentation only: BW-REQ-2339 to BW-REQ-2344 not started under CAP-041 and WP-24; defect GAP-54 recorded, Room Posture not accepted; no runtime change); 0.34.0, 2026-12-28 (DL-238: htbw.truth built in its minimum portion, each Physical Place's current Room Posture with history, restored at a restart without replay; Merged Place Room Posture synchronization and Unmerge preservation, BW-REQ-2336 to BW-REQ-2338, Core 0.16.0, WP-24 IN PROGRESS; 0.33.0,
> 2026-12-28 (DL-237: the capability catalog snapshot in htbw.household written only by Refresh Capabilities, function permissions keyed by catalog identifier, Guest the default role, role-level caretaker eligibility, Core 0.15.0, WP-24 and WP-21 IN PROGRESS; 0.32.0,
> 2026-12-28 (DL-236: Room Posture vocabulary and per-Place participation in htbw.household, the current Posture in runtime memory, the Room Posture BehavesWell function in the function-first permissions, independent Core Settings saves, BW-REQ-2323 to BW-REQ-2329, Core 0.14.0, WP-24 IN PROGRESS; 0.31.0,
> 2026-12-27 (DL-235: household role registry in htbw.household and function permissions in htbw.trust managed in Core Settings, server-side evaluate_function with the Guest role profile, caretaker consent grant issued with the assignment, BW-REQ-2318 to BW-REQ-2322, Core 0.13.0, WP-21 and WP-24 IN PROGRESS; 0.30.0, 2026-12-27 (DL-234: Role, Minor and Caretaker as three direct controls with one Save, caretaker-managed consent derived from Minor or an active caretaker, Minor caretakers of a Person refused, Role values from the backend (Household only; taxonomy open), Core 0.12.0, WP-21 IN PROGRESS; 0.29.0, 2026-12-25 (DL-233: the DL-57 caretaker grant in htbw.trust managed through one administrator workflow, BW-REQ-2314 to BW-REQ-2317, delegated provide and withdraw consent under a current grant, Core 0.11.0, WP-21 IN PROGRESS; 0.28.0, 2026-12-24 (DL-232: caretaker correction, BW-REQ-2309 to BW-REQ-2313, GAP-51 resolved, delegated consent built behind the server-side authority chain and refused until the WP-24 grant, Core 0.10.1, WP-21 IN PROGRESS; 0.27.0, 2026-12-24 (DL-230: Core 0.9.0 WP-21 consent check Owner accepted at cb071af, BW-REQ-1217 accepted; DL-231: Minor and Requires Caretaker designations and caretaker relationships, BW-REQ-2300 to BW-REQ-2308, WP-21 IN PROGRESS; 0.26.0, 2026-12-24 (WP-21 IN PROGRESS: DL-56 Voice Identity consent in htbw.trust, the Person lifecycle coordinator and Contract D cleanup, Core 0.9.0, Issue #225; CAP-021 implemented and automated verified partial; 0.25.1, 2026-12-24 (DL-229: Core 0.8.1 WP-20 retest Owner accepted at 528afb9, eight CAP-020 requirements accepted, WP-20 IN PROGRESS; 0.25.0, 2026-12-23: DL-228: WP-20 People lifecycle and Guest alignment, no native Person deletion from Core, the Person Setup reset contract allocated to existing packages, Core 0.8.1, WP-20 IN PROGRESS, Issue #267; 0.24.0: DL-227: WP-20 People alignment and native Person administration, Core 0.8.0, WP-20 IN PROGRESS, Issue #267; 0.23.0: WP-20 IN PROGRESS, Issue #267, Core 0.7.0; 0.22.0: DL-226: MA-1 Owner accepted; resource selector PASS; DEC-06 OWNER APPROVED, Keep; WP-17
> evidence accepted with 12 CAP-013 requirements; BW-REQ-1581 accepted; WP-10, WP-15, WP-16, WP-17 COMPLETED;
> Issues #238 and #241 closed; CAP-112 reconciled, 8 carried, none accepted; WP-20 dependency-ready); 0.21.0,
> 2026-12-23 (DL-225: WP-19A COMPLETED and Owner accepted on Core 0.6.1 at `d4b10c5`, BW-REQ-2274 to
> BW-REQ-2280 OWNER ACCEPTED, CAP-115 owner accepted partial with BW-REQ-2281 standing, sidebar navigation an
> explicit platform exception, Issue #266 CLOSED; BW-REQ-2271 accepted on reused evidence; CAP-112 reviewed, no
> further acceptance; WP-17 awaits Owner acceptance of its evidence; WP-20 BLOCKED by WP-15); 0.20.0,
> 2026-12-23 (WP-19A built: CAP-115 implemented and automated verified, BW-REQ-2274 to BW-REQ-2280 AUTOMATED
> VERIFIED, WP-19A IN_PROGRESS awaiting Owner acceptance; DL-224: integration-wide scope and completion gate
> BW-REQ-2281, release gate G-L); 0.19.0,
> 2026-12-22 (DL-222: MA-1 Owner results recorded, five PASS and Rename functional PASS, MA-1 not complete, no
> requirement-level acceptance; DL-223: Core-wide Unsaved Changes Protection approved, new feature CAP-115 with
> BW-REQ-2274 to BW-REQ-2280, NOT STARTED, delivered by WP-19A in MS-1, APPROVED_NOT_BUILT); 0.18.0,
> 2026-12-22 (DL-221: Delivery Map approved; WP-16 IN_PROGRESS with prerequisite WP-13 and PLACES AUTOMATED VERIFICATION
> PASSED; CAP-011 and CAP-112 readiness corrected; a legacy change is pending only while its package is open, so
> CAP-003 and CAP-006 lose the refactor flag; BW-REQ-1581 amended to DL-162); 0.17.0,
> 2026-12-22 (DL-220: WP-19 Owner runtime acceptance PASS on Core 0.6.0 at `f5d5d6d`; COMPLETED; no requirement of its
> own; Phase 2 capabilities stay deferred; BW-REQ-2271 carried to WP-15); 0.16.0,
> 2026-12-22 (DL-219: WP-11 and WP-12 Owner runtime acceptance PASS on Core 0.6.0 at `f5d5d6d`, requirement level
> BW-REQ-2273 and BW-REQ-2264 to BW-REQ-2270 and BW-REQ-2272; WP-14 governance accepted; all three COMPLETED;
> BW-REQ-2273 added from DL-218 clause 1; feature-level acceptance limited to the requirements it covered;
> WP-19 unchanged); 0.15.0,
> 2026-12-22 (DL-216 to DL-218: DEC-07, DEC-13 and DEC-15 Owner approved; WP-14 governance (reconfiguration-flow
> recorded EXEMPT, no Gold claim), WP-11 narrow-screen navigation and WP-12 Room Environment Primary Authority
> IN PROGRESS on Core 0.6.0; BW-REQ-2264 to BW-REQ-2272 added; BW-REQ-0083 and BW-REQ-0088 amended in place;
> the DEC-13 coverage condition cleared; not accepted); 0.14.0,
> 2026-12-22 (DL-215: WP-19 Place Overview and Setup, Phase 1, authorized and IN PROGRESS, Issue #265: Overview and
> Setup tabs for Places and Merged Places on Core 0.5.0, presentation only; the Concierge helper inventory prepared;
> WP-11, WP-12, WP-14 and WP-15 unchanged; no requirement minted or changed; not accepted); 0.13.0,
> 2026-12-22 (DL-214: the Owner-approved Places, People and Assets UI direction recorded as
> [../patterns/core-object-experience-standard.md](../patterns/core-object-experience-standard.md). It governs the
> UI of WP-11, WP-12, WP-20 to WP-25, WP-30B, WP-32, WP-50, WP-51 and WP-62 when they are implemented. The Room
> Overview's Audio & Media and Room Status acceptance is gated on the Concierge helper inventory. No package scope,
> status or requirement changed, and nothing is implemented); 0.12.0,
> 2026-12-22 (DL-213: WP-18 Owner accepted on Core 0.4.1 at `3bc17e6` and COMPLETED, Issue #264 closed; BW-REQ-2251,
> BW-REQ-2252, BW-REQ-2254 to BW-REQ-2258 and BW-REQ-2260 to BW-REQ-2263 accepted at requirement level; BW-REQ-2253 and
> BW-REQ-2259 open (O-1, O-2), limits O-3 and O-4 recorded; future extensions not accepted); 0.11.1,
> 2026-12-22 (DL-212: WP-18 remediation on Core 0.4.1, Issue #264: Connected Storage is configured only in its own
> section, the Voice Evidence section shows it read-only, the combined save is retired; BW-REQ-2263 added; not
> accepted); 0.11.0, 2026-12-22 (DL-211: WP-18 authorized and IN PROGRESS, Issue #264: Integration Settings menu and the Connected Storage
> Dependency Lock, superseding the IC-2 guided combined clear of DL-202 from Core 0.4.0; BW-REQ-2251 to BW-REQ-2262 added;
> not accepted); 0.10.0, 2026-12-21 (DL-209: Foundation Progression Gate Owner approved; WP-13 COMPLETED with a qualified Owner acceptance, deferred
> obligations D-1 to D-11 carried by release gates; no requirement newly accepted; Release 1.0 not accepted; WP-17 dependency-ready); 0.9.0,
> 2026-12-21 (DL-208: X-1 successful Household Store-loss recovery path Owner accepted; BW-REQ-2047 and BW-REQ-2081
> accepted at requirement level; failure paths and WP-13 as a whole not accepted); 0.8.1,
> 2026-12-21 (#263 G1 runtime evidence and UI finding F-1 recorded in registers/work-packages.json; not Owner
> acceptance); 0.8.0, 2026-12-21 (DL-207: PE-04 Owner approved; CAP-010 is Release 1.0, carried by CAP-009 through BW-REQ-2078; not runtime
> acceptance); 0.7.1, 2026-12-21 (DL-205: DEC-24 status references corrected, DEC-24 stays OWNER APPROVED by DL-198; DL-206: the
> enrolled-Voiceprint deletion verification is associated with WP-22; PE-04 Owner decision prepared, still open;
> the X-1 Store-loss procedure is prepared in Issue #263, not executed); 0.7.0, 2026-12-21 (DL-204: WP-13 IC-3 Owner accepted on Core 0.3.3 at `72d62e6`, Issue #262 closed; WP-13 stays
> IN PROGRESS; its remaining obligations are tracked in Issue #263); 0.6.1, 2026-12-21 (WP-13 IC-3 implemented on Core 0.3.3, Issue #262, not accepted: the household Voice
> Identity settings held in htbw.household with recovery evidence); 0.6.0, 2026-12-21 (DL-203: PE-03 Owner approved; the household Voice Identity settings are held in
> htbw.household and the options flow stays their surface; PE-04 reconciled and still open; WP-13 IC-3
> tracked in Issue #262); 0.5.0, 2026-12-21 (DL-202: WP-13 IC-2 defect remediation Owner accepted on Core 0.3.2, recorded per
> requirement; Issue #232 closed; WP-13 stays IN PROGRESS); 0.4.0,
> 2026-12-20 (DL-201: DEC-16 decided; WP-13 authorized and IN PROGRESS, Issue #232); 0.3.0,
> 2026-12-20 (DL-200: WP-13A Owner accepted at IC-1, recorded per requirement); 0.2.0, 2026-12-20
> (DL-199: accepted; metric reporting corrected; WP-13A authorized, Issue #231); 0.1.0, 2026-12-20
> (Issue #226). **WP-13A and WP-13 are complete** (DL-200; DL-209: qualified Owner acceptance, Foundation
> Progression Gate OWNER APPROVED, deferred obligations D-1 to D-11 carried by the release gates). **WP-18 is
> complete** (DL-213: Integration Settings and the Connected Storage Dependency Lock, Owner accepted on Core 0.4.1,
> Issue #264 closed). WP-17 (DL-210, Foundation conformance evidence, Issue #238) is authorized and IN PROGRESS;
> every other package needs its own Owner
> authorization (DL-209 authorizes continuation of Release 1.0 under the approved architecture, not a specific
> package). Release 1.0 is not accepted.

## 1. What this baseline answers

Each question is answered by a governed record, not by conversation:

| Question | Record |
|---|---|
| What are we building, and which requirement requires it? | Requirements register (permanent `BW-REQ` IDs, DL-182); section 3 |
| What have we already built, and what must be refactored? | `code-map.json` reconciliation; section 4 |
| Which work package delivers each requirement, under which issue? | `work-packages.json`; sections 5 and 7 |
| What is next, why, and what does it depend on? | Sections 6 and 9 |
| How is it verified and accepted? | Section 10 and each package's definition of done |
| What remains before Release 1.0 is complete? | Section 3 metrics and section 10 gates |

The chain for every requirement is **release → capability → work package → GitHub issue →
implementation → verification → evidence → Owner acceptance**. The machine-checkable matrix is
`release-1-baseline.json` (`requirements`): for each Release 1.0 requirement, its capability,
component, contract, work packages, governing issues, delivery status, blockers, existing test
evidence, implementation state, verification path and Owner acceptance state. Statements stay in the
requirements register; the matrix holds only delivery data, keyed by the permanent ID.

## 2. Architecture baseline

- **Design basis:** foundation-architecture.md, foundation-decision-package.md and
  registers/foundation.json at `def35ef7a1f989b45f565cfd6a923c9ff355ae46`, as amended by DL-190 to DL-196
  and read with DL-197 (DEC-24, DL-198). The Foundation architecture is SUBSTANTIALLY COMPLETE.
- **Governance is exception-driven** (DL-198). A specific architectural question is escalated only
  when implementation reveals a material contradiction, a required contract is missing, an unresolved
  decision directly blocks implementation, test evidence disproves an accepted assumption, a proposed
  implementation violates an accepted boundary, or a consequential new Owner decision is required. Each
  exception names the affected requirement, contract and work package and the smallest decision, and
  preserves unaffected work (section 11).
- **Open decisions** are resolved before the behaviour they control is built; an unrelated open
  decision blocks nothing whose requirements and contracts are settled.

## 3. Release 1.0 scope and completeness metrics

Scope is the requirements register's Release 1.0 allocation (R1-FOUNDATION, R1-COMMITTED and the
R2-DEPENDENCY interface, DL-181), not every active requirement.

<!-- generated:metrics -->
| # | Metric | Value | Source | Counting rule |
|---|---|---|---|---|
| 1 | Total active requirements | 2735 | requirements.json | status ACTIVE |
| 2 | Release 1.0 requirements | 2698 | requirements.json | release 1.0 (R1-FOUNDATION, R1-COMMITTED, R2-DEPENDENCY) |
| 3 | Release 1.0 requirements already implemented (in whole or part) | 1337 | requirements.json implementation.status | implementation status other than NOT STARTED (feature-level evidence). Not a delivery status and not additive with metrics 4 to 6: it is the sum of REFACTOR REQUIRED, RETAIN, PARTIALLY IMPLEMENTED and the implemented requirements that are BLOCKED or VERIFICATION ONLY (see the reconciliation below the delivery table) |
| 4 | Requirements needing refactoring | 276 | this register | implemented, and a module of its feature is REFACTOR or REPLACE in code-map.json while a work package making that change is not COMPLETED (DL-221) |
| 5 | Requirements not yet implemented | 1201 | this register | delivery NOT YET IMPLEMENTED (excludes blocked, verification-only and R2 dependency) |
| 6 | Requirements blocked by open decisions or definition | 119 | this register | a definition gap or a decision condition on the requirement itself |
| 7 | Cross-cutting or shared requirements | 746 | this register | mapped to more than one Release 1.0 work package |
| 8 | Requirements without work-package coverage | 0 | this register | no Release 1.0 work package |
| 9 | Requirements without governing issue coverage | 0 | this register | no issue on any of its work packages |
| 10 | Requirements without a verification path | 0 | this register | no work package with defined tests |
| 11 | Release 1.0 work packages | 50 | work-packages.json | release R1 or R2-DEPENDENCY, or a sub-package of one |
| 12 | Work packages READY | 3 | this register | no open blocking decision; every prerequisite COMPLETE |
| 13 | Work packages WAITING | 22 | this register | a prerequisite is not COMPLETE |
| 14 | Work packages BLOCKED by decisions | 5 | this register | an open blocking decision |
| 15 | Work packages with existing implementation | 16 | code-map.json | a source module mapped to it or to its capabilities |
| 16 | Work packages requiring new implementation | 34 | work-packages.json | track T2 or T3 |
| 17 | Work packages with Owner acceptance evidence | 18 | work-packages.json; capabilities.json | a COMPLETED package with a recorded Owner acceptance, or a capability with recorded Owner acceptance (legacy, feature level; re-verified after refactoring) |
| 18 | Missing or unresolved delivery dependencies | 0 | work-packages.json | a prerequisite outside the Release 1.0 plan or unknown |
| 19 | Release acceptance gates without defined evidence | 0 | work-packages.json release_gates | gate with no evidence |
| 20 | Known Release 2.0 dependencies (requirements) | 45 | this register | R2-DEPENDENCY requirements (CAP-162) built in Release 1.0 |
<!-- /generated:metrics -->

Each Release 1.0 requirement has exactly one delivery status (counting rules in the metrics table;
"cross-cutting" is a separate flag, so nothing is double-counted). Metric 3 ("already implemented")
is implementation evidence, not a delivery status: it overlaps the delivery statuses, and the last
column below shows how (planning correction recorded in DL-199):

<!-- generated:delivery -->
| Delivery status | Requirements | Of which already implemented (metric 3) |
|---|---|---|
| IMPLEMENTED - REFACTOR REQUIRED | 276 | 276 |
| IMPLEMENTED - RETAIN (RE-VERIFY) | 430 | 430 |
| PARTIALLY IMPLEMENTED - COMPLETION REQUIRED | 466 | 466 |
| NOT YET IMPLEMENTED | 1201 | 0 |
| BLOCKED BY DECISION OR DEFINITION | 119 | 6 |
| VERIFICATION ONLY | 63 | 61 |
| RELEASE 2.0 DEPENDENCY (BUILT IN 1.0) | 45 | 0 |
| OWNER ACCEPTED (REQUIREMENT LEVEL) | 98 | 98 |
| **Total (metric 2)** | 2698 | 1337 |

Delivery statuses are mutually exclusive and add up to metric 2. Metric 3 counts implementation evidence, not a delivery status, so it overlaps them as the last column shows; adding metric 3 to metrics 4 to 6 counts those requirements twice.
<!-- /generated:delivery -->

**Release 2.0 exclusions.** The Extended Intelligence appliance, its IF-11 side, knowledge store,
governed ingestion and real-appliance integration testing (CAP-160, WP-81), Advanced Analytics
(CAP-165, WP-85) and the Household Knowledge Provider pipeline (CAP-151, unassigned) are not built in
Release 1.0. Release 1.0 builds only the Core-side IF-11 boundary and its stub tests (CAP-162, WP-80),
dormant unless an appliance is explicitly configured and authorized; Core never becomes the gateway to
sources the appliance connects to independently (DL-195; package section 30.1). Every other release
allocation is unchanged.

## 4. Legacy architecture reconciliation

**Rule (Owner direction, 2026-12-20).** Every implementation built before the approved Foundation
architecture is evaluated against it. Each mismatch is assigned to a Release 1.0 work package and its
issue; refactoring is sequenced before the development that depends on it (checked by `blueprint.py
validate`); conforming code is retained, not rewritten. **No legacy implementation is Release 1.0
complete because it works or passes its original tests**: every retained module is re-verified in its
work package, and earlier runtime evidence (Slice 2, P-09) is re-confirmed after the refactoring.

**The principal mismatch.** Room, Merged Place, vocabulary and Room Interaction configuration is
persisted in config subentries (Issue #162 decision B) and household Voice Identity settings in the
entry options. DL-191 requires one household config entry without subentries, configuration in
`htbw.household` with one verified commit, authority in `htbw.trust`, and recovery evidence versioned
forward. WP-13A builds the Store layer without household-visible change; WP-13 then moves every
configuration record and adapts recovery; the subentry carrier is retired only after the Owner accepts
the replacement at runtime.

<!-- generated:legacy -->
| Module | Disposition | Discrepancy | Required change | Work packages | Issues | When |
|---|---|---|---|---|---|---|
| __init__.py | REFACTOR | Setup loads no Stores, has no initialization markers or corruption classification; Room subentries are created and migrated (async_migrate_entry from the #201 per-Room entries); removal does not remove Stores. | WP-13A: StoreSet setup with markers and C1 to C9 (ConfigEntryNotReady/ConfigEntryError, NF-16), runtime data carries the Stores. WP-13: remove the subentry hierarchy and the #201 migration chain (no migration tooling for disposable HA-DEV data, DL-197; subject to DEC-16). WP-72: async_remove_entry removes the Stores (RM-1, RM-2, RM-4). WP-13A part implemented (Issue #231): StoreSet setup with markers and C1 to C9 before the update listener, reconciliation at every setup, Stores removed with the Integration; Owner accepted at IC-1 (DL-200). WP-13 part implemented (Issue #232; not accepted): household entry version 3 without subentries; async_migrate_entry refuses versions 1 and 2 (DEC-16, DL-201); setup refreshes the runtime view from htbw.household, tracks references, reconciles recovery under the configuration lock and listens for Area deletion; no reload per save. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): setup moves Household Settings still in the entry into htbw.household before anything reads them, without a reload. | WP-13A, WP-13, WP-72 | #231, #232, #240, #262, #263 | First: WP-13A precedes every dependent package; WP-13 before WP-14, WP-15, WP-17 and People (WP-20). |
| authorization.py | RETAIN | — | Command authorization (household user, admin writes, proxy fails closed) conforms. WP-24 adds policy evaluation from htbw.trust beside it. | WP-24 | #251 | Extended in WP-24. |
| commissioning.py | REFACTOR | Persists or reads Room, Merged Place or vocabulary configuration in config subentries (Issue #162 decision B, DL-162). DL-191 (DEC-03): one household config entry without subentries; configuration in htbw.household with one verified commit (CR-1 to CR-4). Multi-subentry writes use compensating rollback operations instead of one commit. | WP-13: keep Merged Place distribution, ownership and unmerge rules; replace the rollback-based multi-subentry write with one verified htbw.household commit and pending_operations. WP-13 part implemented (Issue #232; not accepted): every operation returns record changes committed in one verified htbw.household write (household.async_commit); the rollback operations are removed. | WP-13 | #232, #262, #263 | WP-13. |
| config_flow.py | REFACTOR | Room subentry flows (Add Room, reconfigure) exist; the options flow holds household settings ("Retain Enrollment Recordings", Voice Identity enabled) beside the External Storage path. | WP-13: retire the Room subentry flows once the Store replacement is accepted at runtime; move household settings that are not provider connections to htbw.household (placement confirmed in the WP-13 Native-First assessment); keep the household config flow, Voice Evidence discovery and the External Storage path. WP-14: reconfiguration-flow evidence for the new model (DEC-07). WP-13 part implemented (Issue #232; not accepted): Room subentry flows removed (no subentry types; VERSION 3) at implementation rather than after acceptance, because DEC-16 (DL-201) leaves no subentry configuration for them to serve. Household Voice Identity settings stayed in options pending PE-03 (resolved by DL-203). WP-13 IC-2 remediation (Issue #232; Owner accepted at IC-2, DL-202): a new storage path and Voice Identity are saved together after the proposed path passes the same checks as the periodic check; on refusal nothing is saved. Ownership of these settings was unchanged at IC-2. WP-13 IC-2 storage clearing (Issue #232; Owner accepted at IC-2, DL-202): the path field is suggested, never defaulted, so a cleared path is persisted as unconfigured; clearing it while Voice Identity is on runs the guided warning and the existing governed Voice Identity removal before the path is cleared; any other registered storage dependency without a guided removal blocks the clear; the acknowledgment is a checkbox. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): Voice Identity household enablement and "Retain Enrollment Recordings" are held in htbw.household; the options flow keeps its fields, steps, checks and guided removal, commits htbw.household first with one verified write and then the entry (External Storage Path); a refused or unverified household write saves nothing; a settings-only change reloads the entry itself; the installation retention choice is left in the entry for setup to move. WP-18 (Issue #264; DL-211; Owner accepted, DL-213): the options flow is a native menu, Connected Storage first (connected_storage, or connected_storage_locked while a governed extension depends on it), then the Voice Evidence section (voice_evidence); the Connected Storage Dependency Lock supersedes the IC-2 guided combined clear, which is removed (storage_clear, storage_clear_cancel); a storage change is re-checked against extensions.py at submit; the Voice Identity disablement step and its deletion lifecycle are unchanged; "Enable Core access (Voice Identity)" is offered only while the App is installed and available or Voice Identity is on. WP-18 remediation (Issue #264; DL-212; Owner accepted, DL-213): the Voice Evidence section never offers a storage field and shows the location and storage health read-only; the combined storage-and-enablement save and its proposed-path provisioning are removed. | WP-13, WP-14, WP-18 | #226, #232, #262, #263, #264 | WP-13 (after WP-13A); subentry flows retired only after Owner runtime acceptance of the replacement. |
| const.py | RETAIN | — | Subentry type constants removed with WP-13. | WP-13 | #232, #262, #263 | WP-13 (constants only). |
| diagnostics.py | REFACTOR | Reads subentries; reports no Store state. | WP-13A: report Stores, markers, generation and pending operations with redaction; WP-20 onward: Person partition redacted. WP-13A part implemented (Issue #231): Store conditions, markers, generation and operation counts, no content; Owner accepted at IC-1 (DL-200). WP-13 part implemented (Issue #232; not accepted): Place records with redacted identifiers; recovery area-case counts. WP-13 deployment traceability (Issue #232; Owner accepted at IC-2, DL-202): the deployment record (installed version, source commit, deployment time) written by scripts/deploy-to-ha.ps1 after a verified deployment, and whether it matches the installed manifest; Voice Identity removal-in-progress. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): retention read from htbw.household; settings_held_in says where the Household Settings are held, never their values beyond the existing retention field. | WP-13A, WP-13 | #231, #232, #262, #263 | WP-13A. |
| environment.py | RETAIN | — | Projection kept; environmental authority behaviour changes only under DEC-13 (WP-12), after WP-13. | WP-12 | #226 | WP-12. |
| extensions.py | RETAIN | — | New in WP-18 (Owner accepted, DL-213): the governed storage-dependency inventory (Voice Evidence only), lock evaluation (enabled, turning off, cleanup incomplete or unknown state blocks) and the Voice Evidence installed, available, enabled and ready states. A storage dependency is added only with its approved contract and the extension lifecycle checklist. | WP-18 | #264 | WP-18. |
| external_storage.py | RETAIN | — | WP-13A/WP-24: the RM-9 revocation reference branch (DL-190) is added; WP-72: branch removal at Core removal. | WP-72 | #240 | Extended later; no refactor. |
| foundation.py | REFACTOR | The retrieval seam iterates subentries. | WP-13: keep get_room_interaction_assignments(hass, room_id, function) unchanged; source becomes htbw.household. | WP-13 | #232, #262, #263 | WP-13. |
| interaction.py | RETAIN | — | Pure projection over commissioned data; input source changes with WP-13 only. | WP-15 | #226 | Verified in WP-15. |
| inventory.py | RETAIN | — | No change. | WP-15 | #226 | Verified in WP-15. |
| models.py | REFACTOR | Runtime data carries no Stores. | WP-13A: HTBWRuntimeData gains the StoreSet; the #201 record dataclass is kept. WP-13A part implemented (Issue #231): runtime data carries the StoreSet; Owner accepted at IC-1 (DL-200). WP-13 part implemented (Issue #232; not accepted): runtime data carries the household records; Rooms keyed by Area. | WP-13A, WP-13 | #231, #232, #262, #263 | WP-13A. |
| operations.py | RETAIN | — | No change. | WP-15 | #226 | Verified in WP-15. |
| panel.py | RETAIN | — | No change. | WP-15 | #226 | Verified in WP-15. |
| recovery.py | REFACTOR | RecoveryStore protects Merged Place subentries only; the trigger is subentry deletion. | WP-13A: reuse RecoveryStore patterns (versioned Store, verified writes, events). WP-13: trigger adapted to member-Area deletion and Store loss; schema versioned forward under the same key for Places and People records; C2 whole-configuration restore. P-09 stays accepted until the Owner accepts the adapted trigger at runtime (X-1). WP-13A part implemented (Issue #231): recovery Store marker, C4 (marked and empty is lost, never restarted silently) and rebuild after acknowledgement; Owner accepted at IC-1 (DL-200). WP-13 part implemented (Issue #232; not accepted): schema 1.2 under the same key (1.1 Merged Place snapshots migrated); every Place and Merged Place tracked with its generation; triggers: deleted Area or member Area (Reattach or Remove permanently) and a record lost without a governed change (Restore or Remove permanently); C2 whole rebuild. X-1 Owner runtime acceptance pending. WP-13 IC-2 remediation (Issue #232; Owner accepted at IC-2, DL-202): placeholders name a deleted Area by the Place recorded for it, never by matching another Area. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): the Household Settings have their own evidence entry, refreshed after every verified commit; a C2 rebuild restores them with the Places, never partially. | WP-13A, WP-13 | #231, #232, #262, #263 | WP-13A (patterns), WP-13 (triggers); X-1 Owner runtime acceptance before the subentry trigger is retired. |
| repairs.py | REFACTOR | Fix flow text and trigger assume deletion from the Integration page. | WP-13: keep Restore and Remove permanently; adapt the trigger wording; add the C2 to C5 and Reattach fix flows (WP-13A for C-cases, WP-13 for Places). WP-13A part implemented (Issue #231): StoreLostFlow for C2, C3, C4 (and C5 classification); Owner accepted at IC-1 (DL-200). WP-13 part implemented (Issue #232; not accepted): RecordRecoveryFlow (Restore, Remove permanently), AreaRecoveryFlow (Reattach to an Area the household chooses, Remove permanently), StoreLostFlow with C2 restore from evidence or start empty, and start afresh for a residual Store. WP-13 IC-2 remediation (Issue #232; Owner accepted at IC-2, DL-202): Reattach refusals name the chosen Area; dialog strings name the Place and the deleted Area. | WP-13A, WP-13 | #231, #232, #262, #263 | WP-13A, WP-13. |
| stores.py | RETAIN | — | New in WP-13A (Issue #231; Owner accepted at IC-1, DL-200): GovernedStore and StoreSet (htbw.household, htbw.trust, recovery Store markers), verified writes with read-back through a second Store instance, generation counter, pending_operations, reconciliation skeleton, Repairs for C2 to C9. WP-13 puts configuration in htbw.household and adds C2 restore from evidence; WP-30B adds the C10 outbox; WP-72 completes removal. WP-13 part implemented (Issue #232; not accepted): commit lock, configuration lock, C2 restore write, and the RESIDUAL condition (content an earlier installation left is never adopted or deleted automatically). | WP-13A, WP-13 | #231, #232, #262, #263 | WP-13A; extended by WP-13. |
| repairs_support.py | RETAIN | — | Re-verify against htbw.household reads in WP-13. | WP-13 | #232, #262, #263 | Verified in WP-13. |
| room_config.py | REFACTOR | Builds Room subentry data. | WP-13: selectors and validation kept; output becomes htbw.household records. | WP-13 | #232, #262, #263 | WP-13. |
| storage.py | REPLACE | Config-subentry-backed persistence of Room Interaction Function Assignments and vocabulary. | WP-13: replaced by htbw.household records through the WP-13A StoreSet; the accepted #201 record shape is kept. The module is removed when the subentry carrier is retired. WP-13 part implemented (Issue #232; not accepted): Place and Merged Place records of htbw.household, validated whole, and record changes applied with an expected-state check. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): a validated settings section in htbw.household content (read whole or not at all); household_setting reads it, else an installation choice not yet moved. | WP-13 | #232, #262, #263 | WP-13, after WP-13A. |
| household.py | RETAIN | — | New in WP-13 (Issue #232; not accepted): the one commit path for household configuration: one verified htbw.household write, in-memory refresh without a reload, recovery evidence refreshed and released in the same step, references tracked again. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): async_commit_settings commits Household Settings with one verified write and refreshes their recovery evidence in the same lock; async_adopt_installation_settings moves settings still in the entry into htbw.household at setup, then removes them from the entry (CR-1); a value already held wins; an unverified move leaves the entry unchanged. | WP-13 | #232, #262, #263 | WP-13. |
| subjects.py | REFACTOR | Reads Room subentries for Place discovery. | WP-13: read Places and Merged Places from htbw.household; native Area reads unchanged. WP-13 part implemented (Issue #232; not accepted): reads Place records from the runtime view of htbw.household. | WP-13 | #232, #262, #263 | WP-13. |
| vocabulary.py | REFACTOR | Vocabulary groups stored in Room and Merged Place subentry data. | WP-13: capability rules kept; group storage moves to htbw.household. | WP-13 | #232, #262, #263 | WP-13. |
| voice_enrollment.py | REFACTOR | Consent is a stub that always returns NOT_GIVEN (no consent record exists). | WP-21 (#225): read DL-56 consent from htbw.trust; the readiness gate order is kept. | WP-21 | #225 | WP-21. |
| voice_evidence.py | REFACTOR | Household Voice Identity settings are read from the config entry options. | WP-13: read household settings from htbw.household (placement per WP-13); Contract A client kept. WP-13 IC-2 remediation (Issue #232; Owner accepted at IC-2, DL-202): while the App has not yet applied the storage selection Core mirrored, its storage-unavailable report is synchronization (existing threshold), not a fault; External Storage is set up before the App's first report. WP-13 IC-2 provisioning-path equivalence (Issue #232; Owner accepted at IC-2, DL-202): the App's options are kept holding the selected root, checked against its options and not only the root it reports applying, so a selection changed and changed back within the App's 30-second options window can no longer leave a stale option the App applies later; the mirror writes only when the options differ. WP-13 IC-3 (Issue #262; Owner accepted at IC-3, DL-204; PE-03, DL-203): voice_identity_enabled and configured_retention read the Household Settings from htbw.household. | WP-13 | #232, #262, #263 | WP-13. |
| websocket.py | REFACTOR | Room and Merged Place commands write config subentries. | WP-13: commands commit through htbw.household (one verified write); command names, authorization and minimized results kept so the panel is unchanged. WP-13 part implemented (Issue #232; not accepted): Places writes commit through household.async_commit; not_saved and changed are reported to the panel. | WP-13 | #232, #262, #263 | WP-13. |
| apps/htbw_voice_evidence/htbw_voice_evidence/storage.py | REFACTOR | Stored data carries no explicit format version. | WP-76: add stored-data format versioning and refusal; shared Core/App contract fixtures; data lifecycle documentation. | WP-76 | #252 | WP-76, after WP-22. |

Also RETAIN, re-verified in their work packages: 37 panel and Voice Evidence App modules (code-map.json lists each with its work package).
<!-- /generated:legacy -->

**By capability** (classification from the modules each capability uses):

<!-- generated:capabilities -->
| Capability | Name | Implemented | Owner accepted | Classification | Work packages | Requirements |
|---|---|---|---|---|---|---|
| CAP-001 | Places: native Area discovery and subject page | yes | partial | REFACTOR | WP-15, WP-19 | 9 |
| CAP-002 | Add Place and Create/Update Area through native Area registry | yes | partial | RETAIN | WP-10, WP-15 | 17 |
| CAP-003 | Room Configuration (Physical Place commissioning) | yes | partial | REPLACE | WP-13, WP-15, WP-19 | 105 |
| CAP-004 | Merged Places | yes | partial | REFACTOR | WP-13, WP-15, WP-19 | 21 |
| CAP-005 | Devices & Capabilities commissioning and capability inventory | yes | partial | REFACTOR | WP-15, WP-19 | 42 |
| CAP-006 | Household vocabulary (contextual vocabulary groups) | partial | partial | REFACTOR | WP-15 | 63 |
| CAP-007 | Room Interaction functions and defaults | yes | partial | REPLACE | WP-15, WP-19 | 31 |
| CAP-008 | Room Environment (projection of commissioned environmental sources; environmental authority) | yes | no | RETAIN | WP-12, WP-19 | 38 |
| CAP-009 | Configuration Recovery: Merged Places (P-09) | yes | yes | REFACTOR | WP-13 | 20 |
| CAP-010 | Configuration Recovery: individual Places | yes | partial | NOT YET IMPLEMENTED | WP-13 | 1 |
| CAP-011 | Floors as native targeting scope | partial | no | NOT YET IMPLEMENTED | WP-16 | 12 |
| CAP-012 | Home identity and Home-owned resource associations (Home mailbox and calendar) | yes | yes | NOT YET IMPLEMENTED | WP-26 | 31 |
| CAP-013 | Foundation object model and stable identity | partial | partial | NOT YET IMPLEMENTED | WP-17 | 45 |
| CAP-020 | People: native Person discovery and Add Person (Slice 3) | partial | partial | NOT YET IMPLEMENTED | WP-20 | 21 |
| CAP-021 | Person Setup and consent records (DL-56) | partial | partial | NOT YET IMPLEMENTED | WP-21 | 140 |
| CAP-022 | Person-to-external-resource associations (email, calendar, personal sources, General Questions) | partial | no | NOT YET IMPLEMENTED | WP-25 | 4 |
| CAP-023 | Person interaction preferences (Continuity) | no | no | NOT YET IMPLEMENTED | WP-62 | 58 |
| CAP-024 | Person Environmental Requirements (governed replacement for 'People Health') | no | no | NOT YET IMPLEMENTED | WP-52 | 7 |
| CAP-025 | Delegated Access Grants (proxy) | partial | no | NOT YET IMPLEMENTED | WP-21, WP-24 | 11 |
| CAP-030 | Identity Assertion and fusion (purpose-scoped, four bands, unknown/ambiguous) | no | no | RETAIN | WP-23 | 121 |
| CAP-031 | Voice enrollment | partial | no | REFACTOR | WP-22 | 36 |
| CAP-032 | Voice Evidence App runtime and Core connection | yes | partial | REFACTOR | WP-22, WP-76 | 216 |
| CAP-033 | Runtime voice matching, channel-aware enrollment, multi-speaker evidence | no | no | NOT YET IMPLEMENTED | WP-91 | 17 |
| CAP-040 | Command authorization (authenticated, admin writes, self; proxy fails closed) | yes | no | RETAIN | WP-10 | 1 |
| CAP-041 | Policy, disclosure and autonomy evaluation | partial | partial | NOT YET IMPLEMENTED | WP-24 | 254 |
| CAP-042 | General Reasoning authorization and provider fallback | partial | no | NOT YET IMPLEMENTED | WP-83 | 27 |
| CAP-050 | Truth current-state Facts (including Room Environment Facts) | no | no | NOT YET IMPLEMENTED | WP-40 | 81 |
| CAP-051 | Historical Truth and temporal records | no | no | NOT YET IMPLEMENTED | WP-40 | 78 |
| CAP-052 | Occupancy and presence | no | no | NOT YET IMPLEMENTED | WP-40 | 29 |
| CAP-060 | Asset Records and Asset Device (Model B) | no | no | NOT YET IMPLEMENTED | WP-50 | 81 |
| CAP-061 | Asset environmental risk evaluation (At Risk; governed replacement for 'Asset Health') | no | no | NOT YET IMPLEMENTED | WP-50 | 19 |
| CAP-062 | Asset documents (digital and physical-only) | no | no | NOT YET IMPLEMENTED | WP-50 | 11 |
| CAP-063 | Custody, loans and care evidence | no | no | NOT YET IMPLEMENTED | WP-50 | 9 |
| CAP-064 | Stewardship obligations | no | no | NOT YET IMPLEMENTED | WP-53 | 74 |
| CAP-065 | Asset Intelligence adoption (one-time, authoritative, terminating) | no | no | NOT YET IMPLEMENTED | WP-51 | 12 |
| CAP-070 | Experience restoration and Follow-Me | no | no | NOT YET IMPLEMENTED | WP-62 | 80 |
| CAP-080 | Concierge request routing and command resolution (Room Capability Model) | no | no | NOT YET IMPLEMENTED | WP-60 | 159 |
| CAP-081 | Communication and delivery lifecycle (the directive's 'messaging') | no | no | NOT YET IMPLEMENTED | WP-61 | 85 |
| CAP-082 | Delivery Surface capability declarations (voice assistants, Sonos, kiosks, phones, remotes) | no | no | NOT YET IMPLEMENTED | WP-61 | 10 |
| CAP-090 | Decision Trace capture (write-time assembly, correlation, Room normalization) | no | no | NOT YET IMPLEMENTED | WP-30, WP-31 | 49 |
| CAP-091 | Explainability Record repository (SQLite in the optional Explainability App) | no | no | NOT YET IMPLEMENTED | WP-30, WP-76 | 68 |
| CAP-092 | Explanation presentation through Assist and governed historical retrieval | no | no | NOT YET IMPLEMENTED | WP-32 | 42 |
| CAP-093 | Evidence Packages | no | no | NOT YET IMPLEMENTED | WP-33 | 14 |
| CAP-100 | External Storage foundation (connect once, canonical root, guided authorization) | yes | partial | REFACTOR | WP-70, WP-18 | 18 |
| CAP-110 | Application shell and subject-first navigation (Slice 1) | yes | yes | REFACTOR | WP-11 | 4 |
| CAP-112 | Native Integration configuration consolidation (one household gear; no Room rows) | partial | partial | REFACTOR | WP-13, WP-18 | 60 |
| CAP-113 | Review & Readiness (DL-41 states only) | partial | no | RETAIN | WP-15 | 5 |
| CAP-114 | Assessment-to-Platform: materialized assessment artifact and reassessment cadence | no | no | NOT YET IMPLEMENTED | WP-42 | 17 |
| CAP-115 | Unsaved Changes Protection (Core-wide configuration editing standard) | yes | partial | NOT YET IMPLEMENTED | WP-19A | 9 |
| CAP-120 | Diagnostics with redaction | yes | no | REFACTOR | WP-70 | 1 |
| CAP-121 | Repairs projection | yes | partial | REFACTOR | WP-70 | 8 |
| CAP-122 | Home Assistant automation interfaces (entities, events, actions) | no | no | NOT YET IMPLEMENTED | WP-41 | 32 |
| CAP-125 | Learning evidence eligibility and delegation boundary for external adaptive behaviour | no | no | NOT YET IMPLEMENTED | WP-24 | 26 |
| CAP-130 | Data portability and erasure | no | no | NOT YET IMPLEMENTED | WP-71 | 43 |
| CAP-131 | Integration removal contract | partial | no | REFACTOR | WP-72 | 25 |
| CAP-140 | Gold quality gate evidence (Platinum north star) | partial | no | NOT YET IMPLEMENTED | WP-14, WP-70, WP-03 | 61 |
| CAP-162 | Core-side Extended Intelligence boundary: versioned IF-11 contract, authorization, governed context, correlation, unavailable handling | no | no | NOT YET IMPLEMENTED | WP-80 | 45 |
| CAP-170 | Product iconography: Core square icon and Voice Evidence App icon | yes | yes | NOT YET IMPLEMENTED | WP-73 | 1 |
| CAP-190 | Performance targets and measurement | no | no | NOT YET IMPLEMENTED | WP-02 | 94 |
<!-- /generated:capabilities -->

## 5. Work-package plan

Sequence is derived from dependencies (dependency level, then identifier), never from numbering.
**READY** means every prerequisite is complete and no blocking decision is open; it is not an
authorization. **WAITING**: a prerequisite is incomplete. **BLOCKED**: an open decision blocks the
whole package. **COMPLETE** needs implementation and the required acceptance evidence, never code
alone. Tracks: T1 refactor existing implementations; T2 complete missing Foundation capabilities;
T3 complete remaining Release 1.0 capabilities; G governance, verification and release gates.

<!-- generated:plan -->
| Seq | WP | Title | Track | Capabilities | Issue | Reqs | Prerequisites | Blocking | Status | Gates |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | WP-00 | Owner review of the Master Blueprint | G | — | #226 | 0 | — | DEC-19, DEC-21 | BLOCKED | — |
| 2 | WP-01 | Consolidated release roadmap: Owner approval of the derived mapping (DEC-01) | G | — | #226 | 0 | — | DEC-01 | BLOCKED | — |
| 3 | WP-02 | Performance targets and measurement method | T2 | CAP-190 | #229 | 94 | — | — | READY | G-G |
| 4 | WP-03 | Requirement-level test traceability (BW-REQ references in tests) | T1 | CAP-140 | #230 | 61 | — | — | READY | G-A |
| 5 | WP-10 | Owner runtime procedures: non-admin, accessibility, restart and Area failure (review section 189) | G | CAP-002, CAP-040 | #226 | 18 | — | — | COMPLETE | — |
| 6 | WP-11 | Narrow-screen navigation fix | T1 | CAP-110 | #226 | 4 | — | — | COMPLETE | — |
| 7 | WP-13A (of WP-13) | Store persistence layer (no household-visible change) | T2 | — | #231 | 0 | — | — | COMPLETE (critical chain) | G-F, G-H |
| 8 | WP-30A (of WP-30) | Explainability evaluation and benchmark | T2 | — | #233 | 0 | — | — | READY | G-G |
| 9 | WP-73 | Product icons | T3 | CAP-170 | #227, #228 | 1 | — | — | COMPLETE | — |
| 10 | WP-13 | Room configuration persistence move to integration-owned Store; P-09 adaptation; HA-DEV clean baseline | T1 | CAP-003, CAP-004, CAP-009, CAP-010, CAP-112 | #232, #262, #263 | 207 | WP-13A | — | COMPLETE (critical chain) | G-B, G-F |
| 11 | WP-30B (of WP-30) | Core reconstruction, outbox and capture API | T2 | — | #234 | 0 | WP-30A, WP-13A | — | WAITING | G-H |
| 12 | WP-12 | Environmental authority decisions and implementation | T1 | CAP-008 | #226 | 38 | WP-13 | — | COMPLETE (critical chain) | — |
| 13 | WP-14 | Gold reconfiguration-flow evidence | T1 | CAP-140 | #226 | 61 | WP-13 | — | COMPLETE | G-C |
| 14 | WP-16 | Floors as native targeting scope in Places | T2 | CAP-011 | #241 | 12 | WP-13 | — | COMPLETE | — |
| 15 | WP-17 | Foundation contract conformance: object types, stable identity, relationships | G | CAP-013 | #238 | 45 | WP-13 | — | COMPLETE | G-B |
| 16 | WP-18 | Integration Settings menu and Connected Storage Dependency Lock (DL-211) | T1 | CAP-112, CAP-100 | #264 | 78 | WP-13 | — | COMPLETE | — |
| 17 | WP-19 | Place Overview and Setup, Phase 1 (DL-214, DL-215) | T1 | CAP-001, CAP-003, CAP-004, CAP-005, CAP-007, CAP-008 | #265 | 246 | WP-13 | — | COMPLETE | — |
| 18 | WP-30C (of WP-30) | Optional Explainability App | T2 | — | #235 | 0 | WP-30B | — | WAITING | G-H |
| 19 | WP-31 | Decision Trace capture library and correlation identity | T2 | CAP-090 | #239 | 49 | WP-30B | — | WAITING | — |
| 20 | WP-72 | Complete removal contract | T2 | CAP-131 | #240 | 25 | WP-13, WP-30B | — | WAITING | G-F |
| 21 | WP-15 | Formal Slice 2 review | G | CAP-001, CAP-002, CAP-003, CAP-004, CAP-005, CAP-006, CAP-007, CAP-113 | #226 | 293 | WP-10, WP-11, WP-12, WP-13, WP-14 | — | COMPLETE (critical chain) | — |
| 22 | WP-19A | Core-wide Unsaved Changes Protection: shared mechanism and the existing Places surfaces (DL-223) | T1 | CAP-115 | #226, #266 | 9 | WP-19 | — | COMPLETE | G-L |
| 23 | WP-30D (of WP-30) | Explainability backup consistency, retention and erasure | T2 | — | #236 | 0 | WP-30C | — | WAITING | G-F |
| 24 | WP-20 | People Slice 3: Person discovery and Add Person | T2 | CAP-020 | #226, #267 | 21 | WP-15 | — | COMPLETE (critical chain) | — |
| 25 | WP-26 | Home identity and Home-owned resource associations | T3 | CAP-012 | #242 | 31 | WP-15 | — | COMPLETE | — |
| 26 | WP-30 | Explainability evidence memory: Core reconstruction, outbox and the optional App (evaluation, then build) | T2 | CAP-091, CAP-090 | #237 | 117 | WP-30A, WP-30B, WP-30C, WP-30D | — | WAITING | — |
| 27 | WP-40 | Truth current-state and historical Facts | T3 | CAP-050, CAP-051, CAP-052 | #243 | 188 | WP-15, WP-31 | — | WAITING | G-D |
| 28 | WP-71 | Data portability and erasure | T3 | CAP-130 | #244 | 43 | WP-31, WP-30D | — | WAITING | — |
| 29 | WP-21 | Person Setup and DL-56 consent records | T3 | CAP-021 | #225 | 151 | WP-20 | — | COMPLETE (critical chain) | G-E |
| 30 | WP-41 | Automation interfaces (first governed entities and events) | T3 | CAP-122 | #245 | 32 | WP-40 | — | WAITING | — |
| 31 | WP-42 | Assessment-to-Platform artifact and reassessment (DL-22, DL-105, DL-107) | T3 | CAP-114 | #246 | 17 | WP-40 | — | WAITING | — |
| 32 | WP-50 | Asset absorption in Core (#222 IMPLEMENT NOW list) | T3 | CAP-060, CAP-061, CAP-062, CAP-063 | #222, #220, #221 | 120 | WP-13, WP-31, WP-40 | — | WAITING | — |
| 33 | WP-22 | Voice enrollment (channel-aware) | T3 | CAP-031, CAP-032 | #163 | 252 | WP-21 | — | COMPLETE | — |
| 34 | WP-23 | Identity Assertion and fusion engine | T3 | CAP-030 | #247 | 121 | WP-21 | — | IN PROGRESS (critical chain) | G-D |
| 35 | WP-25 | Person external-resource associations (email, calendar, sources) | T3 | CAP-022 | #248 | 4 | WP-21 | — | COMPLETE | G-E |
| 36 | WP-51 | Asset Intelligence adoption (migration) | T3 | CAP-065 | #222 | 12 | WP-50 | DEC-17 | BLOCKED | G-K |
| 37 | WP-52 | Person Environmental Requirements | T3 | CAP-024 | #249 | 7 | WP-21, WP-40 | DEC-20 | BLOCKED | — |
| 38 | WP-53 | Stewardship obligations | T3 | CAP-064 | #250 | 74 | WP-50 | — | WAITING | G-D |
| 39 | WP-70 | Gold evidence completion and External Storage documentation | G | CAP-100, CAP-120, CAP-121, CAP-140 | #259, #213 | 88 | WP-15, WP-14, WP-41, WP-50, WP-72 | — | WAITING | G-C |
| 40 | WP-24 | Policy and disclosure evaluation; Delegated Access Grants | T3 | CAP-025, CAP-041, CAP-125 | #251 | 291 | WP-23 | — | WAITING (critical chain) | G-D, G-E |
| 41 | WP-76 | Specialized App Standard conformance for Voice Evidence and Explainability (GAP-37) | T1 | CAP-032, CAP-091 | #252 | 284 | WP-22, WP-30C | — | WAITING | — |
| 42 | WP-91 | Runtime voice matching and speaker plurality (DL-144, DL-147) | T3 | CAP-033 | #164, #165, #166, #167 | 17 | WP-22 | — | IN PROGRESS | — |
| 43 | WP-32 | Explanation through Assist and governed retrieval | T3 | CAP-092 | #253 | 42 | WP-31, WP-24 | — | WAITING | — |
| 44 | WP-60 | Concierge command resolution and Room Capability Model | T3 | CAP-080 | #254 | 159 | WP-24, WP-31, WP-40 | — | WAITING | G-D |
| 45 | WP-83 | General Reasoning authorization model (DL-93; OD-100) | T3 | CAP-042 | #261, #223 | 27 | WP-24 | — | WAITING (critical chain) | G-E |
| 46 | WP-33 | Evidence Packages (DL-135) | T3 | CAP-093 | #255 | 14 | WP-32 | — | WAITING | — |
| 47 | WP-61 | Communication and delivery across surfaces | T3 | CAP-081, CAP-082 | #256 | 95 | WP-60 | — | WAITING | — |
| 48 | WP-62 | Continuity: preferences, restoration, Follow-Me | T3 | CAP-023, CAP-070 | #257 | 138 | WP-60 | — | WAITING | G-D |
| 49 | WP-75 | Predecessor retirement criteria | G | — | #258 | 0 | WP-51, WP-60 | DEC-18 | BLOCKED | — |
| 50 | WP-80 | Core-side Extended Intelligence boundary and IF-11 contract acceptance (Release 1.0 deliverable) | T3 | CAP-162 | #260 | 45 | WP-31, WP-23, WP-24, WP-25, WP-83 | — | WAITING (critical chain) | G-I |
<!-- /generated:plan -->

### 5.1 Work-package definitions

Every package also meets the **standard definition of done**: its requirements are implemented to their
contracts; tests name the `BW-REQ` IDs they verify (WP-03) and pass in WSL and CI; Ruff, format and
strict mypy pass; the Native-First assessment is recorded (DL-175); Gold is re-assessed when entities,
devices or actions appear; HA-DEV deployment only through `scripts/deploy-to-ha.ps1`, dry run first;
the Owner's HA-DEV acceptance is recorded where required; this baseline and the registers are updated.
Automated tests are never acceptance.

<!-- generated:wp_detail -->
#### WP-00 — Owner review of the Master Blueprint

- **Objective:** Owner review of the Master Blueprint as the development map (DEC-19) and the governed terms (DEC-21).
- **Deliverables:** Owner statements on DEC-19 and DEC-21
- **Automated tests:** Validator report
- **HA-DEV validation:** None
- **Owner acceptance / definition of done:** Owner decisions recorded in the ledger

#### WP-01 — Consolidated release roadmap: Owner approval of the derived mapping (DEC-01)

- **Objective:** Owner approval of the consolidated release mapping for the items DL-181 leaves open (DEC-01).
- **Deliverables:** Ledger entry; capabilities.json release values
- **Automated tests:** Validator: no UNRESOLVED release for approved scope
- **HA-DEV validation:** None
- **Owner acceptance / definition of done:** DEC-01 recorded; no UNRESOLVED release in approved scope

#### WP-02 — Performance targets and measurement method

- **Objective:** Measurement method and harness for the performance contract, then Owner-set targets (DEC-02 is this package's output, measured first).
- **Deliverables:** Measurement procedure and harness, HA-DEV measurement record, Owner targets recorded (DEC-02)
- **Automated tests:** Measurement procedure
- **HA-DEV validation:** Measurements on HA-DEV with the Owner
- **Owner acceptance / definition of done:** Targets recorded by the Owner; CAP-190 requirements verifiable

#### WP-03 — Requirement-level test traceability (BW-REQ references in tests)

- **Objective:** Make existing and new tests name the BW-REQ IDs they verify (docstring), so coverage is requirement-level.
- **Deliverables:** Docstring references in existing tests, test-requirement-map.json reduced to exceptions
- **Automated tests:** blueprint.py requirements reports each annotated case at requirement level
- **HA-DEV validation:** None (no runtime change)
- **Owner acceptance / definition of done:** Requirement-level coverage report reviewed by the Owner

#### WP-10 — Owner runtime procedures: non-admin, accessibility, restart and Area failure (review section 189)

- **Objective:** Owner runtime procedures for the current Slice 2 implementation (review section 189).
- **Deliverables:** Recorded Owner results
- **Automated tests:** Review section 189 checklists
- **HA-DEV validation:** Owner-run checks on HA-DEV
- **Owner acceptance / definition of done:** Results recorded; they do not by themselves complete any requirement after WP-13 changes persistence

#### WP-11 — Narrow-screen navigation fix

- **Objective:** Fix the narrow-screen navigation defect (bounded).
- **Deliverables:** Frontend fix (htbw-panel.js header CSS), CSS-contract node tests, Rendered inspection record, Requirement through a dated ui-patterns.md note
- **Automated tests:** CSS-contract node tests (tests/frontend/narrow-navigation.test.mjs); rendered inspection at 320, 360, 600, 900 and 1024 px, light and dark, narrow true and false
- **HA-DEV validation:** Owner retest at phone, tablet and desktop widths, light and dark, sidebar open and closed, pointer and keyboard
- **Owner acceptance / definition of done:** Owner confirms on HA-DEV

#### WP-13A — Store persistence layer (no household-visible change)

- **Objective:** Store persistence layer with no household-visible change: StoreSet (htbw.household, htbw.trust, the recovery Store), initialization markers, C1 to C10, verified writes with a generation counter, pending_operations, reconciliation skeleton, diagnostics with redaction.
- **Deliverables:** StoreSet and runtime data, Load classification C1 to C9 with Repairs, Verified write and read-back (C9), Reconciliation skeleton (CR-7), Store diagnostics with redaction
- **Automated tests:** See deliverables
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only: Places and P-09 behave as before (no-change check)
- **Owner acceptance / definition of done:** WSL tests for C1 to C10 and CR-1 to CR-9 pass; Owner no-change check recorded

#### WP-30A — Explainability evaluation and benchmark

- **Objective:** Explainability evaluation and benchmark: HA-DEV event rate, workloads W-1 to W-4, PT-1 to PT-11, HI-1, HI-2 on a SQLite prototype outside Home Assistant, outbox power-loss test, and App backup lifecycle verification on HA-DEV with the Owner.
- **Deliverables:** Measurement record, B-or-C confirmation, Backup mechanism choice
- **Automated tests:** See deliverables
- **HA-DEV validation:** App backup lifecycle verification on HA-DEV with the Owner (synthetic data); no Production, no HA-DEV reset
- **Owner acceptance / definition of done:** Owner sets thresholds and the outbox bound from the measurements

#### WP-73 — Product icons

- **Objective:** Product icons (#227, #228).
- **Deliverables:** Artwork in the canon
- **Automated tests:** Visual canon tests
- **HA-DEV validation:** Owner approval of artwork
- **Owner acceptance / definition of done:** Owner approval

#### WP-13 — Room configuration persistence move to integration-owned Store; P-09 adaptation; HA-DEV clean baseline

- **Objective:** Move Places, Merged Places, vocabulary, Room Interaction and household settings from config subentries and options into htbw.household; adapt P-09 recovery triggers; retire the subentry carrier after runtime acceptance; HA-DEV clean baseline under its own authorization.
- **Deliverables:** htbw.household records and commit path for every commissioning operation, Recovery trigger adaptation (member-Area deletion, Store loss) and Places recovery, Subentry flows and #201 migration retired after acceptance, Re-verification of every existing acceptance (Slice 1, Places, Merge/Unmerge, re-merge, P-09)
- **Automated tests:** Review section 181 acceptance tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; recommission HA-DEV on the new model (reset needs its own authorization, DL-197); X-1 adapted recovery trigger
- **Owner acceptance / definition of done:** Owner runtime acceptance of the adapted trigger (X-1) and of the unchanged Places behaviour

#### WP-30B — Core reconstruction, outbox and capture API

- **Objective:** Core reconstruction (Mode A), durable outbox, capture API and the minimum durable evidence (ME-1 to ME-10, GAP-38).
- **Deliverables:** Capture API, Outbox, Reconstruction with provenance labels
- **Automated tests:** See deliverables
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner asks "why" in Mode A and gets a labelled answer

#### WP-12 — Environmental authority decisions and implementation

- **Objective:** Environmental authority behaviour per DEC-13, on the htbw.household model.
- **Deliverables:** environment.py Primary Authority record, projection and sole-candidate rule, htbw/places/environment/update websocket command (administrator), Setup selector and Overview presentation, Room configuration contract amendment and requirements, Backend and frontend tests
- **Automated tests:** tests/components/htbw/test_environment_authority.py and the test_room_environment.py extension; tests/frontend environment tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner runtime acceptance

#### WP-14 — Gold reconfiguration-flow evidence

- **Objective:** Gold reconfiguration-flow evidence for the new configuration model.
- **Deliverables:** home-assistant-quality.md reconfiguration-flow row EXEMPT with reason, foundation-architecture.md NF-5 Quality Scale line and row; foundation-decision-package.md line L, Exemption guard test
- **Automated tests:** test_config_flow.py exemption guard (no reconfigure step; entry data holds only discovery connection data) and the cited existing config flow tests
- **HA-DEV validation:** None: governance only, no runtime change (the Owner may confirm the entry menu shows no Reconfigure)
- **Owner acceptance / definition of done:** Quality assessment row updated

#### WP-16 — Floors as native targeting scope in Places

- **Objective:** Floors as native targeting scope in Places: Home Assistant owns Floors; Places reads them live, groups by them, assigns an Area's Floor natively and keeps merges on one Floor (DL-125, DL-162, DL-221).
- **Deliverables:** Requirement-by-requirement reconciliation (DL-221), Focused Floor tests where coverage was missing, Owner observation in the consolidated MA-1 session
- **Automated tests:** Places tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner runtime acceptance

#### WP-17 — Foundation contract conformance: object types, stable identity, relationships

- **Objective:** Verify the Foundation contract requirements (CAP-013) against the refactored implementation.
- **Deliverables:** Tests citing the CAP-013 requirements, Conformance evidence
- **Automated tests:** Automated tests citing the CAP-013 requirements
- **HA-DEV validation:** None beyond WP-13
- **Owner acceptance / definition of done:** Owner accepts the conformance evidence

#### WP-18 — Integration Settings menu and Connected Storage Dependency Lock (DL-211)

- **Objective:** Reorganize Integration Settings into foundational dependencies and platform extensions, and lock Connected Storage while a governed extension depends on it (DL-211).
- **Deliverables:** Native Integration Settings menu, Connected Storage section and Dependency Lock, Voice Evidence section, Extension lifecycle checklist, Core 0.4.0 deployed to HA-DEV, Core 0.4.1 remediation (DL-212) deployed to HA-DEV
- **Automated tests:** tests/components/htbw/test_connected_storage_lock.py (directive tests A to P) and the adapted options-flow regression tests
- **HA-DEV validation:** Owner retest of the menu, the locked presentation, Voice Identity disablement through its section, storage change after it and persistence; after DL-212, the read-only storage presentation in Voice Evidence and storage-first enablement (Core 0.4.1)
- **Owner acceptance / definition of done:** Owner runtime acceptance on HA-DEV

#### WP-19 — Place Overview and Setup, Phase 1 (DL-214, DL-215)

- **Objective:** Apply the Owner-approved Overview/Setup experience (DL-214) to Places and Merged Places, without changing Foundation configuration, identity, Merge/Unmerge, recovery, storage or authorization (DL-215).
- **Deliverables:** Overview and Setup tabs, Overview default; /foundation links open Setup, Room Status, Room Interaction, Room Environment and Vocabulary summaries, Activity & Evidence column (empty state), Responsive two-column layout by panel width, Concierge helper inventory (docs/reference-home/production-behavior-preservation/concierge-helper-inventory.md), Core 0.5.0 deployed to HA-DEV
- **Automated tests:** tests/frontend/place-overview.test.mjs and the Overview/Setup tests in room-setup-panel.test.mjs (directive tests A to I, K to P, R); the adapted navigation, views and places tests; the full official HA pytest suite unchanged (N, P, Q)
- **HA-DEV validation:** Owner retest of directive section 18 items 1 to 13 on HA-DEV (item 7 cannot be exercised until a Room event source exists)
- **Owner acceptance / definition of done:** Owner runtime acceptance on HA-DEV

#### WP-30C — Optional Explainability App

- **Objective:** Optional Explainability App htbw_explainability: repository, ingestion, retrieval, retention enforcement, availability states.
- **Deliverables:** App package, Availability states
- **Automated tests:** See deliverables
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance in Mode B

#### WP-31 — Decision Trace capture library and correlation identity

- **Objective:** Decision Trace capture library and DL-104 correlation identity on the WP-30B capture API.
- **Deliverables:** Capture library used by every later package
- **Automated tests:** Trace completeness tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner explanation review

#### WP-72 — Complete removal contract

- **Objective:** Complete removal contract RM-1 to RM-9 (DEC-04).
- **Deliverables:** async_remove_entry for every Store, Prepare-to-remove summary
- **Automated tests:** Removal tests per artifact
- **HA-DEV validation:** Owner removal run on HA-DEV
- **Owner acceptance / definition of done:** Owner removal run accepted

#### WP-15 — Formal Slice 2 review

- **Objective:** Formal Slice 2 review on the refactored implementation (matrix A to M); DEC-06 decided in the review.
- **Deliverables:** Review record
- **Automated tests:** All gates
- **HA-DEV validation:** Owner runs the Slice 2 matrix on HA-DEV
- **Owner acceptance / definition of done:** Owner Slice 2 acceptance

#### WP-19A — Core-wide Unsaved Changes Protection: shared mechanism and the existing Places surfaces (DL-223)

- **Objective:** Make every existing explicit-save configuration surface of BehavesWell Core meet the Owner-approved Unsaved Changes Protection standard (DL-223) through one shared mechanism, including the Merged Place Rename dirty-state correction found in MA-1 (DL-222).
- **Deliverables:** Native-First assessment (DL-175) of navigation interception from a custom panel, citing Home Assistant's frontend pattern; a deviation record and a stop if no supported interface exists, Shared unsaved-changes mechanism and the three-action Unsaved changes dialog, The existing Places surfaces moved onto it (surface inventory in ui-patterns.md), Merged Place Rename dirty state (DL-223 clause 7), Node tests for criteria A to F; a Core build deployed to HA-DEV through scripts/deploy-to-ha.ps1 (dry run first)
- **Automated tests:** Node tests in tests/frontend (CI) for criteria A to F; the full official HA pytest suite unchanged
- **HA-DEV validation:** Owner observation on HA-DEV, synthetic data only, together with the remaining MA-1 items
- **Owner acceptance / definition of done:** Owner runtime acceptance on HA-DEV against criteria A to F

#### WP-30D — Explainability backup consistency, retention and erasure

- **Objective:** Backup consistency, restore validation, retention and erasure for the App.
- **Deliverables:** Restore drill, Erasure
- **Automated tests:** See deliverables
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; restore drill
- **Owner acceptance / definition of done:** Owner acceptance of the restore drill

#### WP-20 — People Slice 3: Person discovery and Add Person

- **Objective:** People Slice 3: native Person discovery as Places-style cards, the household Guest card, Person Overview and Setup tabs, and native Person creation and editing through Home Assistant's own commands (DL-227); Home Assistant keeps native Person deletion (DL-228).
- **Deliverables:** People subject pages, Person partition records
- **Automated tests:** People, Person dialog and People panel tests; no person/delete from Core; non-admin refusal of native writes
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; non-admin checks
- **Owner acceptance / definition of done:** Owner runtime acceptance

#### WP-26 — Home identity and Home-owned resource associations

- **Objective:** Home identity and Home-owned resource associations.
- **Deliverables:** Home object; association ownership
- **Automated tests:** Home identity tests: the Home is an Identity Subject, never an Identity Participant; Home-owned association ownership, lifecycle and removal (DL-84)
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Contract tests and Owner acceptance

#### WP-30 — Explainability evidence memory: Core reconstruction, outbox and the optional App (evaluation, then build)

- **Objective:** Explainability evidence memory (parent of WP-30A to WP-30D).
- **Deliverables:** See WP-30A to WP-30D
- **Automated tests:** PT-1 to PT-11 against Owner-set thresholds; HI-1 and HI-2; availability-state transitions; outbox power-loss, duplicate and out-of-order delivery; failure policy per action class in both modes; native backup and restore drill (GAP-18)
- **HA-DEV validation:** See sub-packages
- **Owner acceptance / definition of done:** All four sub-packages complete

#### WP-40 — Truth current-state and historical Facts

- **Objective:** Truth current-state and historical Facts; occupancy and presence.
- **Deliverables:** htbw.truth records
- **Automated tests:** Fact tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-71 — Data portability and erasure

- **Objective:** Data portability and erasure (DL-136).
- **Deliverables:** Export and erasure
- **Automated tests:** Export/erasure tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-21 — Person Setup and DL-56 consent records

- **Objective:** Person Setup and DL-56 consent records in htbw.trust; replaces the consent stub in voice_enrollment.py.
- **Deliverables:** Person Setup, Consent records with history (never recovered)
- **Automated tests:** Consent lifecycle tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner runtime acceptance

#### WP-41 — Automation interfaces (first governed entities and events)

- **Objective:** Automation interfaces AC-01 to AC-10 (DEC-12), withholding AC-03 (DEC-20), AC-04 meaning (OD-98) and AC-05.
- **Deliverables:** Entities, events and device anchoring
- **Automated tests:** Entity lifecycle, availability, removal tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; Owner builds an automation
- **Owner acceptance / definition of done:** Owner acceptance; Gold re-assessed for new entities

#### WP-42 — Assessment-to-Platform artifact and reassessment (DL-22, DL-105, DL-107)

- **Objective:** Assessment-to-Platform artifact and reassessment.
- **Deliverables:** Assessment artifact
- **Automated tests:** Assessment tests: findings are projections over governed facts, never a separate store; materialization only on explicit request; a new Assessment never deletes or supersedes a materialized artifact (DL-22, DL-105, DL-107)
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-50 — Asset absorption in Core (#222 IMPLEMENT NOW list)

- **Objective:** Asset absorption in Core (#222 IMPLEMENT NOW list); OD-98 and OD-99 items stay blocked.
- **Deliverables:** Asset Records and Asset Device
- **Automated tests:** #222 acceptance criteria
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; parity review
- **Owner acceptance / definition of done:** Owner parity review

#### WP-22 — Voice enrollment (channel-aware)

- **Objective:** Channel-aware voice enrollment (#163).
- **Deliverables:** Enrollment flow, App and Core tests
- **Automated tests:** App and Core tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; Owner enrollment
- **Owner acceptance / definition of done:** Owner enrollment acceptance

#### WP-23 — Identity Assertion and fusion engine

- **Objective:** Identity Assertion and fusion engine (DL-38; four bands, unknown and ambiguous).
- **Deliverables:** Fusion engine, htbw.identity records
- **Automated tests:** Fusion table tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; scenario run
- **Owner acceptance / definition of done:** Owner scenario acceptance

#### WP-25 — Person external-resource associations (email, calendar, sources)

- **Objective:** Person external-resource associations (DL-139), held in htbw.trust.
- **Deliverables:** Association records and revocation
- **Automated tests:** Association tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-51 — Asset Intelligence adoption (migration)

- **Objective:** Asset Intelligence adoption: governed Production migration under #222 (separately authorized).
- **Deliverables:** Adoption per asset-intelligence-migration.md
- **Automated tests:** Per-Asset verification
- **HA-DEV validation:** HA-DEV rehearsal with synthetic data; Production only under its own authorization
- **Owner acceptance / definition of done:** Owner per-household adoption

#### WP-52 — Person Environmental Requirements

- **Objective:** Person Environmental Requirements (DL-61).
- **Deliverables:** Evaluation; privacy tests
- **Automated tests:** Evaluation tests; privacy tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-53 — Stewardship obligations

- **Objective:** Stewardship obligations (DL-116, DL-117).
- **Deliverables:** Obligations
- **Automated tests:** Obligation tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-70 — Gold evidence completion and External Storage documentation

- **Objective:** Gold evidence completion (all rules, including those that lose their exemption when entities and devices appear) and External Storage documentation (#213).
- **Deliverables:** Quality checklist evidence, More than 95 % test coverage of every module, enforced by scripts/check_coverage.py (test-coverage, Silver; DL-253), Panel text through a translation mechanism, and right-to-left layout, in MS-6 (DL-253), Optional: App AppArmor profile, App icon and logo, manifest connectivity
- **Automated tests:** Quality checklist
- **HA-DEV validation:** Owner Gold review
- **Owner acceptance / definition of done:** Owner Gold review; Platinum gaps recorded

#### WP-24 — Policy and disclosure evaluation; Delegated Access Grants

- **Objective:** Policy, disclosure and autonomy evaluation; Delegated Access Grants; learning-evidence boundary; the RM-9 revocation reference and restore reconciliation gate (DL-190).
- **Deliverables:** Policy engine over htbw.trust, Grants, Revocation reference and reconciliation gate
- **Automated tests:** Policy precedence tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-76 — Specialized App Standard conformance for Voice Evidence and Explainability (GAP-37)

- **Objective:** Specialized App Standard conformance for Voice Evidence and Explainability (GAP-37).
- **Deliverables:** Stored-data format versioning, Shared contract fixtures, App data lifecycle documentation
- **Automated tests:** Contract fixtures pass on both sides; format-version refusal test; DOCS review; App update and uninstall behaviour verified on HA-DEV by the Owner
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance; no change to accepted Voice Evidence behaviour

#### WP-91 — Runtime voice matching and speaker plurality (DL-144, DL-147)

- **Objective:** Runtime voice matching and speaker plurality (DL-144, DL-147).
- **Deliverables:** Matching
- **Automated tests:** Validation required (#166)
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-32 — Explanation through Assist and governed retrieval

- **Objective:** Explanation through Assist and governed retrieval.
- **Deliverables:** Assist explanation
- **Automated tests:** Assist conversation tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner asks "why" through Assist

#### WP-60 — Concierge command resolution and Room Capability Model

- **Objective:** Concierge command resolution and Room Capability Model.
- **Deliverables:** Resolution
- **Automated tests:** Resolution tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; voice runs
- **Owner acceptance / definition of done:** Owner voice runs

#### WP-83 — General Reasoning authorization model (DL-93; OD-100)

- **Objective:** General Reasoning authorization model (DL-93), Person-scoped under DL-240 (OD-100 and GAP-55 resolved): Role/Function permission, the Person's Knowledge Concierge and the Guest fallback.
- **Deliverables:** Authorization model
- **Automated tests:** Authorization tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-33 — Evidence Packages (DL-135)

- **Objective:** Evidence Packages (DL-135).
- **Deliverables:** Evidence Package projection
- **Automated tests:** Evidence Package tests: on-demand audience-governed projection; explicit household-requested materialization only; boundary dimensions; consent and erasure (DL-56, DL-105, DL-135)
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-61 — Communication and delivery across surfaces

- **Objective:** Communication and delivery across surfaces.
- **Deliverables:** Delivery lifecycle
- **Automated tests:** Delivery tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only; multi-surface run
- **Owner acceptance / definition of done:** Owner multi-surface run

#### WP-62 — Continuity: preferences, restoration, Follow-Me

- **Objective:** Continuity: preferences, restoration, Follow-Me (music evidence per DL-183).
- **Deliverables:** Restoration
- **Automated tests:** Restoration tests
- **HA-DEV validation:** Owner eyes-and-ears check on HA-DEV after deployment through scripts/deploy-to-ha.ps1 (dry run first), synthetic data only
- **Owner acceptance / definition of done:** Owner acceptance

#### WP-75 — Predecessor retirement criteria

- **Objective:** Predecessor retirement criteria (DL-51).
- **Deliverables:** Criteria
- **Automated tests:** Parity evidence
- **HA-DEV validation:** None
- **Owner acceptance / definition of done:** Owner decision DEC-18 applied

#### WP-80 — Core-side Extended Intelligence boundary and IF-11 contract acceptance (Release 1.0 deliverable)

- **Objective:** Core-side IF-11 boundary and stub-appliance contract tests (DL-195); dormant unless configured and authorized.
- **Deliverables:** IF-11 schema v1, pairing config flow, authorization reference, source-scope records, Explainability fields, Stub appliance and contract tests
- **Automated tests:** Contract tests (stubbed appliance)
- **HA-DEV validation:** None required beyond confirming Core runs with no appliance (dormant)
- **Owner acceptance / definition of done:** Stub contract tests pass; Owner acceptance; no appliance claim
<!-- /generated:wp_detail -->

## 6. Dependencies and execution order

<!-- generated:graph -->
```mermaid
flowchart LR
    WP00["WP-00 BLOCKED"]:::blocked
    WP01["WP-01 BLOCKED"]:::blocked
    WP02["WP-02 READY"]:::ready
    WP03["WP-03 READY"]:::ready
    WP10["WP-10 COMPLETE"]:::complete
    WP11["WP-11 COMPLETE"]:::complete
    WP13A["WP-13A COMPLETE"]:::complete
    WP30A["WP-30A READY"]:::ready
    WP73["WP-73 COMPLETE"]:::complete
    WP13["WP-13 COMPLETE"]:::complete
    WP30B["WP-30B WAITING"]:::waiting
    WP12["WP-12 COMPLETE"]:::complete
    WP14["WP-14 COMPLETE"]:::complete
    WP16["WP-16 COMPLETE"]:::complete
    WP17["WP-17 COMPLETE"]:::complete
    WP18["WP-18 COMPLETE"]:::complete
    WP19["WP-19 COMPLETE"]:::complete
    WP30C["WP-30C WAITING"]:::waiting
    WP31["WP-31 WAITING"]:::waiting
    WP72["WP-72 WAITING"]:::waiting
    WP15["WP-15 COMPLETE"]:::complete
    WP19A["WP-19A COMPLETE"]:::complete
    WP30D["WP-30D WAITING"]:::waiting
    WP20["WP-20 COMPLETE"]:::complete
    WP26["WP-26 COMPLETE"]:::complete
    WP30["WP-30 WAITING"]:::waiting
    WP40["WP-40 WAITING"]:::waiting
    WP71["WP-71 WAITING"]:::waiting
    WP21["WP-21 COMPLETE"]:::complete
    WP41["WP-41 WAITING"]:::waiting
    WP42["WP-42 WAITING"]:::waiting
    WP50["WP-50 WAITING"]:::waiting
    WP22["WP-22 COMPLETE"]:::complete
    WP23["WP-23 IN PROGRESS"]:::in_progress
    WP25["WP-25 COMPLETE"]:::complete
    WP51["WP-51 BLOCKED"]:::blocked
    WP52["WP-52 BLOCKED"]:::blocked
    WP53["WP-53 WAITING"]:::waiting
    WP70["WP-70 WAITING"]:::waiting
    WP24["WP-24 WAITING"]:::waiting
    WP76["WP-76 WAITING"]:::waiting
    WP91["WP-91 IN PROGRESS"]:::in_progress
    WP32["WP-32 WAITING"]:::waiting
    WP60["WP-60 WAITING"]:::waiting
    WP83["WP-83 WAITING"]:::waiting
    WP33["WP-33 WAITING"]:::waiting
    WP61["WP-61 WAITING"]:::waiting
    WP62["WP-62 WAITING"]:::waiting
    WP75["WP-75 BLOCKED"]:::blocked
    WP80["WP-80 WAITING"]:::waiting
    WP13A --> WP13
    WP30A --> WP30B
    WP13A --> WP30B
    WP13 --> WP12
    WP13 --> WP14
    WP13 --> WP16
    WP13 --> WP17
    WP13 --> WP18
    WP13 --> WP19
    WP30B --> WP30C
    WP30B --> WP31
    WP13 --> WP72
    WP30B --> WP72
    WP10 --> WP15
    WP11 --> WP15
    WP12 --> WP15
    WP13 --> WP15
    WP14 --> WP15
    WP19 --> WP19A
    WP30C --> WP30D
    WP15 --> WP20
    WP15 --> WP26
    WP30A --> WP30
    WP30B --> WP30
    WP30C --> WP30
    WP30D --> WP30
    WP15 --> WP40
    WP31 --> WP40
    WP31 --> WP71
    WP30D --> WP71
    WP20 --> WP21
    WP40 --> WP41
    WP40 --> WP42
    WP13 --> WP50
    WP31 --> WP50
    WP40 --> WP50
    WP21 --> WP22
    WP21 --> WP23
    WP21 --> WP25
    WP50 --> WP51
    WP21 --> WP52
    WP40 --> WP52
    WP50 --> WP53
    WP15 --> WP70
    WP14 --> WP70
    WP41 --> WP70
    WP50 --> WP70
    WP72 --> WP70
    WP23 --> WP24
    WP22 --> WP76
    WP30C --> WP76
    WP22 --> WP91
    WP31 --> WP32
    WP24 --> WP32
    WP24 --> WP60
    WP31 --> WP60
    WP40 --> WP60
    WP24 --> WP83
    WP32 --> WP33
    WP60 --> WP61
    WP60 --> WP62
    WP51 --> WP75
    WP60 --> WP75
    WP31 --> WP80
    WP23 --> WP80
    WP24 --> WP80
    WP25 --> WP80
    WP83 --> WP80
    classDef ready fill:#d8f0d8,stroke:#2e7d32
    classDef in_progress fill:#fff3cd,stroke:#b26a00
    classDef waiting fill:#eeeeee,stroke:#757575
    classDef blocked fill:#fde0dc,stroke:#c62828
    classDef complete fill:#d0e4f7,stroke:#1565c0
```
<!-- /generated:graph -->

**Longest dependency chain:**

<!-- generated:critical -->
WP-13A → WP-13 → WP-12 → WP-15 → WP-20 → WP-21 → WP-23 → WP-24 → WP-83 → WP-80

10 work packages, counted by dependency, not by time (no durations are recorded).
<!-- /generated:critical -->

<!-- generated:parallel -->
| Dependency level | Work packages that may run in parallel once their prerequisites are complete |
|---|---|
| 1 | WP-00 (BLOCKED), WP-01 (BLOCKED), WP-02 (READY), WP-03 (READY), WP-10 (COMPLETE), WP-11 (COMPLETE), WP-13A (COMPLETE), WP-30A (READY), WP-73 (COMPLETE) |
| 2 | WP-13 (COMPLETE), WP-30B (WAITING) |
| 3 | WP-12 (COMPLETE), WP-14 (COMPLETE), WP-16 (COMPLETE), WP-17 (COMPLETE), WP-18 (COMPLETE), WP-19 (COMPLETE), WP-30C (WAITING), WP-31 (WAITING), WP-72 (WAITING) |
| 4 | WP-15 (COMPLETE), WP-19A (COMPLETE), WP-30D (WAITING) |
| 5 | WP-20 (COMPLETE), WP-26 (COMPLETE), WP-30 (WAITING), WP-40 (WAITING), WP-71 (WAITING) |
| 6 | WP-21 (COMPLETE), WP-41 (WAITING), WP-42 (WAITING), WP-50 (WAITING) |
| 7 | WP-22 (COMPLETE), WP-23 (IN PROGRESS), WP-25 (COMPLETE), WP-51 (BLOCKED), WP-52 (BLOCKED), WP-53 (WAITING), WP-70 (WAITING) |
| 8 | WP-24 (WAITING), WP-76 (WAITING), WP-91 (IN PROGRESS) |
| 9 | WP-32 (WAITING), WP-60 (WAITING), WP-83 (WAITING) |
| 10 | WP-33 (WAITING), WP-61 (WAITING), WP-62 (WAITING), WP-75 (BLOCKED), WP-80 (WAITING) |
<!-- /generated:parallel -->

**Execution order in plain terms.** Track 1 and Track 2 start together at the Foundation: WP-13A (the
Store layer), WP-30A (Explainability measurement, outside Home Assistant), WP-03 (test traceability)
and WP-02 (performance measurement) have no unfinished prerequisite. WP-13 refactors every
configuration module on top of WP-13A (DEC-16 decided, DL-201), and the Slice 2 review (WP-15) then
re-verifies the refactored Places before People (WP-20) build on the same Stores. Explainability runs in
parallel (WP-30B, WP-31) and joins Truth (WP-40) and Concierge (WP-60). Identity and Operational Trust
(WP-21 to WP-25, WP-83) precede the IF-11 boundary (WP-80). Gold (WP-70) and removal (WP-72) close the
release.

**Integration checkpoints** (each an Owner HA-DEV run, recorded on the package's issue):

| Checkpoint | After | Evidence |
|---|---|---|
| IC-1 | WP-13A | Places and P-09 behave as before (no-change check) |
| IC-2 | WP-13 | Every existing acceptance re-confirmed on the Store model; adapted recovery trigger accepted (X-1) |
| IC-3 | WP-15 | Owner Slice 2 acceptance on the refactored implementation |
| IC-4 | WP-30B, WP-31 | "Why" answered in Mode A with provenance labels |
| IC-5 | WP-21 to WP-24 | Consent, identity and policy decisions end to end, failing closed |
| IC-6 | WP-80 | Core runs with no appliance; stub contract tests pass; no appliance claim |
| IC-7 | WP-60 to WP-62 | Multi-surface Concierge, Communication and Continuity runs |
| IC-8 | WP-70, WP-72 | Gold review and removal run; then the release gates in section 10 |

## 7. Requirements by work package

A requirement appears under every package that delivers part of it (cross-cutting); counts in section 3
are not double-counted. Contracts are those of the requirements mapped to the package.

<!-- generated:wp_requirements -->
| WP | Contracts | Requirements (permanent IDs) | Existing code | Legacy changes |
|---|---|---|---|---|
| WP-00 | — | none mapped (governance) | 0 | — |
| WP-01 | — | none mapped (governance) | 0 | — |
| WP-02 | performance-contract.md | BW-REQ-1036 to BW-REQ-1129 | 0 | — |
| WP-03 | — | BW-REQ-1807 to BW-REQ-1809, BW-REQ-1896, BW-REQ-1898 to BW-REQ-1900, BW-REQ-1922 to BW-REQ-1975 | 0 | — |
| WP-10 | — | BW-REQ-1774 to BW-REQ-1775, BW-REQ-1902 to BW-REQ-1916, BW-REQ-1977 | 4 | — |
| WP-11 | — | BW-REQ-1895, BW-REQ-1897, BW-REQ-1901, BW-REQ-2273 | 13 | — |
| WP-13A | — | see WP-13 | 6 | __init__.py, diagnostics.py, models.py, recovery.py, repairs.py |
| WP-30A | — | see WP-30 | 0 | — |
| WP-73 | — | BW-REQ-1982 | 0 | — |
| WP-13 | foundation-contract.md, room-configuration-contract.md | BW-REQ-0049 to BW-REQ-0075, BW-REQ-0091 to BW-REQ-0123, BW-REQ-0128 to BW-REQ-0144, BW-REQ-0146 to BW-REQ-0151, BW-REQ-1254 to BW-REQ-1263, BW-REQ-1821 to BW-REQ-1824, BW-REQ-1828, BW-REQ-1830 to BW-REQ-1833, BW-REQ-1835 to BW-REQ-1836, BW-REQ-1917 to BW-REQ-1921, BW-REQ-1976, BW-REQ-2044 to BW-REQ-2090, BW-REQ-2242 to BW-REQ-2263, BW-REQ-2323 to BW-REQ-2328, BW-REQ-2336 to BW-REQ-2338, BW-REQ-2614 to BW-REQ-2615, BW-REQ-2617 to BW-REQ-2624, BW-REQ-2654 to BW-REQ-2657, BW-REQ-2660, BW-REQ-2667 to BW-REQ-2670 | 21 | __init__.py, commissioning.py, config_flow.py, diagnostics.py, foundation.py, models.py, recovery.py, repairs.py, room_config.py, storage.py, subjects.py, vocabulary.py, voice_evidence.py, websocket.py |
| WP-30B | — | see WP-30 | 0 | — |
| WP-12 | room-configuration-contract.md | BW-REQ-0124 to BW-REQ-0127, BW-REQ-1228 to BW-REQ-1234, BW-REQ-1243 to BW-REQ-1245, BW-REQ-1812 to BW-REQ-1814, BW-REQ-1865 to BW-REQ-1874, BW-REQ-1893 to BW-REQ-1894, BW-REQ-2264 to BW-REQ-2272 | 1 | — |
| WP-14 | — | BW-REQ-1807 to BW-REQ-1809, BW-REQ-1896, BW-REQ-1898 to BW-REQ-1900, BW-REQ-1922 to BW-REQ-1975 | 1 | config_flow.py |
| WP-16 | — | BW-REQ-1574 to BW-REQ-1585 | 0 | — |
| WP-17 | foundation-contract.md | BW-REQ-0001 to BW-REQ-0044, BW-REQ-2043 | 0 | — |
| WP-18 | foundation-contract.md | BW-REQ-1147 to BW-REQ-1155, BW-REQ-1158, BW-REQ-1161, BW-REQ-1164 to BW-REQ-1165, BW-REQ-1789 to BW-REQ-1790, BW-REQ-1794 to BW-REQ-1795, BW-REQ-1797, BW-REQ-1917 to BW-REQ-1921, BW-REQ-2044 to BW-REQ-2076, BW-REQ-2242 to BW-REQ-2263 | 6 | config_flow.py |
| WP-19 | room-configuration-contract.md | BW-REQ-0049 to BW-REQ-0137, BW-REQ-0144, BW-REQ-0146 to BW-REQ-0151, BW-REQ-1136 to BW-REQ-1137, BW-REQ-1228 to BW-REQ-1234, BW-REQ-1243 to BW-REQ-1245, BW-REQ-1254 to BW-REQ-1263, BW-REQ-1338 to BW-REQ-1344, BW-REQ-1348 to BW-REQ-1354, BW-REQ-1777 to BW-REQ-1778, BW-REQ-1812 to BW-REQ-1814, BW-REQ-1821 to BW-REQ-1856, BW-REQ-1859 to BW-REQ-1894, BW-REQ-2264 to BW-REQ-2272, BW-REQ-2323 to BW-REQ-2328, BW-REQ-2336 to BW-REQ-2338, BW-REQ-2614 to BW-REQ-2615, BW-REQ-2617 to BW-REQ-2624, BW-REQ-2654 to BW-REQ-2657, BW-REQ-2660, BW-REQ-2667 to BW-REQ-2670 | 19 | — |
| WP-30C | — | see WP-30 | 0 | — |
| WP-31 | concierge-contract.md, continuity-contract.md, foundation-contract.md, identity-contract.md, operational-trust-contract.md, room-configuration-contract.md, stewardship-contract.md, truth-contract.md | BW-REQ-0045 to BW-REQ-0048, BW-REQ-0145, BW-REQ-0320, BW-REQ-0395, BW-REQ-0478, BW-REQ-0612, BW-REQ-0921, BW-REQ-1034 to BW-REQ-1035, BW-REQ-1403, BW-REQ-1406 to BW-REQ-1409, BW-REQ-1412, BW-REQ-1587, BW-REQ-1589 to BW-REQ-1595, BW-REQ-1600 to BW-REQ-1603, BW-REQ-2158 to BW-REQ-2175, BW-REQ-2233 | 0 | — |
| WP-72 | foundation-contract.md | BW-REQ-1167, BW-REQ-1355 to BW-REQ-1361, BW-REQ-2091 to BW-REQ-2107 | 2 | __init__.py |
| WP-15 | contextual-vocabulary-contract.md, room-configuration-contract.md | BW-REQ-0049 to BW-REQ-0123, BW-REQ-0128 to BW-REQ-0137, BW-REQ-0144, BW-REQ-0146 to BW-REQ-0214, BW-REQ-1136 to BW-REQ-1137, BW-REQ-1141 to BW-REQ-1142, BW-REQ-1144 to BW-REQ-1146, BW-REQ-1254 to BW-REQ-1263, BW-REQ-1338 to BW-REQ-1344, BW-REQ-1348 to BW-REQ-1354, BW-REQ-1774 to BW-REQ-1775, BW-REQ-1777 to BW-REQ-1778, BW-REQ-1821 to BW-REQ-1856, BW-REQ-1859 to BW-REQ-1864, BW-REQ-1875 to BW-REQ-1892, BW-REQ-1902 to BW-REQ-1916, BW-REQ-2323 to BW-REQ-2328, BW-REQ-2336 to BW-REQ-2338, BW-REQ-2614 to BW-REQ-2615, BW-REQ-2617 to BW-REQ-2624, BW-REQ-2654 to BW-REQ-2657, BW-REQ-2660, BW-REQ-2667 to BW-REQ-2670 | 35 | — |
| WP-19A | — | BW-REQ-2274 to BW-REQ-2281, BW-REQ-2329 | 0 | — |
| WP-30D | — | see WP-30 | 0 | — |
| WP-20 | — | BW-REQ-1776, BW-REQ-1857 to BW-REQ-1858, BW-REQ-2282 to BW-REQ-2299 | 0 | — |
| WP-26 | foundation-contract.md | BW-REQ-1331 to BW-REQ-1334, BW-REQ-1336, BW-REQ-1521 to BW-REQ-1524, BW-REQ-2386 to BW-REQ-2395, BW-REQ-2406 to BW-REQ-2408, BW-REQ-2414, BW-REQ-2417 to BW-REQ-2418, BW-REQ-2431, BW-REQ-2460 to BW-REQ-2463, BW-REQ-2468 | 0 | — |
| WP-30 | concierge-contract.md, continuity-contract.md, foundation-contract.md, identity-contract.md, operational-trust-contract.md, room-configuration-contract.md, stewardship-contract.md, truth-contract.md | BW-REQ-0045 to BW-REQ-0048, BW-REQ-0145, BW-REQ-0320, BW-REQ-0395, BW-REQ-0478, BW-REQ-0612, BW-REQ-0921, BW-REQ-1034 to BW-REQ-1035, BW-REQ-1403, BW-REQ-1406 to BW-REQ-1409, BW-REQ-1412, BW-REQ-1586 to BW-REQ-1603, BW-REQ-1682 to BW-REQ-1688, BW-REQ-1791 to BW-REQ-1793, BW-REQ-2128 to BW-REQ-2139, BW-REQ-2145 to BW-REQ-2185, BW-REQ-2233, BW-REQ-2528 to BW-REQ-2539, BW-REQ-2649 to BW-REQ-2652, BW-REQ-2659 | 0 | — |
| WP-40 | truth-contract.md | BW-REQ-0215 to BW-REQ-0319, BW-REQ-1130 to BW-REQ-1133, BW-REQ-1138 to BW-REQ-1140, BW-REQ-1171 to BW-REQ-1175, BW-REQ-1278 to BW-REQ-1297, BW-REQ-1404 to BW-REQ-1405, BW-REQ-1410 to BW-REQ-1411, BW-REQ-1423 to BW-REQ-1436, BW-REQ-1445 to BW-REQ-1454, BW-REQ-1469 to BW-REQ-1479, BW-REQ-1494 to BW-REQ-1505 | 0 | — |
| WP-71 | operational-trust-contract.md | BW-REQ-0603 to BW-REQ-0611, BW-REQ-1625 to BW-REQ-1638, BW-REQ-1662 to BW-REQ-1681 | 0 | — |
| WP-21 | foundation-contract.md, identity-contract.md, operational-trust-contract.md | BW-REQ-0524 to BW-REQ-0531, BW-REQ-0620 to BW-REQ-0629, BW-REQ-1211 to BW-REQ-1222, BW-REQ-1224 to BW-REQ-1226, BW-REQ-1764 to BW-REQ-1773, BW-REQ-2108 to BW-REQ-2127, BW-REQ-2300 to BW-REQ-2319, BW-REQ-2322, BW-REQ-2330, BW-REQ-2334, BW-REQ-2359 to BW-REQ-2363, BW-REQ-2378, BW-REQ-2409, BW-REQ-2464 to BW-REQ-2467, BW-REQ-2469 to BW-REQ-2472, BW-REQ-2477 to BW-REQ-2483, BW-REQ-2485 to BW-REQ-2495, BW-REQ-2512, BW-REQ-2540 to BW-REQ-2546, BW-REQ-2550 to BW-REQ-2554, BW-REQ-2584 to BW-REQ-2585, BW-REQ-2594 to BW-REQ-2596, BW-REQ-2599 to BW-REQ-2601, BW-REQ-2603 to BW-REQ-2613 | 1 | voice_enrollment.py |
| WP-41 | foundation-contract.md | BW-REQ-1506 to BW-REQ-1520, BW-REQ-1810 to BW-REQ-1811, BW-REQ-2219 to BW-REQ-2232, BW-REQ-2702 | 0 | — |
| WP-42 | — | BW-REQ-1413 to BW-REQ-1415, BW-REQ-1417 to BW-REQ-1422, BW-REQ-1437 to BW-REQ-1444 | 0 | — |
| WP-50 | stewardship-contract.md | BW-REQ-0439 to BW-REQ-0446, BW-REQ-1156 to BW-REQ-1157, BW-REQ-1159 to BW-REQ-1160, BW-REQ-1162 to BW-REQ-1163, BW-REQ-1166, BW-REQ-1168 to BW-REQ-1170, BW-REQ-1176 to BW-REQ-1184, BW-REQ-1236 to BW-REQ-1237, BW-REQ-1241, BW-REQ-1298 to BW-REQ-1312, BW-REQ-1335, BW-REQ-1779 to BW-REQ-1788, BW-REQ-1796, BW-REQ-1815 to BW-REQ-1820, BW-REQ-2685 to BW-REQ-2701, BW-REQ-2703 to BW-REQ-2742 | 0 | — |
| WP-22 | identity-contract.md, operational-trust-contract.md | BW-REQ-0641 to BW-REQ-0817, BW-REQ-1345 to BW-REQ-1347, BW-REQ-1537 to BW-REQ-1554, BW-REQ-1722, BW-REQ-1724, BW-REQ-1726 to BW-REQ-1727, BW-REQ-1729, BW-REQ-1731 to BW-REQ-1750, BW-REQ-1804 to BW-REQ-1806, BW-REQ-1991 to BW-REQ-2004, BW-REQ-2038 to BW-REQ-2042, BW-REQ-2473 to BW-REQ-2476, BW-REQ-2484, BW-REQ-2597 to BW-REQ-2598 | 20 | — |
| WP-23 | identity-contract.md | BW-REQ-0613 to BW-REQ-0619, BW-REQ-0630 to BW-REQ-0640, BW-REQ-0818 to BW-REQ-0920 | 1 | — |
| WP-25 | — | BW-REQ-1703 to BW-REQ-1706 | 0 | — |
| WP-51 | — | BW-REQ-1194 to BW-REQ-1196, BW-REQ-1465 to BW-REQ-1468, BW-REQ-1555 to BW-REQ-1559 | 0 | — |
| WP-52 | — | BW-REQ-1223, BW-REQ-1227, BW-REQ-1235, BW-REQ-1238 to BW-REQ-1240, BW-REQ-1242 | 0 | — |
| WP-53 | stewardship-contract.md | BW-REQ-0396 to BW-REQ-0438, BW-REQ-0447 to BW-REQ-0477 | 0 | — |
| WP-70 | — | BW-REQ-1147 to BW-REQ-1155, BW-REQ-1158, BW-REQ-1161, BW-REQ-1164 to BW-REQ-1165, BW-REQ-1246 to BW-REQ-1253, BW-REQ-1789 to BW-REQ-1790, BW-REQ-1794 to BW-REQ-1795, BW-REQ-1797, BW-REQ-1807 to BW-REQ-1809, BW-REQ-1896, BW-REQ-1898 to BW-REQ-1900, BW-REQ-1922 to BW-REQ-1975, BW-REQ-1978 | 7 | — |
| WP-24 | foundation-contract.md, operational-trust-contract.md | BW-REQ-0479 to BW-REQ-0523, BW-REQ-0532 to BW-REQ-0602, BW-REQ-1221 to BW-REQ-1222, BW-REQ-1224 to BW-REQ-1226, BW-REQ-1480 to BW-REQ-1493, BW-REQ-1525 to BW-REQ-1536, BW-REQ-2005 to BW-REQ-2037, BW-REQ-2314 to BW-REQ-2317, BW-REQ-2320 to BW-REQ-2322, BW-REQ-2331 to BW-REQ-2335, BW-REQ-2339 to BW-REQ-2353, BW-REQ-2371 to BW-REQ-2377, BW-REQ-2379 to BW-REQ-2385, BW-REQ-2410 to BW-REQ-2413, BW-REQ-2415 to BW-REQ-2416, BW-REQ-2419 to BW-REQ-2421, BW-REQ-2428 to BW-REQ-2429, BW-REQ-2432 to BW-REQ-2442, BW-REQ-2444 to BW-REQ-2445, BW-REQ-2448 to BW-REQ-2459, BW-REQ-2496 to BW-REQ-2511, BW-REQ-2513 to BW-REQ-2527, BW-REQ-2547 to BW-REQ-2549 | 1 | — |
| WP-76 | foundation-contract.md, identity-contract.md | BW-REQ-0641 to BW-REQ-0817, BW-REQ-1345 to BW-REQ-1347, BW-REQ-1537 to BW-REQ-1548, BW-REQ-1586, BW-REQ-1588, BW-REQ-1596 to BW-REQ-1599, BW-REQ-1682 to BW-REQ-1688, BW-REQ-1791 to BW-REQ-1793, BW-REQ-1804 to BW-REQ-1806, BW-REQ-1991 to BW-REQ-2004, BW-REQ-2128 to BW-REQ-2139, BW-REQ-2145 to BW-REQ-2157, BW-REQ-2176 to BW-REQ-2185, BW-REQ-2473 to BW-REQ-2476, BW-REQ-2484, BW-REQ-2528 to BW-REQ-2539, BW-REQ-2597 to BW-REQ-2598, BW-REQ-2649 to BW-REQ-2652, BW-REQ-2659 | 20 | apps/htbw_voice_evidence/htbw_voice_evidence/storage.py |
| WP-91 | — | BW-REQ-1723, BW-REQ-1725, BW-REQ-1728, BW-REQ-1730, BW-REQ-1751 to BW-REQ-1763 | 0 | — |
| WP-32 | foundation-contract.md | BW-REQ-1604 to BW-REQ-1613, BW-REQ-1616 to BW-REQ-1624, BW-REQ-1639 to BW-REQ-1648, BW-REQ-1707 to BW-REQ-1709, BW-REQ-2140 to BW-REQ-2144, BW-REQ-2354 to BW-REQ-2358 | 0 | — |
| WP-60 | concierge-contract.md | BW-REQ-0922 to BW-REQ-0985, BW-REQ-1002 to BW-REQ-1033, BW-REQ-2555 to BW-REQ-2583, BW-REQ-2586 to BW-REQ-2593, BW-REQ-2629 to BW-REQ-2641, BW-REQ-2643 to BW-REQ-2646, BW-REQ-2648, BW-REQ-2653, BW-REQ-2678 to BW-REQ-2684 | 0 | — |
| WP-83 | concierge-contract.md | BW-REQ-1362 to BW-REQ-1365, BW-REQ-1367 to BW-REQ-1372, BW-REQ-2364 to BW-REQ-2370, BW-REQ-2396 to BW-REQ-2405 | 0 | — |
| WP-33 | — | BW-REQ-1416, BW-REQ-1649 to BW-REQ-1661 | 0 | — |
| WP-61 | concierge-contract.md | BW-REQ-0986 to BW-REQ-0992, BW-REQ-1134 to BW-REQ-1135, BW-REQ-1197 to BW-REQ-1210, BW-REQ-1264 to BW-REQ-1277, BW-REQ-1313 to BW-REQ-1322, BW-REQ-1373 to BW-REQ-1388, BW-REQ-1397 to BW-REQ-1402, BW-REQ-1689 to BW-REQ-1702, BW-REQ-1710 to BW-REQ-1721 | 0 | — |
| WP-62 | continuity-contract.md | BW-REQ-0321 to BW-REQ-0394, BW-REQ-1389 to BW-REQ-1396, BW-REQ-1455 to BW-REQ-1464, BW-REQ-1560 to BW-REQ-1573, BW-REQ-1984 to BW-REQ-1990, BW-REQ-2422 to BW-REQ-2426, BW-REQ-2430, BW-REQ-2625 to BW-REQ-2628, BW-REQ-2642, BW-REQ-2647, BW-REQ-2658, BW-REQ-2661 to BW-REQ-2665, BW-REQ-2671 to BW-REQ-2677 | 0 | — |
| WP-75 | — | none mapped (governance) | 0 | — |
| WP-80 | foundation-contract.md | BW-REQ-1143, BW-REQ-1366, BW-REQ-1614 to BW-REQ-1615, BW-REQ-2186 to BW-REQ-2218, BW-REQ-2234 to BW-REQ-2241 | 0 | — |
<!-- /generated:wp_requirements -->

## 8. Blocked requirements

Requirement-level blockers only (definition gaps and decision conditions recorded on the requirement).
A blocked requirement stays in the plan; nothing is excluded.

<!-- generated:blocked -->
| Blocker | Requirements | Permanent IDs |
|---|---|---|
| DEC-02 | 94 | BW-REQ-1036 to BW-REQ-1129 |
| DEC-17 | 12 | BW-REQ-1194 to BW-REQ-1196, BW-REQ-1465 to BW-REQ-1468, BW-REQ-1555 to BW-REQ-1559 |
| DEC-20 | 7 | BW-REQ-1223, BW-REQ-1227, BW-REQ-1235, BW-REQ-1238 to BW-REQ-1240, BW-REQ-1242 |
| DEFINITION GAP | 3 | BW-REQ-1977 to BW-REQ-1978, BW-REQ-1982 |
| OD-100 | 3 | BW-REQ-1858, BW-REQ-1892, BW-REQ-2119 |
<!-- /generated:blocked -->

## 9. First execution unit: WP-13A Store persistence layer

**Status: COMPLETE — OWNER ACCEPTANCE: PASS at IC-1 (DL-200, 2026-12-20, commit `3538d5f`, Issue #231
closed).** Acceptance is recorded per requirement for the 29 WP-13A requirements with requirement-level
tests (delivery status OWNER ACCEPTED (REQUIREMENT LEVEL)); the remaining DEC-03 requirements stay with
WP-13, WP-30B and WP-72. The plan below is kept as the record of what was authorized.

**Why first.** WP-13A is the only Foundation package that every configuration, People, trust,
Explainability and removal package depends on, and it changes nothing the household sees. Its
contracts are settled (DL-191: placement, CR-1 to CR-9, C1 to C10); its open questions are test items,
not decisions (package section 14). It depends on no refactoring: it adds the Stores beside today's
subentries, and WP-13 moves the data afterwards. It is not blocked by DEC-16, which gates WP-13 only.

| Item | Content |
|---|---|
| Work package | WP-13A (parent WP-13), track T2 |
| Governing issue | See the plan table (section 5) |
| Requirements | The DEC-03 Store requirements of CAP-112: configuration placement, CR-1 to CR-9, C1 to C10 (BW-REQ-2044 to BW-REQ-2090) |
| Source files expected to change | `custom_components/htbw/__init__.py` (StoreSet setup, markers, C1 to C9), `models.py` (runtime data), `diagnostics.py` (Store diagnostics with redaction), `repairs.py` (C-case fix flows), a new Store module reusing `recovery.py` patterns; tests under `tests/components/htbw/` |
| Excluded | Moving Places out of subentries (WP-13), People, trust content, Explainability, HA-DEV reset, Production |
| Prerequisites | DEC-24 (approved, DL-198); Owner acceptance of this baseline and authorization of WP-13A (both DL-199) |
| Required tests | WSL pytest for C1 to C10 and CR-1 to CR-9: missing and corrupt files with and without a marker, unwritable file, restart between writes, read-back through a second Store instance, newer stored version, failed migration; Ruff, format, strict mypy; CI |
| Owner acceptance | After deployment to HA-DEV through `scripts/deploy-to-ha.ps1` (dry run first): Places open and save as before; Merged Places, Merge and Unmerge unchanged; P-09 recovery behaves as before; no new Repairs issue; diagnostics show the Stores without private data |
| Next package | WP-13 (authorized by DL-201; IN PROGRESS, Issue #232), with WP-30B able to start on the same Stores once WP-30A is done |

## 10. Release 1.0 acceptance gates

Release 1.0 is accepted only when every gate has its evidence. Development completion never authorizes
Production deployment, Production migration or Production configuration changes (gate G-K).

<!-- generated:gates -->
| Gate | Name | Evidence required | Work packages |
|---|---|---|---|
| G-A | Requirements completeness | Every Release 1.0 requirement has a delivery status other than BLOCKED or a recorded Owner disposition, Requirement-level test link or recorded verification for every requirement (WP-03 convention), release-1-baseline.json metrics 8 to 10 are zero | WP-03 |
| G-B | Architectural conformance | Every legacy module RETAIN, REFACTOR or REPLACE disposition closed in its work package (code-map.json reconciliation), No config subentry carries configuration; Stores per DL-191, CAP-013 conformance evidence (WP-17) | WP-13, WP-17 |
| G-C | Home Assistant quality | Gold rules evidenced against the official Quality Scale (home-assistant-quality.md), including rules that lose their exemption with entities and devices, Platinum gaps recorded, hassfest and HACS validation in CI | WP-14, WP-70 |
| G-D | Functional integration | Each Framework stage exercised through its governed Foundation relationships in Owner HA-DEV runs (Truth WP-40, Identity WP-23, Operational Trust WP-24, Stewardship WP-53, Continuity WP-62, Concierge WP-60) | WP-40, WP-23, WP-24, WP-53, WP-62, WP-60 |
| G-E | Authorization and privacy | Authorization tests: non-admin, self, proxy fails closed, Revocation and restore reconciliation tests (DL-190), Diagnostics redaction tests, Owner checks of disclosure behaviour on HA-DEV | WP-21, WP-24, WP-25, WP-83 |
| G-F | Persistence and recovery | C1 to C10 and CR-1 to CR-9 tests (WP-13A), Owner runtime acceptance of the adapted recovery trigger (X-1), Restart, backup and restore checks; removal run RM-1 to RM-9 (WP-72) | WP-13A, WP-13, WP-72, WP-30D |
| G-G | Performance | Measurements against Owner-set targets (DEC-02) and Explainability thresholds (WP-30A); no target is assumed before the Owner sets it | WP-02, WP-30A |
| G-H | Failure behaviour | Failure-policy tests per action class in both Explainability modes, DL-41 unavailable states for every optional dependency, Repairs for every C-case | WP-13A, WP-30B, WP-30C |
| G-I | Release 1.0 / Release 2.0 boundary | Core-side IF-11 contract tests against the stub appliance pass (WP-80), Core operates with no appliance (dormant), No appliance capability claimed; no end-to-end appliance performance claimed | WP-80 |
| G-J | Owner acceptance | Owner HA-DEV eyes-and-ears acceptance recorded per work package, independent of automated tests | — |
| G-K | Production readiness (separately governed) | Separate Owner authorization for any Production deployment, migration (#222) or configuration change; development completion authorizes none of them | WP-51 |
| G-L | Unsaved Changes Protection (DL-223, DL-224) | WP-19A Owner-accepted on HA-DEV (criteria A to F), Every configuration work package that builds or changes an explicit-save surface verifies applicable compliance through the shared mechanism and automated UI tests before it is complete (DL-224 clause 1), Native Home Assistant flows (Integration and Household Settings) keep Home Assistant's own mechanisms | WP-19A |
<!-- /generated:gates -->

## 11. Planning exceptions

Recorded for targeted resolution; none restarts architecture governance (DL-198).

<!-- generated:exceptions -->
| ID | Class | Finding | Requirements | Work packages | Smallest decision | Blocks |
|---|---|---|---|---|---|---|
| PE-01 | ARCHITECTURAL CONTRADICTION (documentation) | OD-36 is closed by DL-133 in the open-decision index (OD-39 by DL-132) but treated as an open Preservation Holds decision in DL-192, the Foundation contract removal rules and foundation.json. | BW-REQ-1357, BW-REQ-1454, BW-REQ-2095, BW-REQ-2107 | WP-72, WP-30D | Owner states what the DL-192 deferral refers to, or that the blueprint cites DL-132 and DL-133 instead | Only erasure and retention of evidence under a hold; nothing else (DL-198) |
| PE-02 | NEW DEPENDENCY | DEC-16 is open: whether HA-DEV is the only installation holding Room configuration. If another installation holds it, WP-13 needs a governed migration; if not, DL-197 applies and no migration is built. | — | WP-13 | Owner confirms which installations hold BehavesWell Core Room configuration (DEC-16), and later authorizes the HA-DEV reset | Nothing (resolved) |
| PE-03 | REFACTORING DISCOVERY | Household Voice Identity settings (Voice Identity enabled, Retain Enrollment Recordings) live in config entry options; DL-191 limits the entry to installation and provider-connection settings, so they move to htbw.household unless the WP-13 Native-First assessment shows the options flow must keep them. | — | WP-13 | Owner confirms the three settings stay in the household entry options (or directs the move to htbw.household) | Nothing (resolved) |
| PE-04 | SCOPE CHANGE (question) | CAP-010 (individual Place recovery) keeps release UNVERIFIED, while the approved recovery adaptation (DL-190, DL-191) puts individual Place recovery in Release 1.0 through CAP-009 requirements. | BW-REQ-1976, BW-REQ-2078 | WP-13 | Owner confirms CAP-010 is carried by CAP-009 in Release 1.0 (or assigns it) | Nothing (resolved by DL-207) |
| PE-05 | FUTURE ENHANCEMENT (risk) | DEC-23 (Advanced Analytics definition) is open; if Advanced Analytics needs Release 1.0 interfaces (Historical Truth, Explainability Record access), WP-30 and WP-40 designs may need additions. | — | WP-30B, WP-40 | DEC-23 | Nothing (DL-198: unrelated open decisions do not block settled work) |
| PE-06 | NEW DEPENDENCY | OD-97 (identity attribution error correction) is open for CAP-030; it controls correction and feedback behaviour only. | — | WP-23 | OD-97 | The correction and feedback behaviour of WP-23 only |
| PE-07 | SCOPE CHANGE (question) | CAP-180 (distribution repository split) has release UNVERIFIED; DEC-22 must record whether Release 1.0 includes official catalog submission before any release candidate. | — | WP-74 | DEC-22 for CAP-180 | Release candidate only |
| PE-08 | NEW VERIFICATION EVIDENCE (traceability limit) | required_decisions is derived per feature, so requirement-specific decision links (for example DEC-02 for the IF-11 timeout, BW-REQ-2198 and BW-REQ-2237) are not recorded on the requirement; blockers in the baseline use requirement-level evidence (definition gaps and decision conditions). | BW-REQ-2198, BW-REQ-2237 | WP-80 | None | Nothing |
<!-- /generated:exceptions -->

## 12. Change control

This baseline is a controlled execution plan, maintained throughout development; it is not a prediction
of every implementation detail. New evidence is classified and handled as follows:

| Class | Handling |
|---|---|
| IMPLEMENTATION DETAIL | Resolved within the existing issue; no baseline change |
| REFACTORING DISCOVERY | Update the module's `reconciliation` in code-map.json, the owning work package and its issue |
| DEFECT | Record and link to the affected `BW-REQ` IDs (DL-180 DEFECT) |
| MISSING REQUIREMENT | Requirements governance (DL-182) before implementation; never invented |
| ARCHITECTURAL CONTRADICTION | Stop only the affected work; escalate with the smallest decision (DL-198) |
| NEW DEPENDENCY | Update `prerequisites` in work-packages.json and the affected issues' relationships |
| FUTURE ENHANCEMENT | Record separately; never silently added to Release 1.0 |
| NEW VERIFICATION EVIDENCE | Update the requirement's tests (WP-03) and acceptance traceability |
| SCOPE CHANGE | Record the proposal, affected requirements, release impact and dependencies; Owner decision |

Every material change records what changed, why, its evidence, the affected requirements, issues and
work packages, the dependency consequences and its approval status (in the commit, the issue and,
where a register changes, the register). **Drift detection:** `blueprint.py validate` fails when a
Release 1.0 requirement loses its work package, issue or verification path; a work package loses its
issue or definition; a prerequisite leaves the plan; a blocking decision is already approved; a legacy
module has no reconciliation; or a package uses a capability before the refactoring of its legacy
module. Blocked work stays in the plan with its blocker named until the decision is made.

## 13. Boundaries

- **Greenfield (DL-197).** Disposable HA-DEV configuration and test data may be abandoned and
  recommissioned on the Foundation model; no work package builds migration tooling for it. DEC-16
  is decided (DL-201, PE-02 resolved): the experimental HA-DEV Room configuration is disposable and is
  not migrated. The Owner removed the experimental entry; the HA-DEV reset is not performed
  (ha-dev-clean-baseline.md).
- **Production.** This baseline authorizes no Production deployment, migration, deletion or
  configuration change. The Asset Intelligence Production migration stays separately governed under
  #222 (WP-51).
- **Not authorized now:** runtime implementation of any package, HA-DEV deployment or reset, data
  deletion or migration, the Extended Intelligence appliance, and closing implementation issues.
