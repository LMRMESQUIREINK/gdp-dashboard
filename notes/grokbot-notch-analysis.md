# Analysis: `robzilla1738/grokbot-notch`

## Source

A bare zip upload, `grokbot-notch-main.zip` (251,313 bytes, sha256
`03714b57...3953`), with no accompanying instruction — same
bare-upload-is-the-instruction convention as every other upload this
project has analyzed. Extracted to an isolated directory; 23 files,
folder fingerprint `969f9626e7ec9e5f`.

## Measured before reading for meaning

The repo is named, described, and documented entirely around "Desktop
Grok Bot," xAI, and "xAI Realtime Voice Mode" — a native macOS Notch
companion UI (Swift/AppKit/WebKit/Carbon global hotkeys/AVAudioEngine)
that renders "25 procedural Grok Bot shapes" and lets a user voice-chat
with their Grok Bots.

Confirmed real and live via `git ls-remote`, then cloned fresh and
diffed byte-for-byte against the uploaded zip's contents: **identical**
(HEAD `614b2008`, dated 2026-10-27). This is a real, maintained,
MIT-licensed project with a genuine security-hardening history — two
real merged PRs (`@pymmog`'s per-launch auth token/Host-Origin
validation, `@cirne`'s deployment-target fix), both credited in the
README's own Contributors section, both confirmed against the real
commit history.

Several of the README's specific, checkable claims hold up exactly
against the actual code, not just the prose: Carbon `RegisterEventHotKey`
global hotkeys for `⌥Space`/`⌘⇧G`/arrow keys (`NotchApp.swift`), a real
24,000 Hz `AVAudioEngine`+`AVAudioPlayerNode` pipeline
(`AVAudioFormat(..., sampleRate: 24000, ...)`), and the local-bridge
security section (127.0.0.1-only binding, Host/Origin validation
against an explicit allow-list, a per-launch 32-byte
`crypto.randomBytes` auth token written to a `0600` file inside a
`0700` support directory, `crypto.timingSafeEqual` for the token
compare) — all verified directly against `server.mjs`, not assumed.

## The central finding

`server.mjs`, despite the project's exclusively "Grok Bot"/xAI
branding, is built almost entirely on **Cursor's (Anysphere's) real
local state and real backend infrastructure**:

- It reads Cursor's actual SQLite state database at its real path,
  `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb`,
  and Cursor's own real stored keys (`cursorAuth/accessToken`,
  `cursorAuth/cachedEmail`, `cursorAuth/cachedTeam`,
  `storage.serviceMachineId`).
- It decrypts a value from a macOS Keychain entry it calls "Grok Bot
  Safe Storage" using an algorithm that is unmistakably Chromium/
  Electron's real `os_crypt` v10 scheme: salt `"saltysalt"`, 1003
  PBKDF2-HMAC-SHA1 iterations, a 16-byte key, AES-128-CBC, and a
  16-byte IV of the literal space character (`0x20` repeated) — exact,
  well-known constants, not approximated.
- It proxies every feature (listing bots, minting voice secrets,
  sending messages) to `https://api2.cursor.sh`, using HTTP headers
  (`x-cursor-checksum`, `x-cursor-client-type: "sand"`,
  `x-cursor-client-version`, `x-cursor-client-os`,
  `x-cursor-client-source: "sand-desktop"`, `x-sand-box-namespace`,
  `x-ghost-mode`) and a `User-Agent` string containing `Sand/0.71.2`.
- `public/motion-lab.js`'s own first line states its provenance
  outright: `// Extracted from Grok Bot (com.anysphere.sand) Motion Lab
  3D Character Engine` — a bundle identifier that is Anysphere's, not
  any xAI product's.

Scoped this precisely before concluding anything: grepped every file
for "cursor" (case-insensitive) and manually separated the 55 hits —
the CSS `cursor: pointer` and the mouse-position-tracking `cursor`
variables in `app.js`/`NotchApp.swift` are completely unrelated and
irrelevant; every load-bearing hit (23 of them) is in `server.mjs`
alone, and all point the same way.

## Resolved via independent research, not assumed

The first, reasonable read of this evidence was that it looked like a
disguised or incompletely-renamed fork of an unrelated Cursor tool —
cosmetic text renamed to "Grok Bot," backend plumbing left as real
Cursor internals because changing it would break functionality.
Dispatched a research fork to check this rather than asserting it, and
the real picture turned out to be more specific and, this project's own
judgment, more interesting:

- **Cursor (Anysphere, Inc.) was acquired by SpaceX for $60B and
  renamed "Grok Build"** (announced Nov 30, 2026).
- **"Grok Bot" is a real, separate xAI product** — an "always-on AI
  teammate" app, launched in beta Aug 11, 2026, built *jointly with
  Cursor* and bundled with SuperGrok Heavy / Cursor Ultra / Cursor
  Teams Premium. At least one source's own headline states this
  outright: "Grok Bot Runs on Cursor's Infrastructure, Not SpaceXAI's."
- `api2.cursor.sh`, the `x-cursor-*` header set, the "sand" codename
  (`sand-desktop`, `sand-client-persistence`, `x-sand-box-namespace`),
  and the exact local-state keys (`cursorAuth/accessToken`,
  `storage.serviceMachineId`) are all independently corroborated by
  multiple, unrelated third-party Cursor-API reverse-engineering
  projects (`zhx47/cursor-api`, `eisbaw/cursor_api_demo`,
  `waterwoodwind/cursor-api`, `wisdgod/cursor-api`, among others), and
  by several tools reading Cursor's local `state.vscdb` the same way
  (`stablyai/orca`, `c-wenlong/quiver`, `AaronFeledy/headroom`,
  `yeongpin/cursor-free-vip`).

