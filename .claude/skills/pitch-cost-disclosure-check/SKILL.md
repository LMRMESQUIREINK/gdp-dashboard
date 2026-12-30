---
name: pitch-cost-disclosure-check
description: Check whether drafted sales or launch copy that names a third-party integration also discloses that integration's own real paid prerequisite, rather than letting a blanket "free"/"included" claim go unchallenged. Use before calling sales-page-engine or launch-pad copy done whenever the draft names a specific third-party product/tool by name. Triggers on phrases like "check for hidden costs", "does this disclose pricing", "free except what", or any request to verify a cost claim against a named integration's real prerequisites.
---

# Pitch Cost Disclosure Check

A real check for a specific, recurring failure this project found twice
in the wild — most sharply in
`/notes/contentskills-pitch-analysis.md`: a pitch/README repeats "free,
except [X]" three times while a step it names (posting via Blotato)
silently needs a separate $29/month subscription, stated only one level
deeper in a file most readers never open. Built from
`/builds/pitch-cost-disclosure-check/` (`pitch_cost_check.py`,
21/21 tests passing, real fixtures).

## When to run this

Right before calling sales-page-engine or launch-pad copy done, **only
when the draft names a specific third-party product/tool by name** that
the offer depends on (an API, a posting/scheduling service, a paid
model, a hosting add-on) — same "a style rule is only real once it's an
actual check" discipline `humanizer`/the don't-say-list grep already
apply, narrowed to this one specific risk: claiming the whole thing is
free while quietly depending on something that isn't.

If the draft names no third-party product at all, skip this check
entirely — it has nothing to check.

## How to run it

1. Find the real setup/pricing text for the named integration (its own
   docs, a pricing page, a README) — don't invent one. If you can't
   find a real source for its prerequisites, say so and skip the check
   rather than fabricating a verdict.
2. Run:
   ```bash
   python3 /home/user/gdp-dashboard/builds/pitch-cost-disclosure-check/cli.py cost \
     <path-to-draft-copy> <path-to-integration-setup-doc> "<Integration Name>"
   ```
   (A second mode, `limitation` in place of `cost`, checks whether an
   "open source"/"self-hostable" framing discloses a real open-core or
   proprietary gap instead of a paid-cost one — same shape, different
   signal set.)
3. Read the verdict:
   - `NO_PAID_PREREQUISITE_FOUND` — the integration is genuinely free.
     Nothing to fix.
   - `NOT_MENTIONED_IN_PITCH` — the draft never actually uses this
     integration's feature. Not a finding against the draft.
   - `DISCLOSED` — the draft already states the real cost where it
     mentions the integration. Done.
   - `UNDISCLOSED`, especially with `is_contradiction` true (the draft
     also makes a blanket free-cost claim elsewhere) — fix it: either
     add the real cost where the integration is first mentioned, or
     drop the blanket "free"/"included" claim so it's no longer false.

## What this doesn't do

It never auto-detects which third-party product a draft is "about" —
you name the integration explicitly, the same discipline
`/builds/dsh-thread-mandate/assessment.py`'s `gate_declined_scopes`
already applies elsewhere in this project: guessing via NLP entity
extraction would be exactly the kind of fabricated-intelligence
shortcut this project avoids. It also doesn't fetch a live pricing page
on its own — the setup-doc text is supplied by you, found and read
first, same as every other verification step in this project.
