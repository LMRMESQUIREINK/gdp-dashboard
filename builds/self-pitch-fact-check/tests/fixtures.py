"""Real fixtures for this round's SARA/S.C.A.L.A. finding.

PITCH_TEXT is the pasted Medium article text, "14 Industries, 1
Platform: Why We Built an AI Operating System Instead of Another CRM"
(Alessandro Binda), verbatim. AUTHORITATIVE_README_EXCERPT is drawn
directly from the real, already-cloned open-source SARA repo
(github.com/Alessandro114/sara, commit a4462c19c, 2026-11-20) --
specifically the lines confirmed in this round via direct grep/sed
against the live clone: the provider-chain bullet, the embedding-model
env var table, and the full 20-row vertical table with its per-item
"Brain in this repo" column.
"""

PITCH_TEXT = """
14 Industries, 1 Platform: Why We Built an AI Operating System Instead of Another CRM

SARA speaks Italian, English, Spanish, and Portuguese. She runs on a
self-hosted LLaMA model -- no per-token API costs, no data leaving our
servers.

So we built 14 vertical modules, each pre-configured for its industry:

PropertyOS for real estate: property listings, valuations, open house
scheduling, buyer matching, multi-currency support for international
investors.

DineOS for restaurants: digital menu with QR ordering, table
reservations, shift management, supplier ordering, loyalty programs.

BeautyOS for salons and spas: appointment booking, treatment history,
client preferences, product inventory, before/after photo galleries.

MotorOS for car dealerships: vehicle inventory with market valuations,
test drive scheduling, trade-in assessments, follow-up automation.

PraxisOS for professional firms: case management, court date tracking,
document templates, billing with timesheet integration.

CleanOS for cleaning companies: work orders with GPS checkins, team
assignments, quality checklists, client satisfaction surveys.

And 8 more: TravelOS, DermalyOS, StudioOS, AgencyOS, NetworkOS, ShopOS,
WellnessOS, ServiceOS.

Total infrastructure: two Hetzner servers (production + development),
PostgreSQL, Redis, Ollama for AI inference. Monthly cost: under 200 euros.
"""

PITCH_14_VERTICALS = [
    "PropertyOS", "DineOS", "BeautyOS", "MotorOS", "PraxisOS", "CleanOS",
    "TravelOS", "DermalyOS", "StudioOS", "AgencyOS", "NetworkOS", "ShopOS",
    "WellnessOS", "ServiceOS",
]

AUTHORITATIVE_README_EXCERPT = """
- Multi-provider LLM chain (Groq -> Cerebras -> SambaNova -> Mistral)
  with automatic failover -- zero downtime when one provider is
  rate-limited

| `OLLAMA_BASE_URL` | No | Ollama URL if using local embeddings |
| `EMBED_MODEL` | No | Embedding model -- must be 1024d. Default:
  `mxbai-embed-large` |
"""

# --------------------------------------------------------------------
# DeepSeek-R1 round: a reproduction's claimed reward functions vs. the
# real, primary DeepSeek-AI paper (deepseek-ai/DeepSeek-R1,
# DeepSeek_R1.pdf, cloned and pdftotext'd directly this round). The
# repeated Fareed Khan reproduction article ("Building DeepSeek R1 from
# Scratch Using Python", already analyzed in an earlier round -- see
# /notes/deepseek-r1-from-scratch-analysis.md) implements five named
# reward functions: accuracy, format, reasoning_steps, cosine_scaled,
# repetition_penalty. The real paper's own Reward Modeling section
# (2.2.2) states plainly: "we adopt a rule-based reward system that
# mainly consists of two types of rewards: Accuracy rewards... Format
# rewards..." -- and section 2.3.2 adds exactly one more for R1's
# reasoning-oriented RL stage: "we introduce a language consistency
# reward during RL training... we combine the accuracy of reasoning
# tasks and the reward for language consistency by directly summing
# them." Grepped the full pdftotext output directly for "cosine",
# "repetition" (as a reward, not a decoding artifact), and
# "reasoning_steps"/"reasoning step" (as a reward, not an MCTS search
# term) -- zero hits for any of the three as a named reward mechanism
# anywhere in the paper's 884+ lines.
DEEPSEEK_R1_CLAIMED_REWARD_FUNCTIONS = [
    "accuracy",
    "format",
    "reasoning_steps",
    "cosine_scaled",
    "repetition_penalty",
]

