"""
A real, complete, single verdict table for all 12 roles of "12 GitHub
Skills That Turn Claude Code Into an Entire Company" -- the "2-3 weeks"
suggested next-move from this build's own README, closing the gap the
original round left open (8 hand-researched rows out of 12).

The original round's README explains why this uses web search rather
than live `gh api` star-count lookups: minting push-capable GitHub
credentials to 12 unrelated external repos just to read their star
counts is disproportionate to the task, and this session's GitHub
access is scoped to one repo anyway (lmrmesquireink/gdp-dashboard) --
the same call this project's own `curriculum-link-auditor` round made
for the identical reason. Web search is the substitute this whole
project has used throughout for every "needs a live GitHub API"
situation, and that's what completes the remaining 4 rows here
(Sales team / Support desk / Legal desk / Company brain).

Run with: python3 build_full_verdict_table.py
"""

from __future__ import annotations

from label_referent_resolver import (
    Candidate,
    resolve_label_referent,
    find_cross_label_overlaps,
)

# ---------------------------------------------------------------------
# The infographic's own 12 rows, read directly off the screenshot (see
# /notes/github-skills-entire-company-analysis.md). "claimed" is None
# for the three "Anthropic plugin / OFFICIAL" rows, which carry a tag
# instead of a star-count figure.
# ---------------------------------------------------------------------

ROLES: list[tuple[str, int | None, list[Candidate]]] = [
    # --- The 8 rows already researched in the original round ---
    (
        "Co-founder",
        144_000,
        [Candidate("garrytan/gstack", 142_958, note="GitRanks, Dec 14 2026")],
    ),
    (
        "Product manager",
        29_000,
        [
            Candidate("product-on-purpose/pm-skills", note="68 skills, Apache 2.0"),
            Candidate("aroyburman-codes/pm-skills", note="17 frameworks"),
            Candidate("pratikshadake/claude-product-management-skills"),
            Candidate("Mehdibargach/claude-code-pm-skills", note="20 skills"),
            Candidate("Digidai/product-manager-skills"),
            Candidate(
                "rampstackco/claude-skills-pm",
                note="a PM-focused 12-skill curated subset of claude-skills",
                subset_of="alirezarezvani/claude-skills",
            ),
            Candidate("aminerhanemi/pm-skills"),
        ],
    ),
    (
        "Designer",
        104_000,
        [Candidate("nextlevelbuilder/ui-ux-pro-max-skill", 163_486, note="dated Dec 14 2026")],
    ),
    (
        "Design director",
        126_000,
        [Candidate("pbakaus/impeccable", 126_300)],
    ),
    (
        "Marketing team",
        66_000,
        [Candidate("coreyhaines31/marketingskills", 67_017)],
    ),
    (
        "SEO agency",
        36_000,
        [
            Candidate("davidamom/claude-seo"),
            Candidate("rudycelekli/claude-seo"),
            Candidate("dajiaohuang/claude-seo"),
            Candidate("AgriciDaniel/claude-seo"),
            Candidate("arnoldwender/claude-seo"),
            Candidate("threadali/claude-seo-agency"),
            Candidate("seranking/seo-skills"),
            Candidate("Bhanunamikaze/Agentic-SEO-Skill"),
        ],
    ),
    (
        "Executive assistant",
        33_000,
        [
            Candidate("googleworkspace/cli", 32_894, note="official, near-exact match"),
            Candidate(
                "google-workspace-cli (sub-skill folder)",
                note="a sub-skill folder inside alirezarezvani/claude-skills, not a separate repo",
                same_entity_as="alirezarezvani/claude-skills",
            ),
            Candidate("andmarios/google-workspace-skill", 13, note="genuinely unrelated, tiny"),
        ],
    ),
    (
        "The C-suite",
        31_000,
        [Candidate("alirezarezvani/claude-skills", None)],
    ),
    # --- The 4 rows this round researched for the first time ---
    (
        "Sales team",
        None,  # "Anthropic plugin / OFFICIAL" -- no numeric claim given
        [
            Candidate(
                "anthropics/knowledge-work-plugins",
                37_624,
                note="OSS Charts, dated Dec 5 2026 -- sales/ is one of 11 real plugin dirs",
            )
        ],
    ),
    (
        "Support desk",
        None,
        [
            Candidate(
                "anthropics/knowledge-work-plugins",
                37_624,
                note="same repo as Sales team -- customer-support/ is a separate plugin dir",
            )
        ],
    ),
    (
        "Legal desk",
        None,
        [
            Candidate(
                "anthropics/knowledge-work-plugins",
                37_624,
                note="same repo as Sales team -- legal/ is a separate plugin dir",
            )
        ],
    ),
    (
        "Company brain",
        59_000,
        [
            Candidate("obsidianmd/obsidian-skills", 59_800, note="official org repo, near-exact match"),
            Candidate("conorluddy/ObsidianSkills", 4),
            Candidate("phelps-sg/claude-code-obsidian-skills", 14),
            Candidate("sunnyhasija/obsidian-plugin-skills", 36),
            Candidate("qhuang20/obsidian-skills", 31),
        ],
    ),
]


def build_table() -> tuple[dict, list]:
    resolutions = {}
    for role, claimed, candidates in ROLES:
        resolutions[role] = resolve_label_referent(role, claimed, candidates)
    overlaps = find_cross_label_overlaps(resolutions)
    return resolutions, overlaps


def render(resolutions: dict, overlaps: list) -> str:
    lines = []
    lines.append(f"{'Role':<22} {'Verdict':<26} {'Comparison':<22} Matched project")
    lines.append("-" * 100)
    for role, res in resolutions.items():
        verdict = res.verdict.value
        comparison = res.count_comparison.value if res.count_comparison else "-"
        matched = res.matched_candidate.name if res.matched_candidate else "-"
        lines.append(f"{role:<22} {verdict:<26} {comparison:<22} {matched}")
    lines.append("")
    lines.append(f"Cross-label overlaps found: {len(overlaps)}")
    for f in overlaps:
        lines.append(f"  - [{f.relationship}] {f.label_a!r} <-> {f.label_b!r} via {f.shared_project!r}")
    return "\n".join(lines)


if __name__ == "__main__":
    resolutions, overlaps = build_table()
    print(render(resolutions, overlaps))
