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