# Binary: "Yes" = the real paper documents this as an actual reward
# mechanism somewhere in its pipeline; anything not a key here was
# checked directly (via grep on the real pdftotext output) and found
# nowhere as a named reward.
DEEPSEEK_R1_PAPER_REWARD_STATUS = {
    "accuracy": "Yes",            # section 2.2.2 (R1-Zero) + 2.3.2 (R1)
    "format": "Yes",              # section 2.2.2 (R1-Zero only)
    "language_consistency": "Yes",  # section 2.3.2 (R1's RL stage only)
}

# The real, full 20-row vertical table confirmed via `sed` against the
# live clone this round (see conversation for the exact command/output).
AUTHORITATIVE_VERTICAL_STATUS = {
    "DineOS": "Yes",
    "PropertyOS": "Yes",
    "BeautyOS": "Yes",
    "MotorOS": "Yes",
    "WellnessOS": "Definition only",
    "PraxisOS": "Yes",
    "ShopOS": "Definition only",
    "AgencyOS": "Yes",
    "StudioOS": "Yes",
    "CleanOS": "Yes",
    "TravelOS": "Yes",
    "NetworkOS": "Yes",
    "DermalyOS": "Yes",
    "FranchiseOS": "Definition only",
    "ProjectOS": "Definition only",
    "ReputationOS": "Definition only",
    "LandIQ": "Yes",
    "AdOS": "Definition only",
    "ServiceOS": "Definition only",
    "TenderOS": "Definition only",
}

# GitHub Copilot features/plans pages (github.com/features/copilot,
# github.com/features/copilot/plans), fetched and read directly this
# round -- not a pitch summarized from memory. The Pro tier's own
# top-level plan-summary bullet claims this feature as included; the
# SAME page's own detailed feature-comparison table, further down,
# marks the identical capability "Not included" for Pro. Confirmed via
# a second, targeted direct fetch of the plans page specifically to
# check this contradiction wasn't a secondary-source summarization
# artifact -- the exact row text and "Included"/"Not included" values
# were read verbatim from the live page.
COPILOT_PRO_CLAIMED_FEATURES = [
    "3rd party agents (Claude Code and Codex)",
]

# The real comparison-table row's own status value for the Pro column,
# read verbatim: "Delegate tasks to third-party coding agents like
# Claude by Anthropic and OpenAI Codex (Preview)" -> Pro: "Not included"
# (Free: "Not included", Pro+: "Included", Max: "Included").
COPILOT_PRO_TABLE_STATUS = {
    "3rd party agents (Claude Code and Codex)": "Not included",
}

# ---------------------------------------------------------------------------
# Module-description-overlap fixtures: the ReStructure AI / Jev newsletter
# round (/notes/jev-restructure-marketing-system-analysis.md).
# ---------------------------------------------------------------------------

# From /builds/restructure-ai-gate/source/article.txt ("What One AI
# System That Runs a Whole Business Actually Does"), Module 1's own
# text, quoted verbatim:
#   "Claude runs the marketing the way a growth team runs a launch:
#   which ads bring in leads, and what people search right before they
#   buy. Jev scores every ad on real leads, not likes, so the budget
#   follows what works... Jev handles the typed judgment (is this ad
#   producing real leads, yes or no). Spend is reallocated against lead
#   quality, not engagement..."
RESTRUCTURE_GATE_MARKETING_MECHANISMS = (
    "jev scores own-ad lead quality yes/no",
    "ad spend reallocated by lead quality not engagement",
    "claude writes angles and briefs",
)

# From the pasted newsletter article, "Jev AI Inside a Marketing
# System: How One Model Reads 700 Ads in 41 Seconds"
# (re-structure.ai/newsletter/...), its own stated mechanisms under
# the "Monday research," "content gate," and "inbox" sections, quoted
# in substance:
#   Monday research: "Jev AI reads each [competitor] ad and tags it...
#   does it lead with price? With proof? With urgency? What's the
#   actual offer?"
#   Content gate: "Jev AI reads the draft and checks it against three
#   things: is it on brand, does it over promise, and is there
#   anything sensitive in it."
#   Inbox: "Jev AI scores each message for three things: how angry it
#   is, how urgent it is, and how ready the person is to buy."
JEV_NEWSLETTER_MARKETING_MECHANISMS = (
    "jev tags competitor ads for content angles",
    "jev gates drafts on brand/overpromise/sensitivity before publish",
    "jev scores inbound messages for anger/urgency/buy-readiness",
)

