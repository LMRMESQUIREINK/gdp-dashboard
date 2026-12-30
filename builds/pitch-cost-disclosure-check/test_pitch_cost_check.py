"""Tests for pitch_cost_check.py, run against REAL material: the actual
pasted Medium article text and the actual `blotato/contentskills` repo's
own README.md and skills/post-scheduler/SKILL.md (all three committed
unmodified under fixtures/), not synthetic stand-ins for the core
finding. One small synthetic pair proves the mechanism generalizes
beyond this one source.

Run with: python3 test_pitch_cost_check.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from pitch_cost_check import (
    LIMITATION_DISCLOSED_EXPLICIT,
    LIMITATION_DISCLOSED_NONE,
    LIMITATION_DISCLOSED_VAGUE,
    LIMITATION_NO_LIMITATION_FOUND,
    VERDICT_DISCLOSED,
    VERDICT_NO_PREREQUISITE,
    VERDICT_NOT_MENTIONED,
    VERDICT_UNDISCLOSED,
    check_disclosure,
    check_disclosure_consistency,
    check_limitation_disclosure,
    find_free_claims,
)

FIXTURES = Path(__file__).parent / "fixtures"
FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}" + (f" -- {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def main() -> None:
    article = (FIXTURES / "sabrina-ramonov-article.txt").read_text(encoding="utf-8")
    readme = (FIXTURES / "contentskills-README.md").read_text(encoding="utf-8")
    skill = (FIXTURES / "contentskills-post-scheduler-SKILL.md").read_text(encoding="utf-8")

    # === The real finding this round surfaced: the article's own "free
    # except tokens" claim never discloses Blotato's real paid
    # prerequisite, stated plainly in the repo's own skill file =========
    print("=== (article, Blotato): the real, undisclosed finding this build was built from ===")
    result = check_disclosure(article, skill, "Blotato")
    check("a real paid prerequisite for Blotato was found in the real SKILL.md",
          len(result.prerequisite_evidence) >= 1, detail=str(result.prerequisite_evidence))
    check("the real prerequisite text names a paid plan",
          any("paid" in u.lower() and "plan" in u.lower() for u in result.prerequisite_evidence),
          detail=str(result.prerequisite_evidence))
    check("the article does mention Blotato -- it's a central part of the walkthrough",
          len(result.pitch_evidence) >= 1 or result.verdict == VERDICT_UNDISCLOSED)
    check("verdict is UNDISCLOSED -- the article never discloses this paid cost",
          result.verdict == VERDICT_UNDISCLOSED, detail=result.verdict)
    check("this is flagged as a real contradiction -- the article DOES make a blanket "
          "free-cost claim elsewhere ('Unlimited & Free (except tokens)')",
          result.is_contradiction, detail=f"free_claims={result.free_claims}")

    # === The sharper version: even the REPO'S OWN README has this exact
    # same gap -- not an error introduced by the article's paraphrase ===
    print("\n=== (contentskills' own README, Blotato): the repo's own README has the same gap ===")
    readme_result = check_disclosure(readme, skill, "Blotato")
    check("the real README also mentions Blotato (posting goes through it)",
          len(readme_result.pitch_evidence) >= 1 or readme_result.verdict != VERDICT_NOT_MENTIONED,
          detail=str(readme_result))
    check("verdict is UNDISCLOSED -- the project's OWN top-level README makes the same "
          "'only tokens... no expensive credits' claim and never discloses this cost either",
          readme_result.verdict == VERDICT_UNDISCLOSED, detail=str(readme_result))
    readme_free_claims = find_free_claims(readme)
    check("the README's own text really does carry a blanket free-cost claim "
          "('consuming only tokens... no expensive credits')",
          len(readme_free_claims) >= 1, detail=str(readme_free_claims))

    # === The honest negative case: kie.ai IS disclosed as paid, right in
    # the README's own project-layout line -- proving this module doesn't
    # just flag everything ===============================================
    print("\n=== (contentskills' own README, kie.ai): a real, correctly-disclosed paid feature ===")
    kieai_result = check_disclosure(readme, readme, "kie.ai")
    check("a real paid prerequisite for kie.ai exists in the README itself "
          "('Optional paid AI footage through kie.ai')",
          len(kieai_result.prerequisite_evidence) >= 1, detail=str(kieai_result))
    check("verdict is DISCLOSED -- the one real mention of kie.ai IS the disclosure itself, "
          "not a separate undisclosed claim elsewhere", kieai_result.verdict == VERDICT_DISCLOSED,
          detail=str(kieai_result))
    check("a DISCLOSED verdict is never flagged as a contradiction even though the README "
          "also makes a blanket free-cost claim elsewhere", not kieai_result.is_contradiction)

    # === The other honest negative case: kie.ai is never even mentioned
    # in the article's own walkthrough at all -- correctly informational,
    # not a finding against the article ==================================
    print("\n=== (article, kie.ai): a real feature the article's walkthrough never touches ===")
    article_kieai = check_disclosure(article, readme, "kie.ai")
    check("verdict is NOT_MENTIONED_IN_PITCH -- the article never uses or mentions "
          "AI-generated footage at all, so there's nothing to disclose in THIS pitch",
          article_kieai.verdict == VERDICT_NOT_MENTIONED, detail=str(article_kieai))
    check("NOT_MENTIONED_IN_PITCH is never flagged as a contradiction",
          not article_kieai.is_contradiction)

    # === A real feature with NO paid prerequisite at all: ffmpeg/Python,
    # which the article's own text says Claude installs -- these are
    # genuinely free tools, so there should be nothing to flag ===========
    print("\n=== (article, ffmpeg): a real feature the setup doc never charges for ===")
    ffmpeg_result = check_disclosure(article, skill, "ffmpeg")
    check("verdict is NO_PAID_PREREQUISITE_FOUND -- ffmpeg is free, the skill file never "
          "states a paid cost for it, so the check correctly finds nothing to flag",
          ffmpeg_result.verdict == VERDICT_NO_PREREQUISITE, detail=str(ffmpeg_result))

    # === A small synthetic pair, proving the mechanism generalizes
    # beyond this one source rather than being overfit to Blotato's exact
    # wording =============================================================
    print("\n=== A synthetic discrimination pair, proving this generalizes beyond Blotato ===")
    synthetic_pitch_bad = (
        "Our whole workflow is free, you only pay for API tokens. "
        "Step 5 sends your data through WidgetSync to finish the job."
    )
    synthetic_setup_doc = (
        "WidgetSync integration.\n"
        "Prerequisite: this feature needs a paid WidgetSync plan starting at $15/month.\n"
    )
    synthetic_result = check_disclosure(synthetic_pitch_bad, synthetic_setup_doc, "WidgetSync")
    check("the synthetic case is correctly caught as UNDISCLOSED too -- not a Blotato-specific "
          "pattern match", synthetic_result.verdict == VERDICT_UNDISCLOSED, detail=str(synthetic_result))
    check("the synthetic case is flagged as a real contradiction",
          synthetic_result.is_contradiction, detail=str(synthetic_result))

    synthetic_pitch_good = (
        "Our whole workflow is free, you only pay for API tokens. "
        "Step 5 sends your data through WidgetSync (needs a paid WidgetSync plan) to finish the job."
    )
    synthetic_good_result = check_disclosure(synthetic_pitch_good, synthetic_setup_doc, "WidgetSync")
    check("the same synthetic prerequisite is correctly read as DISCLOSED once the pitch's own "
          "sentence about WidgetSync actually names the paid plan",
          synthetic_good_result.verdict == VERDICT_DISCLOSED, detail=str(synthetic_good_result))

    # === A real CLI round trip, against the real fixtures on disk ========
    print("\n=== A real CLI round trip (cost mode) ===")
    proc_bad = subprocess.run(
        [sys.executable, "cli.py", "cost", str(FIXTURES / "sabrina-ramonov-article.txt"),
         str(FIXTURES / "contentskills-post-scheduler-SKILL.md"), "Blotato"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("the CLI exits 1 on a real UNDISCLOSED finding", proc_bad.returncode == 1,
          detail=proc_bad.stdout)
    check("the CLI reports CONTRADICTION in its plain-text output",
          "CONTRADICTION" in proc_bad.stdout, detail=proc_bad.stdout)

    proc_good = subprocess.run(
        [sys.executable, "cli.py", "cost", str(FIXTURES / "contentskills-README.md"),
         str(FIXTURES / "contentskills-README.md"), "kie.ai", "--json"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("the CLI exits 0 on a real DISCLOSED finding", proc_good.returncode == 0,
          detail=proc_good.stdout)
    check("the CLI's --json output is real, valid JSON naming the DISCLOSED verdict",
          '"verdict": "DISCLOSED"' in proc_good.stdout, detail=proc_good.stdout)

    # === A real CLI round trip for this round's new limitation mode ======
    print("\n=== A real CLI round trip (limitation mode) ===")
    proc_mem0 = subprocess.run(
        [sys.executable, "cli.py", "limitation",
         str(FIXTURES / "vijayasekhardeepak-ai-stack-article.txt"),
         str(FIXTURES / "mem0-README-excerpt.md"), "Mem0", "--json"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("the CLI exits 1 on a real DISCLOSURE_NONE finding (Mem0)",
          proc_mem0.returncode == 1, detail=proc_mem0.stdout)
    check("the CLI's --json output names DISCLOSURE_NONE for Mem0",
          '"verdict": "DISCLOSURE_NONE"' in proc_mem0.stdout, detail=proc_mem0.stdout)

    proc_braintrust = subprocess.run(
        [sys.executable, "cli.py", "limitation",
         str(FIXTURES / "vijayasekhardeepak-ai-stack-article.txt"),
         str(FIXTURES / "braintrust-limitation-secondary-sourced.md"), "Braintrust"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("the CLI exits 0 on a real DISCLOSURE_EXPLICIT finding (Braintrust)",
          proc_braintrust.returncode == 0, detail=proc_braintrust.stdout)
    check("the CLI reports DISCLOSURE_EXPLICIT in its plain-text output",
          "DISCLOSURE_EXPLICIT" in proc_braintrust.stdout, detail=proc_braintrust.stdout)

    # === NEW this round: check_limitation_disclosure / check_disclosure_
    # consistency, built from "Build Your Own AI Architecture From
    # Scratch" (blog.vijayasekhardeepak.com). Real fixtures: the real
    # article text, and real primary-source excerpts from mem0ai/mem0's
    # README, firecrawl/firecrawl's SELF_HOST.md, and qdrant/qdrant's
    # README (all cloned fresh this round), plus one secondary-sourced
    # Braintrust fixture (not Braintrust's own primary docs). ============
    article = (FIXTURES / "vijayasekhardeepak-ai-stack-article.txt").read_text(encoding="utf-8")
    mem0_doc = (FIXTURES / "mem0-README-excerpt.md").read_text(encoding="utf-8")
    firecrawl_doc = (FIXTURES / "firecrawl-SELF_HOST-excerpt.md").read_text(encoding="utf-8")
    qdrant_doc = (FIXTURES / "qdrant-README-excerpt.md").read_text(encoding="utf-8")
    braintrust_doc = (FIXTURES / "braintrust-limitation-secondary-sourced.md").read_text(encoding="utf-8")

    print("\n=== (article, Mem0): the article gives NO caveat at all, even though "
          "Mem0's own README is explicit about its open-core/proprietary split ===")
    mem0_result = check_limitation_disclosure(article, mem0_doc, "Mem0")
    check("a real limitation for Mem0 was found in its own real README "
          "('proprietary optimizations not available in the open-source SDK', 'Teasers')",
          len(mem0_result.limitation_evidence) >= 1, detail=str(mem0_result.limitation_evidence))
    check("the article does mention Mem0 -- it's a full named section",
          len(mem0_result.pitch_evidence) >= 1)
    check("verdict is DISCLOSURE_NONE -- the article's Mem0 section never hedges at all",
          mem0_result.verdict == LIMITATION_DISCLOSED_NONE, detail=mem0_result.verdict)

    print("\n=== (article, Firecrawl): a VAGUE hedge that names no actual gap ===")
    firecrawl_result = check_limitation_disclosure(article, firecrawl_doc, "Firecrawl")
    check("a real limitation for Firecrawl was found in its own real SELF_HOST.md "
          "('The default API is unauthenticated')",
          len(firecrawl_result.limitation_evidence) >= 1, detail=str(firecrawl_result.limitation_evidence))
    check("verdict is DISCLOSURE_VAGUE -- the article's own hedge ('check the licensing and "
          "deployment requirements') never names what's actually withheld, Fire-engine or the "
          "unauthenticated-by-default API alike",
          firecrawl_result.verdict == LIMITATION_DISCLOSED_VAGUE, detail=firecrawl_result.verdict)

    print("\n=== (article, Braintrust): an EXPLICIT caveat that names the actual gap ===")
    braintrust_result = check_limitation_disclosure(article, braintrust_doc, "Braintrust")
    check("a real limitation for Braintrust was found in the secondary-sourced fixture "
          "(proprietary platform, Brainstore closed source, Enterprise-only self-host)",
          len(braintrust_result.limitation_evidence) >= 1, detail=str(braintrust_result.limitation_evidence))
    check("verdict is DISCLOSURE_EXPLICIT -- the article's own text names the actual gap "
          "('not a fully self-hosted open-source replacement... evaluate its deployment')",
          braintrust_result.verdict == LIMITATION_DISCLOSED_EXPLICIT, detail=braintrust_result.verdict)

    print("\n=== (article, Qdrant): the clean control case -- no real limitation exists, "
          "so nothing should be flagged ===")
    qdrant_result = check_limitation_disclosure(article, qdrant_doc, "Qdrant")
    check("Qdrant's own real README states no open-core split at all",
          len(qdrant_result.limitation_evidence) == 0, detail=str(qdrant_result))
    check("verdict is NO_LIMITATION_FOUND -- proving this check doesn't always fire",
          qdrant_result.verdict == LIMITATION_NO_LIMITATION_FOUND, detail=qdrant_result.verdict)

    print("\n=== check_disclosure_consistency: the real finding -- one article treats three "
          "structurally similar open-core gaps three different ways, with no stated reason ===")
    consistency = check_disclosure_consistency(
        [mem0_result, firecrawl_result, braintrust_result, qdrant_result]
    )
    check("Qdrant (no real limitation) is correctly excluded from the comparable set",
          len(consistency["comparable"]) == 3, detail=str(consistency))
    check("all three disclosure levels are present among the three comparable items",
          consistency["levels_seen"] == sorted(
              [LIMITATION_DISCLOSED_NONE, LIMITATION_DISCLOSED_VAGUE, LIMITATION_DISCLOSED_EXPLICIT]
          ),
          detail=str(consistency["levels_seen"]))
    check("flagged as inconsistent -- the real finding this round surfaced",
          consistency["inconsistent"] is True)

    print("\n=== Discrimination: a pitch that discloses EVERY real limitation explicitly and "
          "consistently should NOT be flagged inconsistent ===")
    consistent_pitch = (
        "Mem0 is proprietary beyond its self-hosted core -- the managed platform includes "
        "features the open-source server doesn't. Firecrawl's hosted service is a managed "
        "platform too; the self-hosted build has no such proprietary backend included."
    )
    mem0_consistent = check_limitation_disclosure(consistent_pitch, mem0_doc, "Mem0")
    firecrawl_consistent = check_limitation_disclosure(consistent_pitch, firecrawl_doc, "Firecrawl")
    check("with consistent, explicit phrasing for both, Mem0 now reads EXPLICIT",
          mem0_consistent.verdict == LIMITATION_DISCLOSED_EXPLICIT, detail=mem0_consistent.verdict)
    check("and Firecrawl now reads EXPLICIT too",
          firecrawl_consistent.verdict == LIMITATION_DISCLOSED_EXPLICIT, detail=firecrawl_consistent.verdict)
    consistent_check = check_disclosure_consistency([mem0_consistent, firecrawl_consistent])
    check("and the pair is correctly read as consistent, not flagged",
          consistent_check["inconsistent"] is False, detail=str(consistent_check))

    print(f"\n{'='*60}")
    if FAILURES:
        print(f"{len(FAILURES)} CHECK(S) FAILED: {FAILURES}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
