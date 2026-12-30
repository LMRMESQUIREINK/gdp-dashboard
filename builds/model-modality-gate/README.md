# Model Modality Gate

A small, standalone capability-compatibility gate, built from a pasted
Medium article: "How to Set Up and Use a Free AI Coding Agent with
NVIDIA Nemotron 3 Ultra 550B and Cline" (Sayanteka Chakraborty). Full
write-up: `/notes/nvidia-nemotron-cline-analysis.md`.

## The article's own warning, and the gap in it

Step 8 of the article says plainly: "Changing the Model ID alone does
not automatically make a text-only model multimodal... The replacement
model must support image input, and the provider's API must expose
that capability." That's correct and appropriately cautious — but it
only names one failure direction (picking the wrong replacement model)
and never names the actual mechanism a real Cline user has to get
right: a manual "Supports Images" toggle under Cline's own "Model
Configuration" section for an OpenAI-Compatible provider, confirmed
via several independent setup guides, one of which documents the
exact failure ("Cline says the model does not support images") and its
fix (turn the toggle on).

That toggle is a **third, independently-settable value** — the
client's own belief about a model's capability — that can drift out
of sync with the model's real capability in either direction:

1. The model genuinely supports images, but the client's toggle is
   still off (left over from a previous, text-only setup) → the image
   gets dropped or refused client-side even though the model could
   have handled it.
2. The client's toggle is on (left over from a previous, multimodal
   setup), but the real model behind the current endpoint can't
   handle images at all → the request reaches the model and fails
   unpredictably — the more dangerous direction.

`modality_gate.py` models all three values (the request, the client's
configured belief, and the model's real, confirmed capability) and
reports which of four verdicts applies, rather than letting either
drift go unnoticed.

## What's real here, checked directly

- `nvidia/nemotron-3-ultra-550b-a55b` at
  `https://integrate.api.nvidia.com/v1` — the exact model ID and base
  URL the article walks through. NVIDIA's own model card states
  "Input Type(s): Text," independently corroborated by Artificial
  Analysis's model page. The article's "text-input focused... does
  not directly accept image input" claim checks out.
- `meta/llama-3.2-90b-vision-instruct` — a real, well-documented,
  genuinely multimodal model, also hosted at the same NVIDIA endpoint.
  Both fixtures used in the tests are real model identifiers, not
  invented stand-ins.
- A ~40 requests/minute rate-limit figure for build.nvidia.com's free
  tier is widely reported across independent sources, matching the
  article's own appropriately hedged framing ("treat that as a
  reported figure rather than a guaranteed quota for every account or
  model") rather than a flatly-stated number several secondary sources
  give without the hedge.

## Checked `/builds/` first

Nothing in this project checks a request's modality against a model's
declared capability before routing it — `contextual-bandit-router`
and `jarvis_model_router.py` route by reliability/speed, never by
whether the request type is one the chosen model can even accept.

## Design discipline

`check_image_request_compatibility()` never infers a model's modality
from its name or any heuristic — only from a profile the caller has
actually confirmed and supplied. An endpoint not in the registry is
**refused by default**, never assumed compatible (same "the caller
supplies what it already knows, the module never guesses" discipline
as `assessment.AssessmentRequest.gate_declined_scopes` and
`pitch_cost_disclosure_check`'s caller-supplied feature keyword). A
model is identified by the full `(base_url, model_id)` pair, never
`model_id` alone — `TestEndpointIsKeyedOnTheFullPairNotModelIdAlone`
proves a bare model_id match under a *different* provider's base URL
is correctly treated as unknown, not assumed to inherit another
provider's real capability for the same name.

## Verification

```
python3 -m unittest discover -s tests
```

7/7 pass on the first run — no bug found in this build, stated plainly
rather than manufactured. Covers: the article's own literal text-only
setup (compatible regardless of the toggle, since no image is ever
sent); both real drift directions, reproduced against the real Llama
Vision/Nemotron fixtures; an unknown endpoint refused by default for
an image request but still fine for a text-only one; and the
cross-provider model_id collision case.

## Deliberately not built

- An actual Cline extension integration, or a live call to
  `integrate.api.nvidia.com` — this sandbox's standing egress
  restrictions (documented throughout this project) make a live check
  moot; every fact used here was confirmed via web search against
  NVIDIA's own model card and independent corroborating sources.
- A heuristic that guesses modality from a model's name (e.g. "vision"
  or "vl" in the ID) — one search result surfaced this as a real
  heuristic some tools use; deliberately rejected here as less
  reliable than requiring an explicit, sourced profile.
