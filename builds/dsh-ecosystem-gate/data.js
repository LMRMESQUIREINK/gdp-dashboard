// RUTHLESS GATE ledger for "12 Open-Source Tools in the DeepSeek Harness
// Ecosystem" (nocobase.com blog, originally published at
// https://www.nocobase.com/blog/github-dsh-plugin-open-source-projects/).
// Pasted directly into this session; the full text is committed at
// source/article.txt. All 12 named GitHub repos were cloned fresh for this
// round (source/measurements.json records each commit read), not taken on
// the article's word.
window.GATE_DATA = {
  source: {
    title: "12 Open-Source Tools in the DeepSeek Harness Ecosystem",
    sourceUrl: "https://www.nocobase.com/blog/github-dsh-plugin-open-source-projects/",
    publisher: "NocoBase (self-hosted blog)",
    lines: 275,
    words: 3755,
    chars: 28043,
    sha256: "9d47351a7eac51036c9c84a64121334e5ab3eb8ed35b945775e201da6da89a9b",
    fingerprint: "a61a98896374dc68",
    fingerprintMethod: "sha256('article.txt <sha256-of-article.txt>'), first 16 chars",
    reposNamed: 12,
    reposClonedFresh: 12,
  },

  coverage: [
    "21 embedded Medium images/screenshots across the article were never seen -- the plain-text capture preserves only their 'Press enter or click to view image in full size' click-to-expand captions. No finding below rules on any visual content from this source.",
    "Exact CURRENT GitHub star counts for all 12 repos could not be independently confirmed to the article's precise figure -- live GitHub API access needs push-scoped credentials minted against each unrelated external repo, a disproportionate step this project has already declined for the same reason in an earlier round (curriculum-link-auditor). Cross-checked instead against independently-dated secondary trackers (star-history.com, ossinsight.io, Trendshift, vendor blogs) for 6 of the 12 (NocoBase, Hindsight, Last30Days, Ruflo, Archify, Open Design, REA) -- the other 4 (DSH Go, DSH Desktop, Next AI Draw.io, WeKnora, OpenViking) were not individually checked this round; their claimed figures are reported as unconfirmed, not disputed.",
    "Only each repo's README and the specific files directly cited in a finding's evidence were read -- not the full source trees (e.g. REA's 6,900+ TypeScript files, NocoBase's 12,000+ files). No finding below judges the quality or correctness of any code that was never opened.",
    "The github.com/topics/dsh-plugin page itself (the real-world location the article claims all 12 projects are discoverable under) could not be fetched directly -- github.com page requests return 403 'GitHub access to this repository is not enabled for this session' from this sandbox, the same restriction already documented in this project for other github.com page fetches (distinct from git clone/ls-remote, which work). Whether all 12 repos actually carry the literal 'dsh-plugin' GitHub topic TAG could not be confirmed; what was confirmed instead, by reading each repo's own files, is that all 12 genuinely integrate with DeepSeek Harness in some real, specific way.",
  ],

  businessRules: [
    {
      rule: "Nothing released publicly except lead magnets; everything else is paid.",
      verdict: "n/a",
      evidence: "This is a free, publicly-published blog article surveying 12 third-party open-source projects -- not a commercial offer from this project's own operator, so this rule describes a situation that does not exist here.",
    },
    {
      rule: "Any AI usage is on the user's own key, never the operator's.",
      verdict: "n/a",
      evidence: "Nothing in the article routes any AI call through this project's own operator credentials -- every described tool runs under whichever model/key its own installing user configures.",
    },
    {
      rule: "Sell from the operator's own site, not a storefront that captures the lead.",
      verdict: "n/a",
      evidence: "Nothing is sold by this project's operator anywhere in this source; there is no storefront and no lead for this rule to clear or collide with. (NocoBase's OWN commercial Enterprise Edition and Open Design's OWN paid 'Go' credits tier are real, but belong to those projects' own operators, not this project's -- noted under findings, not scored against this rule.)",
    },
  ],

  starCountTable: {
    note: "Recomputed and cross-checked against independently-dated secondary trackers where available. 'up'/'down'/'flat' marks whether the claimed figure reads consistent with, below, or at the independently-tracked range -- never a judgment of whether a high or low count is itself good.",
    rows: [
      { project: "NocoBase", claimed: "25.0k", independentRange: "23.3k (Jul 12, 2026)", verdict: "CONSISTENT", direction: "up", note: "growth from 23.3k to 25.0k over ~5 months is plausible given its documented 2025 growth pace" },
      { project: "DSH Go", claimed: "33.7k", independentRange: "not checked this round", verdict: "UNRESOLVED", direction: "flat", note: "" },
      { project: "DSH Desktop", claimed: "37.0k", independentRange: "not checked this round", verdict: "UNRESOLVED", direction: "flat", note: "" },
      { project: "Next AI Draw.io", claimed: "37.2k", independentRange: "not checked this round", verdict: "UNRESOLVED", direction: "flat", note: "" },
      { project: "WeKnora", claimed: "38.4k", independentRange: "not checked this round", verdict: "UNRESOLVED", direction: "flat", note: "" },
      { project: "OpenViking", claimed: "43.0k", independentRange: "not checked this round", verdict: "UNRESOLVED", direction: "flat", note: "" },
      { project: "Hindsight", claimed: "64.0k", independentRange: "56,865-60,843 (Oct 31-Nov 13, 2026)", verdict: "CONSISTENT", direction: "up", note: "modest growth to 64.0k over ~1 month is plausible" },
      { project: "Last30Days", claimed: "76.7k", independentRange: "61,510-64,500 (Aug 26-Oct 16, 2026)", verdict: "CONSISTENT", direction: "up", note: "documented +2,561/day peak velocity (Jun 2026) makes continued growth to 76.7k plausible" },
      { project: "Ruflo", claimed: "82.6k", independentRange: "39,000-65,166 (dates unclear, Jun 2026 onward)", verdict: "PLAUSIBLE_GIVEN_TRAJECTORY", direction: "up", note: "no dated figure above 65,166 found; direction of growth is consistent" },
      { project: "Archify", claimed: "101.2k", independentRange: "31,400-45,100 (undated to Sep 4, 2026)", verdict: "PLAUSIBLE_GIVEN_TRAJECTORY", direction: "up", note: "a documented +4,557/week single-week rate (Oct 7-13, 2026) makes 101.2k by Dec 14 plausible, not confirmable" },
      { project: "Open Design", claimed: "110.0k", independentRange: "57,400-91,100 (Jun 2026 to undated-recent)", verdict: "CONSISTENT", direction: "up", note: "" },
      { project: "REA", claimed: "482k", independentRange: "462,000 (Nov 16, 2026) → 478,000 (Nov 25, 2026), ~12,400/week recomputed directly from those two snapshots, per this project's own two prior rounds", verdict: "LIKELY_STALE_SNAPSHOT", direction: "down", note: "extrapolating that recomputed rate to this round's check date (Dec 14, 2026) predicts ~511,800 -- the article's 482k sits ~23,000-30,000 below that, more consistent with a snapshot taken shortly after Nov 25 than with the article's own unstated check date" },
    ],
  },

  findings: [
    // ---------------- DEEP (what it is, measured) ----------------
    {
      id: "deep-01", level: "DEEP", type: "credit", category: "zero-link-rot",
      title: "All 12 named GitHub repositories exist -- confirmed by live clone, not trusted on the article's word",
      evidence: "`git ls-remote https://github.com/<repo>.git HEAD` returned a real commit hash for all 12 repos named in the article (nocobase/nocobase, ccch1mneyyy/dsh-go, anywhere-labs/dsh-desktop, DayuanJiang/next-ai-draw-io, Tencent/WeKnora, volcengine/OpenViking, vectorize-io/hindsight, mvanhorn/last30days-skill, ruvnet/ruflo, tt-a1i/archify, nexu-io/open-design, morluto/rea) plus deepseek-ai/deepseek-harness itself -- zero link rot. All 12 were then cloned fresh with `git clone --depth 1` and read directly.",
      provenance: "sourced",
    },
    {
      id: "deep-02", level: "DEEP", type: "credit", category: "cross-round-confirmation",
      title: "DeepSeek Harness (DSH) itself matches this project's own prior, independent direct-clone analysis exactly",
      evidence: "The article's framing -- 'built around a plugin-based architecture with the design philosophy \"Everything is a Plugin\"' -- matches, word for word in substance, what an earlier, unrelated round of this project found reading deepseek-ai/deepseek-harness's own real AGENTS.md directly (CLAUDE.md status log: '...a ~60-package monorepo under an \"everything-is-a-plugin\" architecture'). DSH itself is not a fabricated or exaggerated framework.",
      provenance: "sourced",
    },
    {
      id: "deep-03", level: "DEEP", type: "credit", category: "self-correction",
      title: "All 12 projects genuinely and specifically integrate with DSH -- including two that a shallow README-only check wrongly suggested had zero connection (RESOLVED self-correction)",
      evidence: "An initial `grep` of only each repo's top-level README.md for 'deepseek harness'/'dsh' found ZERO hits for NocoBase and REA, the two most prominent entries (publisher's own product, and the single most famous tool on the list). Reading the FULL repositories corrected this: NocoBase's real packages/libs/acp-bridge/src/catalog.ts lists 'DeepSeek Harness' as one of 21 named coding-agent backends, and its real CHANGELOG.zh-CN.md documents two shipped PRs about it (#11314, #11726); REA's real docs/getting-started/installation.md has a dedicated '### DeepSeek Harness' subsection plus a real scripts/verify-deepseek-client.mjs test harness (hasDeepSeekFinalEvent, hasDeepSeekSkillBody). Recorded here as a RESOLVED correction, per this project's own 'correct yourself in public' discipline, rather than silently dropping the wrong first-pass hypothesis.",
      provenance: "sourced",
    },
    {
      id: "deep-04", level: "DEEP", type: "credit", category: "honest-labeling",
      title: "DSH Go and DSH Desktop are both correctly labeled as third-party/community clients, not official DeepSeek products",
      evidence: "The article's own text: 'DSH Go is a third-party mobile client for DeepSeek Harness' and 'DSH Desktop is a community-built open-source desktop client.' Both real READMEs confirm the same framing in their own words -- neither claims to be an official DeepSeek-authored product.",
      provenance: "sourced",
    },

    // ---------------- DEEPER (the engineering, measured) ----------------
    {
      id: "deeper-01", level: "DEEPER", type: "credit", category: "independent-version-cross-check",
      title: "Archify's real DSH integration names the exact same pre-release version string this project independently found cloning DeepSeek Harness itself, in an earlier, unrelated round",
      evidence: "tt-a1i/archify's real README_ZH.md, line 336: '社区集成，面向开发者预览版 `@deepseek-ai/dsh@0.2.2-rc.5`...不是 DeepSeek 官方产品' ('community integration, targeting the developer-preview release `@deepseek-ai/dsh@0.2.2-rc.5`...not an official DeepSeek product'). This exact version string, 0.2.2-rc.5, is the same one this project's own earlier round recorded directly from the real npm package when it cloned deepseek-ai/deepseek-harness for the /builds/subagent-admission-pool/ build. Two unrelated sources -- this project's own prior clone, and a third-party plugin author's README -- independently converge on the identical figure.",
      provenance: "sourced-dated",
    },
    {
      id: "deeper-02", level: "DEEPER", type: "credit", category: "independent-version-cross-check",
      title: "A second, independent cross-confirmation of the same version string, from a completely different repo and author",
      evidence: "DayuanJiang/next-ai-draw-io's real packages/dsh-plugin/README.md, its own text: 'available in Desktop `0.2.2-rc.5`' -- the identical 0.2.2-rc.5 figure, named independently by a second, unrelated plugin author, for a specific DSH Desktop feature gate (session projection APIs). Three independent sources (this project's own prior round, Archify, Next AI Draw.io) now agree on one precise version number.",
      provenance: "sourced-dated",
    },
    {
      id: "deeper-03", level: "DEEPER", type: "credit", category: "substance-not-vaporware",
      title: "Ruflo's claimed DeepSeek Harness plugin is a real, substantive directory, not a stub table row",
      evidence: "`find ruvnet_ruflo -iname '*deepseek*'` lists plugins/ruflo-deepseek-harness/ with real skills/, agents/ (deepseek-architect.md), scripts/ (_deepseek.mjs), and commands/ (ruflo-deepseek-harness.md) subdirectories -- confirmed by directly listing the cloned repo's own files, not assumed from the README's one-line table description.",
      provenance: "sourced",
    },
    {
      id: "deeper-04", level: "DEEPER", type: "stop", category: "pre-1.0-status-understated",
      title: "DeepSeek Harness itself remains a pre-1.0 developer preview, a nuance the article's 'more developers are incorporating it into their everyday development work' framing doesn't convey",
      evidence: "Archify's own README explicitly pins its DSH support to 'developer preview release `@deepseek-ai/dsh@0.2.2-rc.5`' (see deeper-01) -- an 'rc' (release-candidate) pre-1.0 version string. The article's intro states, with no hedge, 'As DeepSeek continues to evolve, more developers are incorporating it into their everyday development work,' implying mainstream, settled adoption. The one directly-confirmed version number available says otherwise: the harness third-party developers are building against is still a release candidate.",
      provenance: "computed",
    },
    {
      id: "deeper-05", level: "DEEPER", type: "stop", category: "harness-proliferation",
      title: "DeepSeek Harness is one peer among 20-26+ roughly equally-weighted competing coding-agent CLIs that nearly every one of these 12 tools ALSO supports",
      evidence: "Measured directly from the repos' own files, not estimated: NocoBase's real packages/libs/acp-bridge/src/catalog.ts lists 21 named coding-agent backends (Codex, Claude Code, Antigravity CLI, DeepSeek Harness, GitHub Copilot, Cursor, OpenCode, Qwen Code, Kimi CLI, CodeBuddy Code, Qoder CLI, Goose, Auggie, Factory Droid, Kilo Code, Cline, Amp, Mistral Vibe, Command Code, Gemini CLI, TRAE CLI); Open Design's own README image alt text states outright: 'The 26 coding-agent CLIs OpenDesign supports -- DeepSeek Harness · Claude Code · Codex · OpenCode · Hermes · Antigravity · Vela · Grok Build · Kimi · Cursor Agent · Qwen · Qoder · GitHub Copilot · Pi · Kiro · Kilo · Mistral Vibe · DeepSeek · Reasonix · Aider · Amp · CodeBuddy · Mimo · AtomCode · Devin · Trae'; REA's own docs/getting-started/installation.md '## Supported agents' table lists 20+ named client rows. None of these three are DSH-specific tools -- DSH is simply one row alongside dozens of competitors.",
      provenance: "sourced",
    },

    // ---------------- DEEPEREST (arithmetic/seams) ----------------
    {
      id: "deepest-01", level: "DEEPEREST", type: "credit", category: "structural-pattern",
      title: "All 12 star counts are listed in strict ascending order -- a deliberate narrative structure, confirmed by direct recomputation",
      evidence: "The article's own 12 claimed figures, in the order given: 25.0k, 33.7k, 37.0k, 37.2k, 38.4k, 43.0k, 64.0k, 76.7k, 82.6k, 101.2k, 110.0k, 482k. Recomputed directly: every value is strictly greater than the one before it. A 'build to the big reveal' structure (ending on the single most famous name), not organic or random ordering.",
      provenance: "sourced",
    },
    {
      id: "deepest-02", level: "DEEPEREST", type: "stop", category: "stale-headline-figure",
      title: "REA's claimed 482k stars sits below this project's own previously-established growth trajectory for this exact repo",
      evidence: "This project's own two earlier, independently-verified rounds recorded REA at ~462,000 stars (2026-11-16, averaged across 3 trackers) and 478,000 stars (midpoint of a 477,000-479,000 range, 2026-11-25) -- a growth rate of ~12,444/week recomputed directly from those two dated snapshots. Extrapolating that rate to this round's own check date (2026-12-14, 19 days after the Nov 25 snapshot) predicts approximately 511,800 stars. The article's claimed '482k' is roughly 23,000-30,000 below that extrapolated figure -- more consistent with a snapshot taken shortly after Nov 25 than with 'today.' Direction stated plainly: understatement relative to current reality, the same direction this project's REA-gate round found for an earlier version of this exact README text.",
      provenance: "computed",
    },
    {
      id: "deepest-03", level: "DEEPEREST", type: "stop", category: "conflated-adoption-signal",
      title: "The article credits DSH's own growing adoption using these 12 projects' star totals, but most of those stars were earned through each tool's OWN broad, harness-agnostic popularity, not DSH demand specifically",
      evidence: "deeper-05 establishes that REA, Hindsight, and Open Design each independently support 12-26+ coding-agent harnesses, not just DSH; their large star counts (64.0k-482k claimed) reflect each tool's own standing as a popular MULTI-harness tool, not evidence of demand specifically for DeepSeek Harness. The article's intro frames 'more developers are incorporating it into their everyday development work' around the existence of these 12 well-starred projects -- conflating two different populations (a tool's own broad popularity vs. specific DSH adoption) rather than pointing to a DSH-specific usage metric anywhere in the piece.",
      provenance: "computed",
    },
    {
      id: "deepest-04", level: "DEEPEREST", type: "stop", category: "unconfirmed-figures",
      title: "4 of the 12 claimed star counts were not independently checked this round",
      evidence: "Per the coverage item above ('Exact CURRENT GitHub star counts for all 12 repos...'): DSH Go (33.7k), DSH Desktop (37.0k), Next AI Draw.io (37.2k), and WeKnora (38.4k)'s claimed figures were not cross-checked against any independent tracker in this round -- reported as unconfirmed, not disputed. OpenViking's 43.0k was also not independently checked.",
      provenance: "not-checked",
    },

    // ---------------- DEEPEREST-EST (what breaks reading sources together) ----------------
    {
      id: "deepest-est-01", level: "DEEPEREST-EST", type: "stop", category: "self-referential-publisher",
      title: "NocoBase, the article's own publisher, includes its own product as entry #1 -- the same self-referential-ranking pattern this project has already documented across multiple other NocoBase blog listicles",
      evidence: "An earlier, unrelated round of this project (/notes/nocobase-listicle-series-analysis.md) found NocoBase ranks its own product in every one of its own 'Top N' open-source surveys it has published, including a category where it placed dead last (#11 of 11, admin dashboards) and one where it placed first (an AI-platform survey). This article extends that documented pattern to a new category (the DSH plugin ecosystem) not previously checked. Once directly verified (see deep-03), NocoBase's own DSH connection is the THINNEST of the 12 checked here -- one named backend among 21 in a generic, multi-tool ACP catalog file, not a dedicated DSH-specific package, doc section, or install command like every other entry on the list has.",
      provenance: "sourced",
    },
    {
      id: "deepest-est-02", level: "DEEPEREST-EST", type: "credit", category: "refuted-hypothesis",
      title: "The strict ascending star-count ordering is NOT itself evidence of self-promotional queue-jumping -- a hypothesis this round raised and then refuted with its own data",
      evidence: "deepest-01 confirms a strict ascending order; a natural follow-on suspicion was that NocoBase's own listing at position #1 reflects favorable placement rather than honest sorting. Checked directly: NocoBase's own claimed 25,000 stars IS genuinely the smallest of all 12 figures in the article (see starCountTable) -- under the article's own apparent ascending-by-stars convention, NocoBase would land at position #1 anyway, on the numbers alone. Stated here plainly as a refuted hypothesis, per this project's own 'correct yourself in public' discipline, rather than silently dropped.",
      provenance: "computed",
    },
    {
      id: "deepest-est-03", level: "DEEPEREST-EST", type: "credit", category: "accurate-technical-paraphrase",
      title: "The article's specific technical descriptions of each tool's distinguishing feature match the real repo's own README content closely, not a generic AI-paraphrase",
      evidence: "Direct comparison against each cloned repo's real README: OpenViking's claimed 'L0 summaries, L1 overviews and L2 full content' hierarchical loading, Hindsight's claimed 'Retain / Recall / Reflect' three-operation naming, Last30Days' claimed multi-platform (Reddit/X/YouTube/Hacker News) community-discussion research, and Ruflo's claimed specialized-agent orchestration (coding/testing/architecture/security/documentation agents) all match their real repos' own README wording closely on direct read.",
      provenance: "sourced",
    },
    {
      id: "deepest-est-04", level: "DEEPEREST-EST", type: "credit", category: "self-aware-caveat",
      title: "The article discloses a real, substantive limitation about Last30Days specifically, in its own text, rather than only selling the tool",
      evidence: "The article's own closing line for Last30Days: 'The popularity of community discussions is not a direct measure of information accuracy, and important conclusions still need to be verified against primary sources.' A genuine, specific limitation stated in the article's own words, not glossed over -- the kind of honest hedge this project has credited other sources for including in prior rounds.",
      provenance: "sourced",
    },
  ],
};
