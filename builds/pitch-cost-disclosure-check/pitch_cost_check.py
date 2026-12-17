"""
pitch_cost_check -- generalizes a real finding from this round's analysis
of "Claude Code Just Changed Video Editing Forever" (Sabrina Ramonov,
Medium) against the real linked repo it walks through,
`blotato/contentskills` (see /notes/contentskills-pitch-analysis.md).

The article frames its whole seven-step pipeline as "Unlimited & Free
(except tokens)" -- but step 7 (posting, via Blotato, a separate paid
product the SAME author founded) is gated behind a real paid plan,
stated plainly in the repo's own `skills/post-scheduler/SKILL.md`:
"Prerequisite: MCP access needs a paid Blotato plan and at least one
connected social account." Neither the article NOR the repo's own
top-level README (which makes the same "only tokens... no expensive
credits" claim) ever says so in the text a reader would actually see
before following the walkthrough.

This module checks that one, generalizable thing: given a PITCH text
(marketing copy, a tutorial, a README's own cost-framing) and a SETUP
DOC (the real, authoritative instructions for one named feature), does
the setup doc state a real paid prerequisite for that feature that the
pitch text never discloses when it talks about that same feature?

Deliberately narrow, matching this project's own established discipline
for a mechanism extracted from one source: this does NOT attempt to
automatically discover which "feature" a paid prerequisite is about (no
NLP entity extraction) -- the caller names the feature keyword
explicitly, the same way `assessment.AssessmentRequest` requires a
caller to supply `gate_declined_scopes` rather than having the module
guess. A human (or a calling skill) already knows which product name to
check; inventing automatic entity extraction here would be exactly the
kind of fabricated-intelligence shortcut this project avoids elsewhere
(see `/builds/jev-pattern-router/README.md`'s own stated TF-IDF-vs-real-
semantics gap for the same reasoning applied to a different mechanism).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Sequence

# A real paid-cost signal: a named paid plan, a dollar price, a card
# requirement, or an explicit "optional paid" label -- the four concrete
# phrasings found across this round's own real source material
# (contentskills' README's "Optional paid AI footage through kie.ai,"
# post-scheduler/SKILL.md's "needs a paid Blotato plan").
PAID_SIGNAL_RE = re.compile(
    r"paid\s+\w*\s*plan"
    r"|requires?\s+a\s+paid"
    r"|needs?\s+a\s+paid"
    r"|paid\s+subscription"
    r"|card\s+required"
    r"|\$\d+(?:\.\d+)?\s*/\s*(?:mo|month)"
    r"|starting\s+at\s+\$"
    r"|paid\s+api\s+key"
    r"|optional\s+paid",
    re.IGNORECASE,
)

# A blanket "this is free" claim in the pitch text -- not about any one
# feature, a claim about the WHOLE pipeline's cost. Matches the article's
# own real phrasings ("Unlimited & Free (except tokens)", "the only cost
# is your Claude tokens") and the repo's own README phrasing ("consuming
# only tokens... no expensive credits").
FREE_CLAIM_RE = re.compile(
    r"\bfree\b"
    r"|only\s+cost"
    r"|no\s+cost"
    r"|zero\s+cost"
    r"|only\s+pay"
    r"|no\s+expensive"
    r"|unlimited\s*&?\s*free"
    r"|only\s+tokens"
    r"|consuming\s+only",
    re.IGNORECASE,
)


def _split_units(text: str) -> list[str]:
    """Splits on sentence-ending punctuation AND newlines, not just
    periods -- a real prerequisite sentence in prose ends in a period,
    but a real disclosure line in a markdown project-layout tree (e.g.
    `generate/    Optional paid AI footage through kie.ai`) is its own
    line with no terminating punctuation at all. Splitting on newlines
    too is what makes that second, real shape catchable.

    A period only ends a unit when it's followed by whitespace (or the
    end of the text) -- NOT whenever it merely appears. A first draft
    split on every bare `.`, which silently destroyed any feature
    keyword that itself contains one: `kie.ai` split into `kie` / `ai`
    across the cut, so no resulting unit ever contained the literal
    string `kie.ai` again, and a real, correctly-worded disclosure line
    was invisibly missed. Caught by this module's own first real test
    run against the real `kie.ai` fixture, not by inspection."""
    units = re.split(r"(?<=[.!?])(?=\s|$)|\n+", text)
    return [u.strip() for u in units if u.strip()]


def find_paid_signal_units(doc_text: str, feature_keyword: str) -> list[str]:
    """Units of `doc_text` that mention BOTH `feature_keyword` and a real
    paid-cost signal -- the setup doc's own stated prerequisite, with its
    exact text carried as evidence."""
    return [
        u for u in _split_units(doc_text)
        if feature_keyword.lower() in u.lower() and PAID_SIGNAL_RE.search(u)
    ]


def find_feature_mentions(pitch_text: str, feature_keyword: str) -> list[str]:
    """Every unit of `pitch_text` that mentions `feature_keyword` at
    all -- the full set a human would read before deciding whether the
    cost was disclosed."""
    return [u for u in _split_units(pitch_text) if feature_keyword.lower() in u.lower()]


def find_free_claims(pitch_text: str) -> list[str]:
    """Blanket free-cost claims anywhere in the pitch -- informational
    evidence for how sharp a finding is (claiming the WHOLE thing is
    free makes an undisclosed paid step a stronger contradiction than a
    pitch that never claimed that in the first place)."""
    return [u for u in _split_units(pitch_text) if FREE_CLAIM_RE.search(u)]


VERDICT_NO_PREREQUISITE = "NO_PAID_PREREQUISITE_FOUND"
VERDICT_NOT_MENTIONED = "NOT_MENTIONED_IN_PITCH"
VERDICT_DISCLOSED = "DISCLOSED"
VERDICT_UNDISCLOSED = "UNDISCLOSED"


@dataclass(frozen=True)
class DisclosureCheck:
    feature: str
    verdict: str
    prerequisite_evidence: list[str] = field(default_factory=list)
    pitch_evidence: list[str] = field(default_factory=list)
    free_claims: list[str] = field(default_factory=list)

    @property
    def is_contradiction(self) -> bool:
        """The sharpest case this module exists to catch: the pitch
        makes a blanket free-cost claim SOMEWHERE, and separately never
        discloses this specific feature's real paid prerequisite when
        it talks about that feature at all."""
        return self.verdict == VERDICT_UNDISCLOSED and bool(self.free_claims)


def check_disclosure(pitch_text: str, setup_doc_text: str, feature_keyword: str) -> DisclosureCheck:
    """The one real check this module performs. `feature_keyword` is
    supplied by the caller (e.g. "Blotato", "kie.ai") -- never guessed.

    Four possible verdicts, in the order they're decided:
      1. NO_PAID_PREREQUISITE_FOUND -- the setup doc never states a real
         paid cost for this feature at all. Nothing to check.
      2. NOT_MENTIONED_IN_PITCH -- a real prerequisite exists, but the
         pitch never talks about this feature at all (e.g. an optional
         feature the pitch's own walkthrough never uses). Informational,
         not a finding against the pitch.
      3. DISCLOSED -- the pitch mentions the feature, and at least one
         of those mentions itself carries a paid-cost signal.
      4. UNDISCLOSED -- the pitch mentions the feature (so a reader
         would reasonably expect to be told its real cost), and NONE of
         those mentions discloses it.
    """
    prerequisites = find_paid_signal_units(setup_doc_text, feature_keyword)
    if not prerequisites:
        return DisclosureCheck(feature_keyword, VERDICT_NO_PREREQUISITE)

    pitch_mentions = find_feature_mentions(pitch_text, feature_keyword)
    free_claims = find_free_claims(pitch_text)
    if not pitch_mentions:
        return DisclosureCheck(feature_keyword, VERDICT_NOT_MENTIONED, prerequisites, [], free_claims)

    disclosed_mentions = [m for m in pitch_mentions if PAID_SIGNAL_RE.search(m)]
    if disclosed_mentions:
        return DisclosureCheck(feature_keyword, VERDICT_DISCLOSED, prerequisites, disclosed_mentions, free_claims)

    return DisclosureCheck(feature_keyword, VERDICT_UNDISCLOSED, prerequisites, pitch_mentions, free_claims)


# ---------------------------------------------------------------------------
# 5. Limitation disclosure, and disclosure CONSISTENCY across several named
# tools -- generalizes a real finding from this round's analysis of
# "Build Your Own AI Architecture From Scratch" (blog.vijayasekhardeepak.com).
# The article names six "open-source" components. Three of them -- Mem0,
# Firecrawl, Braintrust -- have a real, documented open-core/proprietary
# split (confirmed against each project's own primary repo, not just the
# article's word): Mem0's own README states its self-hosted server's
# "Advanced Features" are "Teasers" against the paid Cloud Platform's "All
# included," and that benchmark scores reflect "proprietary optimizations
# not available in the open-source SDK"; Firecrawl's own SELF_HOST.md states
# the production-grade Fire-engine scraping backend is excluded from
# self-hosting ("Connect and configure a separate engine such as Fire-engine
# only when you need it"); Braintrust is a managed platform, which the
# article itself discloses. A fourth, Qdrant, has NO such split in its own
# README (the clean control case).
#
# The article's OWN disclosure of these three real limitations is
# inconsistent, with no stated reason: Braintrust gets an EXPLICIT caveat
# naming the actual gap ("not a fully self-hosted open-source replacement...
# evaluate its deployment"); Firecrawl gets a VAGUE hedge that never names
# what's actually withheld ("check the licensing and deployment
# requirements"); Mem0 gets NO caveat at all ("Mem0's open-source
# implementation can be self-hosted, giving developers control over their
# memory infrastructure") -- even though Mem0's own README is just as
# explicit about its split as Braintrust's self-description is.
#
# A single named tool can also have MORE THAN ONE real limitation that gets
# different treatment: Firecrawl's vague hedge happens to be about
# LICENSING/Fire-engine, but the article never mentions a second, more
# safety-relevant limitation at all -- Firecrawl's self-hosted API ships
# with authentication OFF by default (`USE_DB_AUTHENTICATION=false`, "The
# default API is unauthenticated"), stated plainly in the same SELF_HOST.md.
# Checking the same feature against two different limitation sets shows a
# pitch can partially disclose one risk while missing a different one
# entirely.
# ---------------------------------------------------------------------------

# A real, documented open-core/proprietary gap: a feature, dashboard, or
# optimization withheld from the free/self-hosted tier, OR a security-
# relevant default (ships unauthenticated) -- the concrete phrasings found
# across this round's real primary sources (Mem0's "Teasers"/"proprietary
# optimizations", Firecrawl's "Fire-engine"/"unauthenticated").
LIMITATION_SIGNAL_RE = re.compile(
    r"proprietary"
    r"|closed.?source"
    r"|teasers?\b"
    r"|not\s+(?:fully\s+)?(?:included|available)"
    r"|not\s+a\s+(?:fully\s+)?self.?hosted"
    r"|managed\s+(?:service|platform)"
    r"|enterprise.?only"
    r"|platform.?only"
    r"|unauthenticated"
    r"|no\s+auth(?:entication)?\s+by\s+default",
    re.IGNORECASE,
)

# A pitch disclosure that NAMES the actual gap (a reader learns something
# specific from it), versus a generic hedge below that only tells the
# reader to go check elsewhere without saying what they'd find.
SPECIFIC_DISCLOSURE_RE = re.compile(
    r"proprietary"
    r"|closed.?source"
    r"|not\s+a\s+(?:fully\s+)?self.?hosted"
    r"|managed\s+(?:service|platform)"
    r"|platform.?only"
    r"|enterprise.?only"
    r"|evaluate\s+its\s+deployment"
    r"|unauthenticated"
    r"|no\s+auth(?:entication)?\s+by\s+default",
    re.IGNORECASE,
)

GENERIC_HEDGE_RE = re.compile(
    r"check\s+the\s+licensing"
    r"|check\s+licensing"
    r"|review\s+the\s+(?:licensing|deployment)"
    r"|verify\s+(?:the\s+)?licensing"
    r"|licensing\s+and\s+deployment\s+requirements",
    re.IGNORECASE,
)


def _split_paragraphs(text: str) -> list[str]:
    """Blank-line-separated blocks, not individual sentences. A real
    disclosure (or its absence) is usually judged at the level of "did
    this SECTION about the tool say anything," not "does the exact
    sentence naming the tool also carry the hedge" -- real prose often
    discloses a limitation in a trailing sentence that refers back to
    the tool without repeating its name ("Firecrawl also has an
    open-source codebase. However, check the licensing..."), which a
    sentence-level, keyword-co-occurrence check (like check_disclosure's
    own `_split_units`) would miss entirely. Caught by this module's own
    first real test run against the real article text, not by
    inspection: every Firecrawl/Mem0/Braintrust paragraph in the real
    source puts the tool's name and its hedge sentence in the same
    blank-line-separated block, even when they're in different
    sentences."""
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


LIMITATION_NO_LIMITATION_FOUND = "NO_LIMITATION_FOUND"
LIMITATION_NOT_MENTIONED_IN_PITCH = "LIMITATION_NOT_MENTIONED_IN_PITCH"
LIMITATION_DISCLOSED_EXPLICIT = "DISCLOSURE_EXPLICIT"
LIMITATION_DISCLOSED_VAGUE = "DISCLOSURE_VAGUE"
LIMITATION_DISCLOSED_NONE = "DISCLOSURE_NONE"


@dataclass(frozen=True)
class LimitationDisclosureCheck:
    feature: str
    verdict: str
    limitation_evidence: list[str] = field(default_factory=list)
    pitch_evidence: list[str] = field(default_factory=list)


def check_limitation_disclosure(
    pitch_text: str, authoritative_text: str, feature_keyword: str
) -> LimitationDisclosureCheck:
    """Given an authoritative source already understood by the caller to
    be ABOUT `feature_keyword` (the same "caller supplies what it
    already knows" discipline as `check_architecture_claim` -- no
    keyword re-check is done inside `authoritative_text` itself, since
    the caller is expected to pass that product's OWN doc, not a mixed
    fixture covering several products), checks how thoroughly the pitch
    discloses a real, documented open-core/proprietary limitation when
    it talks about that feature at all.

    Five possible verdicts:
      1. NO_LIMITATION_FOUND -- the authoritative source never states a
         real limitation for this feature. Nothing to check.
      2. LIMITATION_NOT_MENTIONED_IN_PITCH -- a real limitation exists,
         but the pitch never talks about this feature at all.
      3. DISCLOSURE_EXPLICIT -- the pitch's paragraph about this feature
         names the actual gap (e.g. "proprietary," "not a fully
         self-hosted... replacement").
      4. DISCLOSURE_VAGUE -- the pitch's paragraph hedges ("check the
         licensing requirements") without ever saying what's actually
         withheld.
      5. DISCLOSURE_NONE -- the pitch's paragraph mentions the feature
         and says nothing at all about the real limitation.
    """
    limitations = [u for u in _split_paragraphs(authoritative_text) if LIMITATION_SIGNAL_RE.search(u)]
    if not limitations:
        return LimitationDisclosureCheck(feature_keyword, LIMITATION_NO_LIMITATION_FOUND)

    pitch_paragraphs = [p for p in _split_paragraphs(pitch_text) if feature_keyword.lower() in p.lower()]
    if not pitch_paragraphs:
        return LimitationDisclosureCheck(feature_keyword, LIMITATION_NOT_MENTIONED_IN_PITCH, limitations, [])

    explicit = [p for p in pitch_paragraphs if SPECIFIC_DISCLOSURE_RE.search(p)]
    if explicit:
        return LimitationDisclosureCheck(feature_keyword, LIMITATION_DISCLOSED_EXPLICIT, limitations, explicit)

    vague = [p for p in pitch_paragraphs if GENERIC_HEDGE_RE.search(p)]
    if vague:
        return LimitationDisclosureCheck(feature_keyword, LIMITATION_DISCLOSED_VAGUE, limitations, vague)

    return LimitationDisclosureCheck(feature_keyword, LIMITATION_DISCLOSED_NONE, limitations, pitch_paragraphs)


def check_disclosure_consistency(
    results: Sequence[LimitationDisclosureCheck],
) -> dict:
    """Among items that DO have a real limitation AND get mentioned in
    the pitch (ignoring NO_LIMITATION_FOUND and
    LIMITATION_NOT_MENTIONED_IN_PITCH, which have nothing to compare),
    flags whether disclosure quality varies across them with no stated
    reason -- the real, well-evidenced finding this round surfaced: the
    SAME article treats three structurally similar open-core gaps three
    different ways (explicit / vague / none).

    Returns a dict with `comparable` (the subset actually compared),
    `levels_seen` (the distinct disclosure levels among them), and
    `inconsistent` (True iff more than one level is present)."""
    comparable = [
        r for r in results
        if r.verdict not in (LIMITATION_NO_LIMITATION_FOUND, LIMITATION_NOT_MENTIONED_IN_PITCH)
    ]
    levels_seen = sorted({r.verdict for r in comparable})
    return {
        "comparable": comparable,
        "levels_seen": levels_seen,
        "inconsistent": len(levels_seen) > 1,
    }