# A clean, discrimination-test pair: two self-published surfaces
# describing the SAME module that genuinely do share a mechanism, so
# the overlap check isn't always "zero" by construction. Synthetic,
# built for this test only -- not drawn from any real source.
CLEAN_FINANCE_SURFACE_A_MECHANISMS = (
    "jev flags anomalous spend",
    "claude writes the daily one-page summary",
)
CLEAN_FINANCE_SURFACE_B_MECHANISMS = (
    "jev flags anomalous spend",
    "dunning reminders fire automatically",
)

# From this project's akaunting/akaunting round
# (/notes/akaunting-analysis.md). AKAUNTING_PITCH_TEXT is drawn
# verbatim from the real repo's own README.md and manifest.json (the
# two places a reader meets the product before opening any PHP file).
# AKAUNTING_AUTHORITATIVE_TEXT quotes, in substance, the real
# enforcement mechanism read directly from app/Traits/Plans.php and
# app/Traits/SiteApi.php: creating an invoice, user, or company calls
# getAnyActionLimitOfPlan(), which (when config('app.installed') is
# true -- always true after the documented `php artisan install`
# step) fetches 'plans/limits' from https://api.akaunting.com/, with
# the request headers carrying a real API key plus Info::all()'s own
# real row counts, server IP, and loaded PHP extensions, cached one
# hour -- and FAILS CLOSED (blocks the action) if that call can't be
# completed. There is no config flag found anywhere in the repo to
# turn this off.
AKAUNTING_PITCH_TEXT = """
# Akaunting

Online accounting software designed for small businesses and
freelancers. Akaunting is built with modern technologies such as
Laravel, VueJS, Tailwind, RESTful API etc.

manifest.json: "description": "Free invoicing and accounting software
for small businesses and freelancers."

## License

Akaunting is released under the [BSL license](LICENSE.txt).
"""

AKAUNTING_AUTHORITATIVE_TEXT = """
app/Traits/Plans.php -- getPlanLimitByType($type):
    if (! config('app.installed') || running_in_test()) { ...always
    allow... }
    if (! $data = $this->getPlanLimits()) {
        $limit->action_status = false;
        $limit->message = "Not able to create a new $type.";
        return $limit;
    }

app/Traits/Plans.php -- getPlanLimits():
    return Cache::remember('plans.limits', Date::now()->addHour(),
        function () {
            return static::getResponseData('GET', 'plans/limits', ['timeout' => 10]);
        });

app/Traits/SiteApi.php -- siteApiRequest():
    public static $base_uri = 'https://api.akaunting.com/';
    'headers' => [
        'Authorization' => 'Bearer ' . Info::getApiKey(),
        'Information'   => json_encode(Info::all()),
    ]

app/Utilities/Info.php -- all():
    'companies' => Company::count(),
    'users' => $users_count,
    'invoices' => Document::allCompanies()->invoice()->count(),
    'customers' => Contact::allCompanies()->customer()->count(),
    'ip' => static::ip(),

app/Jobs/Auth/CreateUser.php, CreateCompany.php, Document/CreateDocument.php
-- authorize(): $limit = $this->getAnyActionLimitOfPlan(); if
(! $limit->action_status) { throw new NotAllowed($limit->message); }
-- called unconditionally, with no is_cloud() gate, for every install.
"""

# ---------------------------------------------------------------------------
# Completeness-claim fixtures: the ReStructure AI "chip" roadmap round.
#
# The earlier /builds/restructure-ai-gate/ round read a secondary
# article's own embedded diagram directly (cropped quadrants, 4x
# upscaled) and found six fully-labeled department boxes with their
# own internal sub-flow diagrams: Marketing, Sales, Customer Success,
# Operations, Finance, Risk & Legal -- presented as six parts of one
# already-functioning system (the article's own screenshot cutoff left
# whether a claimed ninth/tenth department exists below the fold
# genuinely unconfirmed, a coverage limit, not a false-count finding).
#
# This round, the user pasted the actual content of three
# re-structure.ai capability/product pages directly (the domain itself
# stayed blocked -- 403 connect_rejected -- confirmed again this
# round), giving real PRIMARY-SOURCE text from the apparent operator's
# own site for the first time, rather than only a secondary article
# about it. The product is branded "Reese" there, not "ReStructure AI"
# or "Jev" by name on these specific pages -- noted as a real, open
# question (same brand/domain, different product name on the primary
# pages vs. the secondary coverage), not resolved either way.
#
# The m1 page ("Reese M1 . Marketing") gives the real, current product
# roadmap table, quoted in substance from "The lineup" section:
#   Reese M1 . Marketing -- Available now (36 agents across research,
#     content, creative, distribution, email, and analytics)
#   Reese M1 . Sales -- Next (prospecting, follow-ups, proposals,
#     pipeline updates, handed leads straight from Marketing)
#   Reese M1 . Ops -- Planned (invoices, scheduling, reporting, admin)
# Customer Success, Finance, and Risk & Legal -- three of the six
# departments the earlier gate round's diagram showed as fully-labeled,
# already-functioning boxes -- appear NOWHERE in this real roadmap
# table, not even as a fourth "Planned" row.
RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS = (
    "Marketing",
    "Sales",
    "Customer Success",
    "Operations",
    "Finance",
    "Risk & Legal",
)

