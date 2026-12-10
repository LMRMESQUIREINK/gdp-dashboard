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
    VERDICT_DISCLOSED,
    VERDICT_NO_PREREQUISITE,
    VERDICT_NOT_MENTIONED,
    VERDICT_UNDISCLOSED,
    check_disclosure,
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
    print("\n=== A real CLI round trip ===")
    proc_bad = subprocess.run(
        [sys.executable, "cli.py", str(FIXTURES / "sabrina-ramonov-article.txt"),
         str(FIXTURES / "contentskills-post-scheduler-SKILL.md"), "Blotato"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("the CLI exits 1 on a real UNDISCLOSED finding", proc_bad.returncode == 1,
          detail=proc_bad.stdout)
    check("the CLI reports CONTRADICTION in its plain-text output",
          "CONTRADICTION" in proc_bad.stdout, detail=proc_bad.stdout)

    proc_good = subprocess.run(
        [sys.executable, "cli.py", str(FIXTURES / "contentskills-README.md"),
         str(FIXTURES / "contentskills-README.md"), "kie.ai", "--json"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("the CLI exits 0 on a real DISCLOSED finding", proc_good.returncode == 0,
          detail=proc_good.stdout)
    check("the CLI's --json output is real, valid JSON naming the DISCLOSED verdict",
          '"verdict": "DISCLOSED"' in proc_good.stdout, detail=proc_good.stdout)

    print(f"\n{'='*60}")
    if FAILURES:
        print(f"{len(FAILURES)} CHECK(S) FAILED: {FAILURES}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
