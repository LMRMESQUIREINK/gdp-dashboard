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
