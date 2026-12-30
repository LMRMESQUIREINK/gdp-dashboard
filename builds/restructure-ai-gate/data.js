// RUTHLESS GATE ledger for "What One AI System That Runs a Whole Business
// Actually Does" (branded "ReStructure AI") -- a pasted article plus one
// embedded architecture-diagram screenshot. No repo, no code, no license --
// pure narrative/architecture-description content, closer in kind to this
// project's "AI System Design"/"Harness Is the Product" rounds than its
// GitHub-repo rounds.
window.GATE_DATA = {
  source: {
    title: "What One AI System That Runs a Whole Business Actually Does",
    brand: "ReStructure AI",
    filename: "article.txt",
    fileSha256: "bdbbc42aa32b31a7411e7bb2ea06cc9b5a24231e409efe76c0af21d17b3215c7",
    diagramFilename: "diagram.jpg",
    diagramSha256: "911ec41cd60c4058d0f7b793991dd3efff8c036c0e38a88a48827dc1e7b84fb7",
    diagramDimensions: "1352x520px (JPEG, parsed directly from the SOF0 header, not assumed)",
    textStats: { lines: 28, words: 639, chars: 3603, tool: "wc -l -w -c" },
    fingerprint: "bb1cab2f747ed3df",
    fingerprintMethod: "sha256 over sorted 'filename sha256' rows for article.txt and diagram.jpg, first 16 chars",
  },

  coverage: [
    "The embedded diagram (1352x520px) was read directly via the Read tool, then cropped into four overlapping quadrants and upscaled 4x with ImageMagick to extract legible box labels -- the raw screenshot's text is too small to read at native resolution. Even upscaled, several small sub-box labels stayed blurry past recovery; only labels that were actually legible after upscaling are quoted below, never guessed from context.",
    "The screenshot itself is a PARTIAL capture: a visible browser-chrome scrollbar/fade at its bottom edge shows the full diagram extends below what was captured. This means the diagram's real full extent (and therefore whether a true ninth and tenth department box exist below the fold) could not be confirmed OR refuted from the image supplied -- treated as a coverage limit, never used to call the '41 agents, nine departments' claim false.",
    "Neither of the two external articles found by web search that share this article's exact '41 agents' headline number (javascript.plainenglish.io's original post, and its dev.to mirror) could be fetched: both hosts returned 'getaddrinfo ENOTFOUND' from this sandbox -- medium.com-family and dev.to are both already-documented blocked-domain classes in this project. Everything reported about their content below comes from WebSearch's own result snippets, not a full read, and is labelled accordingly.",
    "The one related GitHub repository that WAS reachable (github.com/Alessandro114/sara) was cloned and its README.md read in full (220 lines) -- this is the single piece of primary-source evidence in this round beyond the pasted article and image.",
    "No code exists anywhere in the pasted source to run. This round's verification is entirely: direct measurement of the supplied text/image, a live documentation check of Claude Code's own real architecture (Anthropic's own current docs, fetched 2026-12-01), and web search for 'ReStructure AI' and the shared '41 agents' figure.",
    "No pricing page, signup link, or CTA of any kind appears anywhere in the pasted text -- whatever commercial offer (if any) sits behind 'ReStructure AI' was not shown and is not assessed.",
  ],

  businessRules: [
    {
      rule: "Nothing released publicly except lead magnets; everything else is paid.",
      verdict: "n/a",
      evidence: "No pricing, product page, or paywall of any kind appears anywhere in the pasted text -- this excerpt shows no commercial offer at all for this rule to describe.",
    },
    {
      rule: "Any AI usage is on the user's own key, never the operator's.",
      verdict: "n/a",
      evidence: "The article never states whose API keys (Claude's, Jev's/TypeSafe AI's, or any integration's) a real deployed instance would run on -- nothing in this excerpt settles the question either way.",
    },
    {
      rule: "Sell from the operator's own site, not a storefront that captures the lead.",
      verdict: "n/a",
      evidence: "No sale, storefront, or lead-capture mechanism of any kind appears anywhere in the pasted text.",
    },
  ],

  findings: [
    // ---------------- DEEP (what it is, measured) ----------------
    {
      id: "deep-01", level: "DEEP", type: "stop", category: "structural-defect",
      title: "The article's own opening paragraph is verbatim duplicated",
      evidence: "article.txt, lines 3 and 5 (`sha256 bdbbc42a...`): line 3 reads 'Over 200 hours went into building an AI system that runs an entire business. It runs the marketing, the sales, the finance, and the rest of the operation.' -- and line 5 opens with the IDENTICAL sentence, word for word, before continuing into the rest of the intro. Confirmed via `grep -n \"Over 200 hours\" article.txt`, not assumed from a skim. Almost certainly a copy-paste/export artifact (no other paragraph in the piece repeats this way), not a deliberate rhetorical device.",
      provenance: "sourced",
    },
    {
      id: "deep-02", level: "DEEP", type: "stop", category: "unverifiable-brand",
      title: "\"ReStructure AI\" is not independently findable as a real company or product anywhere",
      evidence: "Two targeted web searches (2026-12-01) for '\"ReStructure AI\" business operations agents company' and a second variant naming the exact '41 agents, nine departments' figures turned up zero matches naming this company under this name -- every result was either unrelated (Salesforce's real 'Agentforce Operations,' general AI-ops commentary) or pointed instead to a DIFFERENTLY-branded project sharing only the headline numbers (see deepest-01 below). Source-is-silent: the brand itself could not be corroborated from any source outside the pasted text and its own embedded logo.",
      provenance: "sourced-dated",
    },
    {
      id: "deep-03", level: "DEEP", type: "credit", category: "diagram-shows-real-structure",
      title: "The embedded diagram shows genuine architectural depth, legible once cropped and upscaled",
      evidence: "Reading the diagram directly (cropped quadrants, 4x upscaled): a black '00: Knowledge Layer' panel listing data categories (Leads, Brand, Content, Index, Offer, Customers, Ops, Invoices); a '00: The Brain - Orchestration' box naming three distinct sub-agents -- 'Chief of Staff Agent,' 'Priority Agent,' 'Business Analyst Agent' -- captioned 'Every task starts here. Every morning ends in o[ne]...'; a separate 'Approval Agent' box and 'Watchdog Agent' box; and six distinct, fully-labeled department boxes with their own internal sub-flow diagrams: Marketing, Sales, Customer Success, Operations, Finance, Risk & Legal. This is real, specific structure, not a vague box-and-arrow mockup.",
      provenance: "sourced",
    },
    {
      id: "deep-04", level: "DEEP", type: "credit", category: "diagram-shows-human-checkpoint",
      title: "The diagram gives the 'owner never gets cut out of the loop' claim real structural backing, not just a prose assertion",
      evidence: "A numbered '08: Human Checkpoint' layer, read directly from the diagram's bottom-right region, with four sub-panels: 'You (Approvals),' 'You (Closing Calls),' 'Your Clients,' 'Your Vendors.' This is a literal, diagrammed architectural layer for the human-in-the-loop claim, not merely stated in prose and left unmodeled -- the same kind of concrete evidence this project credited the Blueprint article's stage/confirm/commit write-tier pattern for in an earlier round (/notes/okf-rag-agentic-bundle-analysis.md).",
      provenance: "sourced",
    },

    // ---------------- DEEPER (the engineering, measured) ----------------
    {
      id: "deeper-01", level: "DEEPER", type: "stop", category: "technical-imprecision",
      title: "\"Running the whole thing is Claude Code\" conflates an interactive CLI tool with what a real always-on system would need",
      evidence: "Anthropic's own current documentation (code.claude.com/docs/en/headless.md, fetched 2026-12-01): Claude Code's programmatic mode (`claude -p`) is invoked with a prompt and exits with a status code on completion; background work is awaited only up to a 10-minute idle cap by default. No documented always-on daemon mode exists for Claude Code itself. Anthropic's own separate, dedicated products for persistent, 24/7 agent deployments are the self-hosted Agent SDK (code.claude.com/docs/en/agent-sdk/hosting.md -- 'every running agent is a long-lived process tied to local state,' hosted by the operator, not Anthropic) and the Anthropic-hosted Claude Managed Agents beta (platform.claude.com/docs/en/managed-agents/overview.md -- 'sessions are long-running, resume cleanly after pauses'). The article's 'the chief of staff that never needs a day off' framing names the interactive/headless CLI tool specifically, not either of the two products actually built for this use case.",
      provenance: "sourced-dated",
    },
    {
      id: "deeper-02", level: "DEEPER", type: "credit", category: "real-feature-exists",
      title: "A genuinely closer-fitting documented mechanism exists, even though the article doesn't name it",
      evidence: "The same documentation check found Claude Code's real Cloud scheduled tasks (code.claude.com/docs/en/routines.md, fetched 2026-12-01): a saved prompt plus repos, triggered by schedule/HTTP API/GitHub events, running on Anthropic's own infrastructure 'so they keep working when your laptop is closed.' A system built from scheduled tasks plus headless unattended runs plausibly approximates the article's described behavior -- credited as a real, available building block, distinct from the imprecise 'Claude Code itself runs continuously' framing in deeper-01.",
      provenance: "sourced-dated",
    },
    {
      id: "deeper-03", level: "DEEPER", type: "credit", category: "sound-architecture-pattern",
      title: "The Claude/Jev reasoning-vs-judgment split is a real, previously-credited architectural pattern",
      evidence: "This project's own prior Jev analysis (/notes/jev-typesafe-judgment-model-analysis.md) and 'Harness Is the Product' round (/notes/harness-is-the-product-analysis.md) both independently credit the general pattern of a cheap, typed judgment model gating or scoring before a more expensive reasoning model acts -- crediting the PATTERN here, independent of whether Jev's own real, separately-verified marketing (addressed in deepest-02 below) lives up to its claims.",
      provenance: "computed",
    },
    {
      id: "deeper-04", level: "DEEPER", type: "credit", category: "specific-ux-decision",
      title: "The Finance module's 'one page, not a dashboard' framing is a genuinely sound, specific design decision",
      evidence: "article.txt: 'Every morning, the owner gets one page. Not a dashboard, one page.' This echoes a pattern this project has credited elsewhere for exactly the same reason -- a decision surfaced directly rather than a wall of charts the reader has to interpret themselves (same discipline credited in /notes/software-factory-autonomy-maturity-model-analysis.md's '% of repos at Level 3+' headline-metric choice over an averaged score).",
      provenance: "computed",
    },

    // ---------------- DEEPEREST (arithmetic / internal seams) ----------------
    {
      id: "deepest-01", level: "DEEPEREST", type: "stop", category: "unresolved-coincidence",
      title: "The article's two headline numbers (41 agents, nine departments) match a real, differently-branded, differently-architected open-source project almost exactly -- unresolved, not a plagiarism finding",
      evidence: "Web search (2026-12-01) surfaced a real article by Alessandro Binda, 'We Built 41 AI Agents That Run an Entire Business -- Here's What We Learned' (javascript.plainenglish.io, mirrored on dev.to), describing '41 autonomous AI agents organized in 9 packs,' reachable via WhatsApp. Both this article's host and its dev.to mirror are blocked from this sandbox (getaddrinfo ENOTFOUND), so neither could be read in full -- what follows is checked against the one reachable PRIMARY source instead: the real GitHub repo this search also surfaced, github.com/Alessandro114/sara, cloned fresh and its README.md (220 lines) read in full. That authoritative README documents a MATERIALLY DIFFERENT system: 20 industry verticals / 13 'brains' (restaurant, clinic, salon, real estate, etc. -- not business departments), a Groq->Cerebras->SambaNova->Mistral model-provider failover chain (not Claude+Jev), and zero mentions anywhere in the file of 'Jev,' 'ReStructure,' 'Claude Code,' 'Marketing,' 'Sales,' or 'Finance' as a department name. The one 'Claude' mention in the whole README is a separate, unrelated sibling project (`scala-mcp-server`, 'MCP server for Claude/ChatGPT') that lets a model query a company-data API -- not the engine running the agent itself. The specific coincidence of BOTH round numbers (41 and nine) matching between two differently-named, differently-architected sources is reported as unresolved: it could be an earlier, looser framing of the same underlying project that the current README has since superseded (a pattern this project has found before, e.g. bytedance/deer-flow and morluto/rea's own star counts outgrowing an earlier article's snapshot), or two genuinely independent uses of the same round numbers for a different system entirely. Neither can be ruled out from what's reachable.",
      provenance: "sourced-dated",
    },
    {
      id: "deepest-02", level: "DEEPEREST", type: "credit", category: "cross-reference-baseline",
      title: "No new Jev marketing-overstatement claim appears in this article to re-check against this project's own established baseline",
      evidence: "Unlike this project's earlier Jev rounds (which checked specific, falsifiable claims -- benchmark comparisons, named speed multiples, Parallel's own blog post stating Jev 'performed less well than our specialized internal models' where a later article claimed it 'matched or beat' them), this article makes no comparably specific, checkable claim about Jev's own performance -- only a generic 'makes the quick calls' framing. Credited directly: there is nothing here to find overstated, because nothing specific enough to check is actually claimed.",
      provenance: "computed",
    },
    {
      id: "deepest-03", level: "DEEPEREST", type: "stop", category: "scope-mismatch",
      title: "The prose covers three business functions; the diagram shows at least six -- a real, checkable understatement in the text relative to its own diagram",
      evidence: "article.txt's four named sections are Marketing, Sales, Finance, and 'The layer that runs it all' (orchestration) -- Customer Success, Operations, and Risk & Legal are never mentioned anywhere in the prose. The diagram (deep-03 above) shows all three as full, independently-labeled department boxes with their own sub-flow diagrams. A reader relying on the prose alone would materially undercount what the diagrammed system claims to cover.",
      provenance: "computed",
    },
    {
      id: "deepest-04", level: "DEEPEREST", type: "stop", category: "no-falsifiable-outcome",
      title: "Every specific-sounding number in the piece is an illustrative example, never a stated, falsifiable real result",
      evidence: "article.txt: 'This ad is losing forty dollars a day. Three invoices are overdue' -- both read as concrete, but the piece never states these are real figures from a real deployment, nor gives any aggregate outcome metric anywhere (no stated $ recovered, no conversion lift, no time-to-close reduction, no customer count). The one genuinely quantified claim in the whole piece, 'Over 200 hours went into building,' is itself unbroken down (no team size, no date range) and uncorroborated by anything outside the piece's own text.",
      provenance: "sourced",
    },

    // ---------------- DEEPEREST-EST (commercial reading / cross-finding) ----------------
    {
      id: "deepest-est-01", level: "DEEPEREST-EST", type: "stop", category: "coverage-limited-claim",
      title: "The screenshot's own visible cutoff means '41 agents, nine departments' can be neither confirmed nor refuted from the image supplied",
      evidence: "The diagram's six distinct department boxes read directly (Marketing, Sales, Customer Success, Operations, Finance, Risk & Legal) fall three short of the claimed 'nine departments' -- but a visible scrollbar/fade at the screenshot's own bottom edge shows the full diagram extends below what was actually captured (1352x520px, confirmed via direct JPEG header parse). Kept in coverage rather than scored as a false headline count: six visible is consistent with, but does not independently confirm, nine total.",
      provenance: "not-checked",
    },
    {
      id: "deepest-est-02", level: "DEEPEREST-EST", type: "credit", category: "genuine-architectural-maturity",
      title: "A dedicated 'Risk & Legal' department box is a genuinely mature inclusion most 'AI runs your business' narratives skip entirely",
      evidence: "Read directly from the diagram's bottom-right region: a fully-labeled 'Risk & Legal' department box with its own sub-flow, sitting alongside Finance rather than folded into it. Most comparable narratives this project has analyzed name Marketing/Sales/Finance/Ops but never a standing compliance-adjacent function on equal footing -- credited as a real, specific piece of scope the prose itself never even mentions (see deepest-03's finding that the prose undercounts the diagram).",
      provenance: "sourced",
    },
    {
      id: "deepest-est-03", level: "DEEPEREST-EST", type: "stop", category: "unread-companion-source",
      title: "The real companion article this project traced to is itself only reachable through search-snippet summary, never a full read",
      evidence: "Both javascript.plainenglish.io and dev.to (the two hosts carrying 'We Built 41 AI Agents That Run an Entire Business') returned 'getaddrinfo ENOTFOUND' when fetched directly this round -- the same restriction class this project has already documented for medium.com and dev.to specifically in an earlier round (/notes/nocobase-listicle-series-analysis.md, /notes/rea-gate-analysis.md). Everything quoted about that article's content anywhere in this ledger (deepest-01) is WebSearch's own result-snippet synthesis, not a verbatim primary-source read -- a real, named limit on how far deepest-01's finding can be pushed.",
      provenance: "not-checked",
    },
  ],
};