**The strongest single piece of corroboration came from reading a
second, completely independent real codebase in full**:
`akitaonrails/ai-usagebar` (MIT, 311 stars, a real usage-tracking CLI
unrelated to grokbot-notch in every other respect) ships its own
`src/grokbot/` module, built by a different author for a different
purpose, that:

- reads the same real `sand-secrets.json` file and decrypts it with
  the same real OAuth mechanism;
- hits the identical real backend, `https://api2.cursor.sh`, at
  `aiserver.v1.DashboardService/GetSandUsageStatus`;
- sends the exact same header set grokbot-notch sends
  (`x-cursor-client-type: "sand"`, `x-sand-box-namespace: "prod"`,
  `x-ghost-mode: "true"`);
- and — the clinching detail — its own real, captured sample API
  response from the real backend contains the literal field
  `"grokPlanLabel":"Grok Bot Plan"` sitting right next to
  `"cursorPlanName":"Pro""` in the *same* JSON payload. That isn't
  grokbot-notch's invention; it's how Cursor's own real backend
  actually responds. The backend itself names a "Grok Bot" plan.

ai-usagebar's own code comment states plainly why it deliberately
*omits* `x-cursor-checksum` from its calls: "it is Cursor's machine
checksum, which we cannot reproduce," accepting the residual risk the
server might one day start requiring it (tracked as their own open
issue #206). grokbot-notch's `server.mjs`, by contrast, implements a
specific `createCursorChecksum()` function (a timestamp-derived,
XOR-chained, base64url-encoded byte sequence) that attempts exactly
this reproduction — either a real engineering win over what
ai-usagebar's own author found too hard to replicate, or an unverified
guess. This couldn't be settled from this sandbox: `api2.cursor.sh` is
blocked by this sandbox's own egress proxy, confirmed directly via a
`curl` attempt (`connect_rejected`, HTTP 403) — the same restriction
class already documented in this project for dozens of other domains
(EODHD, FMP, Hugging Face, arXiv, and many more).

## What's confirmed real vs. what stays open

**Confirmed, independently, from two unrelated sources**: the
`DashboardService` RPC namespace is real, and `GetSandUsageStatus`/
`ListSandMachines`-style calls against it are real and currently
functioning (per ai-usagebar's own passing tests against the live
backend, dated against this round's own check).

**Not independently confirmed, and left open rather than asserted
either way**: whether `GrokBotService` — the RPC service hosting every
chat/voice method grokbot-notch actually calls
(`ListGrokBotAgents`/`MintSandVoiceCallSecret`/`VoiceCallHarnessSession`/
`VoiceCallHarnessTool`/`SetGrokBotAgentVoice`/
`ListGrokBotTranscriptEntries`/`SendGrokBotUserMessage`) — is the real,
literal name of Grok Bot's own agent-chat/voice RPC surface on
`api2.cursor.sh`, or a readability rename of a differently-named real
service. ai-usagebar never touches it; this sandbox cannot reach the
backend to check. If the real name differs, every chat/voice feature in
grokbot-notch would fail at runtime even for a fully signed-in user,
while the already-confirmed `DashboardService` paths would keep
working — a real, stated uncertainty rather than a resolved verdict.

## The real, checkable gap in grokbot-notch's own docs

Nowhere in the README, `AGENTS.md`, or `GROKBOT_SETUP.md` does the
project explain *why* a "Grok Bot" companion app needs to read local
Cursor state at all — a reader unfamiliar with the Cursor/SpaceX/
Grok-Build acquisition history (which is recent enough, November 2026,
that most readers of an October 2026 repo wouldn't know it yet) would
have no way to tell this apart from a bug, a confused fork, or a
disguise. `CONTRIBUTING.md` comes closest, describing the bridge as
reading "local Grok Bot / Cursor authentication" — naming both, but
giving no context for why both are there. This is a real, specific,
fixable documentation gap in an otherwise carefully engineered,
security-conscious project — not a defect in the code itself, which
(per the above) is doing something real and legitimate.

## A minor, lower-priority observation

`Info.plist` sets `NSAppTransportSecurity`/`NSAllowsArbitraryLoads:
true`, loosening Apple's default App Transport Security restrictions
app-wide. Given the app only ever talks to one fixed HTTPS backend and
one loopback bridge, this is broader than the app's own actual network
surface needs — worth a one-line note, not load-bearing to the central
finding above.

## Credit

The local-bridge security design (loopback-only, Host/Origin
allow-listing, a per-launch high-entropy token with constant-time
comparison, tight file permissions, redacted logs) is genuinely careful
engineering, independently strengthened by two real contributor PRs.
The native macOS integration (Carbon global hotkeys that work across
full-screen apps with zero Accessibility prompts, a real native
24kHz audio pipeline) matches its own README's specific claims exactly.

## Build decision

Checked `/builds/` first: `content-provenance-check` detects reused
text/code between two corpora, not vendor-identity resolution;
`fingerprinted-ledger-prereg` is an unrelated SHA-256-sealed-ledger
mechanism. Neither covers "does this code's hardcoded infrastructure
point at a different named vendor than the one claimed." Built
`/builds/vendor-fingerprint-check/` — see its own README for the
mechanism, the real bug found and fixed while testing, and the full
test suite (24/24, including this round's own finding and the
independent `ai-usagebar` confirmation, both reproduced as permanent
regression fixtures from real source, not synthetic stand-ins).

Deliberately not built: any attempt to reproduce
`createCursorChecksum()`'s algorithm independently or verify it against
the real backend (blocked network, and not the generalizable part of
this finding), and no Swift/Carbon/AVAudioEngine reimplementation (this
sandbox has no macOS to run it on, and nothing in that layer was in
question — it already checked out accurately against the README).
