# Analysis: "AI Engineer vs AI Forward Deployed Engineer (FDE): Roles,
Responsibilities, Skills, and Career Opportunities" (Vijayasekhar
Deepak, read.vijayasekhardeepak.com, Dec 1 2026)

A different kind of piece from this author than the "Week N: 5
Open-Source GitHub Repositories" survey series this project has
analyzed eight times running (19/20 through 27) -- this one is a
long-form career/role-comparison article, not a repo roundup. No code
and no repos to clone; the checkable surface is the article's own
claims about real company roles, plus one structural property of the
source as pasted.

## Measured first: the pasted text has real content gaps

Before reading for meaning, the source itself needed checking as
received. Several sections of the pasted article reference structured
content that isn't actually present in the text that came through:

- Section 4's "Key differences" comparison table -- the prose frames it
  ("these responsibilities overlap... the difference is the primary
  ownership of the work") but no table rows appear anywhere between
  the heading and the next section.
- Section 5's two named subheadings, "Skills for an AI Engineer" and
  "Skills for an AI FDE" -- both headings are present with zero list
  content under either before the prose resumes ("An AI FDE needs most
  of the above skills, along with additional capabilities").
- Section 8, Phase 4's "Try building these projects:" line -- followed
  immediately by the Phase 5 heading, with no numbered project list in
  between.

This is consistent with markdown tables and bullet/numbered lists
failing to survive conversion to plain text during the paste -- a
property of **the text as received in this conversation**, not a
claim about what the real, published newsletter article actually
contains. The real article almost certainly has this content; it just
didn't arrive here. Worth stating plainly rather than silently working
around it, since it means this round can't verify or critique whatever
specific skills/project names the real table and lists actually name --
only the surrounding prose that did come through.

## The three external role claims: all three check out closely

The article's own illustrative banking-assistant project walkthrough is
explicitly self-flagged ("This banking scenario is an illustrative
project walkthrough, not a claim about a specific customer
deployment") -- a disclosed hedge, nothing to fact-check there. The
three checkable claims are the article's descriptions of how OpenAI,
Anthropic, and Palantir actually define their own Forward Deployed
Engineer roles.

**OpenAI** -- confirmed against the real San Francisco FDE posting
(`openai.com/careers/forward-deployed-engineer-(fde)-sf-san-francisco/`).
Its real scope covers "discovery, technical scoping, system design,
build, and production rollout," with success tied to "production
adoption, measurable workflow impact, and eval-driven feedback" --
matching the article's framing closely. Additional real detail the
article doesn't mention: travel up to 50% required, pay $162K-$280K
plus equity, and several sibling postings (an AI Infra variant at
$185K-$300K+equity, a non-travel Platform Engineer variant, a
delivery-focused Technical Deployment Lead, a separate 7+-years
Forward Deployed Software Engineer) -- real detail that rounds out
rather than contradicts the article.

**Anthropic** -- confirmed against real Greenhouse/careers postings.
One states plainly that FDEs "Deliver technical artifacts for
customers like MCP servers, sub-agents, and agent skills that will be
used in production workflows," sitting within the "Applied AI team"
and working "directly with strategic enterprise customers," with
"white glove deployment support for Anthropic products in enterprise
environments" -- a near-verbatim match to the article's description. A
senior-leadership posting adds "repeatable delivery methodologies for
MCP server development, Claude Code SDLC integration, custom agent
development, and API product acceleration." Compensation found up to
$280k-$400k for one SF-area listing; requirements commonly ask for 4+
years in a technical customer-facing role and production LLM
experience.

**Palantir** -- confirmed against real Palantir job postings
(`jobs.lever.co/palantir/...`). Palantir's own language is close to a
direct match for the article's claim: "embedding talented engineers
directly with our customers to tackle their most pressing challenges
head-on," with supply-chain forecasting and a sample problem ("How can
we analyze and adapt a global supply chain to deliver critical parts
on time?") both named explicitly in the real postings -- the article's
"including supply chain and infrastructure challenges" phrasing lines
up precisely. Additional real detail: FDEs "Build custom applications,
LLM workflows, and production solutions engineered for a specific
customer's reality," own stakeholder relationships "from frontline
users to executives," a Warp Speed internship variant describes work
"from the factory floor to the board room," travel up to 25% for that
internship posting, and a separate Forward Deployed Enablement
Engineer role (Customer Success-focused, 24/7 on-call) sits alongside
the core FDE role. All of this is Palantir's own self-description, not
independently reviewed by a third party -- stated as such rather than
treated as a neutral external verification.

All three of the article's specific company-role claims check out
closely against real, current hiring material -- the cleanest
verification result in this run, in the same vein as the Week 25
newsletter round, which was the first in that series to turn up zero
new discrepancies.

## Checked `/builds/` first -- no build this round

This project already has three real skills/maturity-rubric scorers in
roughly this space: `/builds/agent-readiness-scorecard/` (scores a
repo against observable AI-agent-maturity signals),
`/builds/ten-k-website-grader/` (scores a rendered page against an
8-pillar checklist), and `/builds/ds-2027-skills-scorecard/` (scores a
repo against six checkable data-science-skill categories). A naive
"score a project against an AI-Engineer-vs-AI-FDE skills checklist"
would be a fourth instance of the same pattern, and -- critically --
the article's own two skills lists (the one genuinely novel, specific
content this piece could have supplied for such a scorecard) are
exactly the content missing from the pasted text per the finding
above, so there's no real, source-grounded rubric to build from even
if a fourth scorer were otherwise warranted.

Nothing else in the article is narrow or mechanical enough to extract:
the career-ladder diagram is explicitly hedged ("one possible path, not
a mandatory career ladder"), the banking walkthrough is explicitly
illustrative rather than a real deployment to audit, and the three
external role claims all came back confirmed rather than surfacing a
discrepancy, trap, or internal contradiction worth operationalizing as
a check. Same call as the Week 19/20, Week 21, and Week 24 rounds of
the companion survey series: a genuinely clean verification result with
no narrow, sandbox-testable mechanism underneath it is not itself a
reason to build something.

## Deliberately not built

- A fourth skills-rubric scorecard -- would duplicate
  `agent-readiness-scorecard`/`ten-k-website-grader`/
  `ds-2027-skills-scorecard`, and the one piece of content specific
  enough to build a rubric from (the article's own two skills lists)
  didn't survive the paste.
- A checker for whether an "illustrative, not a real deployment" label
  is honored by the surrounding copy -- the article's own hedge here is
  already explicit and unambiguous; there's no live discrepancy to
  catch, unlike `pitch-cost-disclosure-check`'s real, found
  undisclosed-cost case.
- Re-fetching the real published article directly to recover the
  missing table/list content -- the publication's own domain
  (`read.vijayasekhardeepak.com`) was not tried this round since the
  gap is in the pasted text, not a live-fetch question; left as a real,
  honest limitation rather than guessed around.