# "Operations" is mapped to the real roadmap's own "Ops" label as the
# obvious short form -- a reasonable, stated mapping, not an exact
# string match assumed silently.
RESTRUCTURE_M1_LINEUP_STATUS = {
    "Marketing": "Available now",
    "Sales": "Next",
    "Operations": "Planned",
}

# ---------------------------------------------------------------------------
# Cross-surface count fixtures: Addendum 2, found via web search this round
# while chasing the "Reese" vs. "ReStructure AI" naming question. All four
# counts below come from a web-search-generated summary, not an
# independently fetched copy of the newsletter pages themselves (WebFetch
# also failed with `getaddrinfo ENOTFOUND re-structure.ai` this round,
# confirming the domain is unreachable from any angle this sandbox has
# tried) -- used here as "what a source reports," the same discipline this
# project already applies to the Product Hunt/Malt figures in the
# SARA/S.C.A.L.A. round, not claimed as independently re-verified primary
# text.
#
# Two genuinely clean same-claim comparisons surfaced, each with no
# cross-reference between the disagreeing surfaces:
#
# (a) "How many agents does Reese Marketing have?" -- the m1 product page
#     says 36; a ReStructure newsletter post, "Meet Reese Marketing: The AI
#     Marketing System That Runs on Four Agents," says 4.
# (b) "How many agents run the whole company?" -- the original gate
#     round's secondary article says 41 (across six visible, "nine"
#     claimed departments); a different ReStructure newsletter post, "How
#     137 AI Agents Run an Entire Company," says 137 (across a seven-
#     department blueprint: Sales, deals, marketing, operations,
#     intelligence, customer, back office -- a different department list
#     from the original six).
# Plain (surface, count, evidence) tuples -- the test file wraps these
# in SurfaceClaim itself, keeping this fixtures module free of any
# import from the module under test (matching this file's existing
# convention: every other fixture here is plain data, never a
# constructed dataclass instance).
RESTRUCTURE_REESE_MARKETING_AGENT_COUNT_CLAIMS = (
    (
        "re-structure.ai/capabilities/m1 product page",
        36,
        "'Reese M1 . Marketing -- Available now -- 36 agents across "
        "research, content, creative, distribution, email, and analytics'",
    ),
    (
        "re-structure.ai newsletter, 'Meet Reese Marketing: The AI "
        "Marketing System That Runs on Four Agents'",
        4,
        "web-search summary: an AI marketing system with four agents "
        "inside, the fourth ('Reese Director') running the team",
    ),
)

RESTRUCTURE_COMPANY_WIDE_AGENT_COUNT_CLAIMS = (
    (
        "restructure-ai-gate source article (the original secondary "
        "article's own diagram)",
        41,
        "article.txt's own headline: '41 agents, nine departments' "
        "(six department boxes read directly off the diagram; nine "
        "claimed, unconfirmed due to a screenshot cutoff)",
    ),
    (
        "re-structure.ai newsletter, 'How 137 AI Agents Run an Entire "
        "Company'",
        137,
        "web-search summary: an illustrative blueprint of 137 AI agents "
        "across seven departments (Sales, deals, marketing, operations, "
        "intelligence, customer, back office) -- a different department "
        "list from the original six",
    ),
)

# Roadmap-diff fixtures: this round's real m1 snapshot as "older", with a
# synthetic "newer" snapshot (no second real paste exists yet) built to
# exercise all three change kinds at once for the discrimination test.
RESTRUCTURE_M1_LINEUP_LATER_SNAPSHOT_SYNTHETIC = {
    "Marketing": "Available now",  # unchanged
    "Sales": "Available now",  # status changed (Next -> Available now)
    # "Operations" dropped entirely -- disappeared
    "Finance": "Planned",  # appeared for the first time
}
