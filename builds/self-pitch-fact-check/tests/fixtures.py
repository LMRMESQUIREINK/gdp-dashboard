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
