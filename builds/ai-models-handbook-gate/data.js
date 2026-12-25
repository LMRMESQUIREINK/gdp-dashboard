// RUTHLESS GATE ledger for "The AI Models Handbook for Developers" (2026
// Edition), Vijayasekhar Deepak -- a 600-page, 15-chapter compiled handbook,
// uploaded as a bare PDF. Same author/publishing identity (confirmed via the
// PDF's own Author metadata field) as multiple individual-article sources
// this project has already analyzed in earlier rounds (the "Week N" survey
// series, "My Practical Guide to Choosing Between Closed and Open AI
// Models," "Karpathy's Agentic Engineering Lifecycle," "You Don't Need Long
// Context," "Zerolang," "AI Engineer vs FDE") -- but this is the first
// four-level gate run on this author, and the first time this book itself
// has been read.
window.GATE_DATA = {
  source: {
    title: "The AI Models Handbook for Developers (2026 Edition)",
    kind: "uploaded PDF",
    author: "Vijayasekhar Deepak",
    pages: 600,
    fileSizeBytes: 5589648,
    sha256: "abd9ed14c987d0c4100795afd793d92a4e98901ed0983ff311a271b317e743cb",
    fingerprint: "6f0564ab746ae758",
    fingerprintMethod: "sha256(sorted 'filename sha256' row for the single supplied source.pdf), first 16 chars",
    pdfCreationDate: "2026-08-16T08:48:25Z",
  },

  coverage: [
    "All 600 pages were extracted to plain text via `pdftotext -layout` (32,740 lines / 91,562 words / 760,106 chars) and grepped project-wide for every checkable pattern used below (benchmark names, dollar figures, percentage figures, model-name patterns, self-promotion/paywall language, staleness-relevant wording). That extraction is the basis for every count in this ledger -- re-derivable from the PDF itself, not carried forward from a prior summary.",
    "Read in full, as prose, not just grepped: Chapter 1's complete opening section (the book's own framing, its 'Mistakes' list, its 'outdated' disclaimers), the worked cost-comparison passages in Chapters 7/13/15 (4 instances), the Model Scorecard section in Chapter 15, and the book's closing section.",
    "Sampled, not read end-to-end as prose: Chapters 2-6, 8-12, and 14 -- read only at the specific sections their own grep hits pointed to (model-name mentions, dollar/percentage figures, chapter-title context). The bulk of each chapter's connecting narrative prose was not read line by line.",
    "No specific named industry benchmark (SWE-bench, MMLU, HumanEval, GPQA, AIME, LMArena/Chatbot Arena, ARC-AGI, Terminal-Bench) appears anywhere in the extracted text -- confirmed by a direct grep returning zero hits for all nine, not inferred from a partial read.",
    "Every dollar-sign and percentage figure in the whole 600-page text was individually located and read in context (22 dollar-figure lines, ~35 percentage-figure lines) -- none were judged from the bare grep match alone.",
    "This round's own prior-built tool, /builds/model-roster-staleness-checker/, was actually run against the full extracted text (not assessed by reading its code alone), and a real bug it surfaced was fixed and proven with new regression tests before any staleness finding below was trusted.",
    "Four named products (Nano Banana, NVIDIA NeMoTron 3, LongCat 2.0, MiMo V2.5) and three model-version release dates (Grok 4.6, GLM 5.3, Qwen3.8) were checked by live web search; roughly a dozen other named products in the book's model lists (GPT Image 2, MidDream, Ideogram, Muse Image, Flux 2, Veo 3.1, Runway Gen 4.5, Kling Omni, Seedance, Cohere, Amazon Nova 2, Perplexity Sonar, Nous Hermes 4, GPT OSS, Step 3.7 Flash, Core 3 Coder Next, Hunyuan 3, Inkling, Mistral Large 3, Phi-4, Suno, Udio, ElevenLabs, Lyria) were NOT individually web-verified -- named here as an explicit gap, not silently assumed real.",
    "The book itself was never opened in any reader other than pdftotext's own extraction -- its typography/layout/any embedded images were not reviewed visually.",
  ],

  businessRules: [
    {
      rule: "Nothing released publicly except lead magnets; everything else is paid.",
      verdict: "n/a",
      evidence: "This 600-page PDF is itself a free, publicly uploaded artifact with zero paywall/price language found anywhere in the extracted text (grepped for 'subscribe'/'buy'/'purchase'/'$' pricing patterns tied to the book itself; every '$' figure found is a labeled hypothetical teaching example, never a real price for the book or a named product -- see coverage). There is no paid tier here for this rule to describe.",
    },
    {
      rule: "Any AI usage is on the user's own key, never the operator's.",
      verdict: "n/a",
      evidence: "The book is static text with no embedded tool, API call, or key of any kind -- there is no AI usage happening inside this artifact for this rule to apply to.",
    },
    {
      rule: "Sell from the operator's own site, not a storefront that captures the lead.",
      verdict: "n/a",
      evidence: "Grepped the full extracted text for any self-promotional CTA (subscribe/newsletter-as-CTA/the author's own site link/follow-me/sign-up) -- zero hits. The book closes with a one-sentence takeaway and no CTA of any kind, confirmed by reading its final page directly. There is no sale or lead capture anywhere in this artifact.",
    },
  ],

  rightsTable: {
    status: "No explicit license, copyright notice, or rights statement of any kind was found anywhere in the extracted 600-page text (grepped for 'copyright'/'all rights reserved'/'license' -- zero hits). Default copyright presumably rests with the author (per the PDF's own Author metadata field, 'Vijayasekhar Deepak'); this is reported as an absence, not a license this gate independently certifies.",
    rows: [
      { grey: "No license text of any kind is present in the source, so neither a permission nor a restriction can be quoted from the document itself for redistribution, excerpting, or commercial reuse of its content.", basis: "Full-text grep of all 600 pages for 'copyright'/'license'/'all rights reserved' -- zero hits" },
      { forbids: "This build does not redistribute the PDF itself or any substantial excerpt of its prose -- only short, individually cited phrases (quoted for identification/criticism purposes) and this round's own independently-derived measurements are committed.", basis: "This build's own source/measurements.json, which contains no copied prose beyond short quoted phrases" },
    ],
    thisBuildsPractice: "Nothing from the PDF's own extracted text is committed wholesale into this build -- only short, individually-cited quoted phrases (for identification) and this round's own independently-derived measurements (counts, dates, recomputed arithmetic) are committed, matching this project's standing 'extract the generalizable finding, never redistribute the vendor's own content' practice on every prior gate round.",
  },

  findings: [
    // ---------------- DEEP (what it is, measured) ----------------
    {
      id: "deep-01", level: "DEEP", type: "credit", category: "measured-identity",
      title: "A real, measured, single-file PDF -- not a claim taken on faith",
      evidence: "Supplied file 'source.pdf': sha256 abd9ed14c987d0c4100795afd793d92a4e98901ed0983ff311a271b317e743cb (independently re-verified as exactly 64 hex characters via `echo -n <hash> | wc -c`, resolving an initial transcription concern raised and then checked, not left unresolved), 5,589,648 bytes, 600 pages, PDF v1.4, Producer 'ReportLab PDF Library - (opensource)'. pdftotext -layout extraction: 32,740 lines / 91,562 words / 760,106 characters, folder fingerprint 6f0564ab746ae758.",
      provenance: "sourced",
    },
    {
      id: "deep-02", level: "DEEP", type: "credit", category: "structure-confirmed",
      title: "Chapter structure exactly matches the book's own stated '15-part daily series' claim",
      evidence: "The Contents page lists exactly 15 chapters across 3 parts; grepping 'CHAPTER N' page-footer markers in the extracted text confirms exactly 15 distinct chapter-start lines at the expected sequence (line boundaries: 41, 904, 1758, 2694, 3540, 4466, 6617, 9324, 12114, 15001, 17738, 20589, 23447, 26514, 29601, end 32740). The book's own Chapter 1 text states directly: 'I've organized this guide into a 15-part daily series' -- the real structure matches exactly what it claims.",
      provenance: "sourced",
    },
    {
      id: "deep-03", level: "DEEP", type: "credit", category: "non-promotional",
      title: "A 600-page artifact with zero self-promotional CTA or paywall anywhere",
      evidence: "Full-text grep for 'subscribe'/'newsletter' (as a self-promotional CTA)/'vijayasekhardeepak.com'/'follow me'/'sign up'/'buy now'/'purchase' returns zero relevant hits (the only 'newsletter' hits, lines 7522/7583/13222, are unrelated generic bullet-list examples). The book's own final page closes with a one-sentence takeaway and nothing else -- confirmed by reading the last 60 lines of the extracted text directly. Genuinely rarer than typical free-content lead magnets this project has audited, which usually carry at least one link back to the author's own site.",
      provenance: "sourced",
    },
    {
      id: "deep-04", level: "DEEP", type: "credit", category: "same-author-cross-check",
      title: "Confirmed as the same author this project has independently analyzed many times, via metadata, not assumed from the name alone",
      evidence: "PDF Author field: 'Vijayasekhar Deepak' -- matching the byline/domain (vijayasekhardeepak.com) behind at least ten prior, separately-analyzed sources in this project's own history (the 'Week 19' through 'Week 28' newsletter-survey series, 'AI Engineer vs AI Forward Deployed Engineer', 'My Practical Guide to Choosing Between Closed and Open AI Models', 'Karpathy's Agentic Engineering Lifecycle Explained', 'What Is Zerolang?', 'You Don't Need Long Context', 'Your AI Agent May Not Need Long Context', '5 Beginner AI Projects'). This round is the first time this specific 600-page compiled artifact, rather than one of this author's individual articles, has been checked.",
      provenance: "sourced",
    },

    // ---------------- DEEPER (the engineering/framework, measured) ----------------
    {
      id: "deeper-01", level: "DEEPER", type: "credit", category: "arithmetic-clean",
      title: "The book's own Model Scorecard weighting framework sums to exactly 100%, recomputed directly",
      evidence: "Chapter 15, 'Build a Model Scorecard' (around line 30430-30453): Task quality 30% + Reliability 20% + Cost 15% + Latency 10% + Tool/agent capability 10% + Privacy/deployment 10% + Ecosystem fit 5% = 100% exactly, recomputed by hand from the book's own stated figures. The same section explicitly caveats 'The exact weights should come from the product' rather than presenting the framework as one-size-fits-all -- a correct, non-dogmatic, internally consistent framework.",
      provenance: "computed",
    },
    {
      id: "deeper-02", level: "DEEPER", type: "credit", category: "disciplined-non-fabrication",
      title: "A real, sustained, stated editorial choice to avoid benchmark-score fabrication, honored consistently across 600 pages",
      evidence: "'benchmark' appears 109 times in the extracted text, but a direct grep for 9 specific named industry benchmarks (SWE-bench, MMLU, HumanEval, GPQA, AIME, LMArena/Chatbot Arena, ARC-AGI, Terminal-Bench) returns zero hits anywhere in the book. Chapter 2's own 'Chasing Benchmarks Is a Trap' section (line 933) states the position directly: 'Most benchmark comparisons don't help developers make better decisions.' Every one of the book's own numeric percentage/dollar worked examples checked (22 dollar-figure lines, ~35 percentage-figure lines, all individually read in context) is an explicitly labeled hypothetical ('Suppose...', 'Imagine...'), never presented as a real measured score for a named model -- a genuinely disciplined contrast with the benchmark-cherry-picking style this project has flagged in several prior vendor-pitch sources.",
      provenance: "sourced",
    },
    {
      id: "deeper-03", level: "DEEPER", type: "stop", category: "unworked-arithmetic",
      title: "The book's own repeated 'cost per successful outcome' teaching device never carries the arithmetic through, in any of its four worked examples",
      evidence: "The exact rhetorical pattern ('the cheaper option looks cheaper, but failures/retries may flip that') appears, with concrete numbers, four separate times across three chapters -- recomputed by hand in every case: ch.7 line 8907 (Model A $0.10/gen x100gen / 10 usable = $1.00/usable; Model B $0.05/gen x100gen / 5 usable = $1.00/usable -- an EXACT TIE, not the 'now the economics look different' reversal the surrounding prose implies); ch.13 line 26216 (Agent A $0.20/task 85% success = $0.235/success; Agent B $0.10/task 60% success = $0.167/success -- B stays cheaper per success); ch.15 line 29958 (Model A $1/task 95% success = $1.053/success; Model B $0.30/task 70% success = $0.429/success -- B stays over 2x cheaper per success); ch.15 line 32317 (System A $0.10/request 70% success = $0.143/success; System B $0.25/request 95% success = $0.263/success -- A stays cheaper per success by nearly half, and the retry/intervention cost per A-failure would need to exceed roughly $0.28 for the book's own stated reversal to hold -- a number the book never supplies anywhere). In all four of the book's own worked numeric illustrations of this exact teaching point, the arithmetic, carried through on the very metric the book itself names as correct, never produces the implied reversal.",
      provenance: "computed",
    },
    {
      id: "deeper-04", level: "DEEPER", type: "credit", category: "principle-vs-illustration",
      title: "The underlying principle behind deeper-03 is sound; only its four illustrations are the gap",
      evidence: "'Cost per successful outcome' / 'cost per useful output' as the correct unit of comparison for unreliable AI systems is a genuinely sound, production-relevant principle, independently consistent with real engineering practice this project has credited elsewhere (e.g. the capacity-planning/cost-per-accepted-outcome work in /builds/ai-system-design-toolkit/delivery_economics.py, built from an unrelated source). The finding in deeper-03 is specifically that none of the book's own four chosen numeric examples demonstrates the reversal its surrounding prose implies -- not that the principle itself is wrong.",
      provenance: "computed",
    },

    // ---------------- DEEPEREST (arithmetic/internal seams) ----------------
    {
      id: "deepest-01", level: "DEEPEREST", type: "credit", category: "self-found-bug-fixed",
      title: "Running this project's own pre-existing staleness tool against the Handbook surfaced and fixed a real, reproducible bug in that tool -- not a Handbook fault",
      evidence: "`python3 model_roster_checker.py` (from /builds/model-roster-staleness-checker/, built in an earlier round) against the Handbook's extracted text reported 'Kimi K2' (version (2,0)) instead of the real 'Kimi K2.7' (2,7) -- reproduced standalone: `re.compile(r'\\bKimi\\s+K(\\d+)\\b').finditer('Kimi K2.7 Code...')` matches only 'Kimi K2', because a literal '.' is a valid word-boundary transition right after a digit. Fixed to `\\bKimi\\s+K(\\d+)(?:\\.(\\d+))?(?:\\s+(Code))?\\b`, which also now records the Handbook's own distinctly-branded 'Kimi K2.7 Code' coding product as a separate variant from the bare 'Kimi K3' flagship mention. 4 new regression tests added using the Handbook's own real sentences as fixtures; full suite 16 -> 20, all passing.",
      provenance: "sourced",
    },
    {
      id: "deepest-02", level: "DEEPEREST", type: "stop", category: "direction-checked",
      title: "Of the tool's 13 raw staleness findings, 10 are explained entirely by time passing after the Handbook's own creation date -- not a fault of the book",
      evidence: "The Handbook's PDF CreationDate is 2026-08-16. Of the 13 'SUPERSEDED' results the (fixed) tool reports, 10 compare against a catalog entry whose confirmed newer release postdates 2026-08-16: Claude Opus 5 / Claude Opus 5 (bare) (catalog Opus 5.5, dated 2026-11-03), Claude Fable 5 / Fable 5 (bare) (catalog Fable 5.2, dated 2026-11-03), Claude Sonnet 5 (catalog Sonnet 5.5, dated 2026-11-03), GPT 5.6 Sol (catalog Sol 6.1, dated 2026-12-07), GPT 5.6 Luna (catalog Luna 6.0, confirmed launched 2026-09-22), and DeepSeek V4 Flash / DeepSeek V4 Pro / DeepSeek V4 (bare) (catalog V4.1 Flash, confirmed released 2026-09-10, also retiring V4-Pro). None of these could have been known to the author in August -- checking the direction before naming a finding, per this project's own standing discipline.",
      provenance: "sourced-dated",
    },
    {
      id: "deepest-03", level: "DEEPEREST", type: "stop", category: "genuine-pre-publication-miss",
      title: "1 of the 13 is a genuine pre-publication miss within the tool's own findings, confirmed to predate the PDF's own stamped creation date; a 2nd, tool-independent miss was found separately by direct web-search cross-check",
      evidence: "Within the tool's 13 findings: GLM 5.3's real Zhipu/Z.ai release is independently confirmed (web search, 2026-12-18) at 2026-08-14 -- TWO DAYS BEFORE the Handbook's own stamped PDF CreationDate of 2026-08-16 -- yet the Handbook names 'GLM 5.2' exactly 10 times and 'GLM 5.3' zero times anywhere in 600 pages. Separately, OUTSIDE the tool's 13 findings (its own regex requires a decimal, so the bare 'Qwen 3' was never matched -- a second, smaller, honestly-disclosed scope limit of that tool), Alibaba's own Qwen3.8 release is confirmed at 2026-08-03 -- THIRTEEN DAYS before the Handbook's creation date -- against the Handbook's exclusive, unversioned 'Qwen 3', found instead by a direct manual web-search cross-check.",
      provenance: "sourced-dated",
    },
    {
      id: "deepest-04", level: "DEEPEREST", type: "stop", category: "mixed-remaining-two",
      title: "The 2 remaining raw findings are a same-day coincidence (Grok) and an apples-to-oranges product mismatch (Kimi), neither a clean staleness fault",
      evidence: "Grok: xAI's own blog announcement confirms Grok 4.6 shipped 2026-08-12 ('Today we are releasing Grok 4.6'), the exact same date the Handbook's own INSIGHT box states as its 'Last reviewed' date -- whether the author's review happened before or after that day's announcement is not knowable from either source, so this is recorded as neither a pass nor a fault. Kimi: Moonshot AI's own Kimi K3 launched 2026-07-16 (weights 2026-07-27), over a month before the Handbook's 2026-08-16 creation date -- so the Handbook's own general-flagship 'Kimi K3' mentions (chapters 2 and 15) are correctly current, and its separate, distinctly-branded 'Kimi K2.7 Code' mentions (chapter 6's own title, and every other occurrence) name a genuinely different coding-specialist product, listed alongside Devstral/LongCat/Core 3 Coder Next in the Handbook's own text -- not simply an outdated reference to the tracked general flagship the catalog's 'kimi-k' entry describes. The tool's own 'SUPERSEDED: Kimi K2.7 Code' result is a real apples-to-oranges comparison, not a staleness fault of the Handbook.",
      provenance: "sourced-dated",
    },
    {
      id: "deepest-05", level: "DEEPEREST", type: "credit", category: "named-product-accuracy",
      title: "Every specifically web-checked named product in the book's model lists is real, none fabricated or garbled",
      evidence: "4 of roughly 25 named closed/open models mentioned across the book's lists were individually web-verified (web search, 2026-12-18): Nano Banana (real, Google's Gemini 2.5 Flash Image), NVIDIA NeMoTron 3 (real, confirmed independently in an earlier, separate round of this project), LongCat 2.0 (real, Meituan, 1.6T-parameter coding model), MiMo V2.5 (real, Xiaomi). No garbled or invented product name was found among the four checked -- a real contrast with prior sources this project has flagged for exactly this failure mode (e.g. 'Grockbot'/'Andre Horowitz' in an earlier round's PDF audit). The remaining ~20 named products in the book's lists were NOT individually verified this round -- stated in coverage, not silently assumed clean.",
      provenance: "sourced-dated",
    },

    // ---------------- DEEPEREST-EST (what breaks reading sources together) ----------------
    {
      id: "deepest-est-01", level: "DEEPEREST-EST", type: "stop", category: "self-referential-finding",
      title: "The book names the exact mistake its own content commits, in its own pages, before its own publication is even complete",
      evidence: "The book states its own staleness-risk principle three separate times: at its opening (line 62, 'Even some articles will be outdated in few weeks or days'), as a named 'Mistake #5' in Chapter 5 ('Thinking today's best model will always remain the best. The AI industry changes incredibly quickly.', line 4401), and in its own closing line (line 29994, 'Then measure it. Then replace it when a better option appears. Because the model is disposable.'). Deepest-03's finding -- GLM 5.3 existing for 2 confirmed days before this exact PDF's own stamped CreationDate, with zero mention anywhere in the book -- is a measured, live instance of the book's own named Mistake #5, present in its own pages at the moment of its own creation, not a hypothetical risk it merely warns readers about in the abstract.",
      provenance: "computed",
    },
    {
      id: "deepest-est-02", level: "DEEPEREST-EST", type: "credit", category: "cross-finding-inference",
      title: "The book's benchmark-avoidance discipline (deeper-02) and its unworked cost-per-success illustrations (deeper-03) are the same underlying editorial choice pulling in opposite directions on rigor",
      evidence: "The book consistently refuses to fabricate specific benchmark numbers for named models (deeper-02, a real credit) -- but applies the identical caution to its OWN illustrative numbers, never actually computing the metric ('cost per successful outcome') it spends four separate worked examples teaching (deeper-03). The same instinct to avoid overclaiming specific numbers, applied consistently, produces a genuine strength in one place and a genuine gap in another -- worth stating as one connected observation rather than two unrelated findings.",
      provenance: "computed",
    },
    {
      id: "deepest-est-03", level: "DEEPEREST-EST", type: "credit", category: "commercial-reading",
      title: "A genuinely clean lead-magnet artifact, consistent with this author's other free content this project has repeatedly analyzed",
      evidence: "No paywall, no price, no self-promotional CTA, and no license statement of any kind anywhere in 600 pages (deep-03, grepped directly). Consistent with every other free Medium/blog-sourced piece by this same author this project has analyzed in prior rounds -- this is informational content, not a product being pitched or sold, which is exactly why the operator's business-rules table above reads n/a across all three rows rather than forcing a clears/COLLIDES verdict onto a situation that doesn't describe a sale.",
      provenance: "sourced",
    },
  ],
};
