"""
A standalone capability-compatibility gate, generalizing a real
caution from a pasted Medium article, "How to Set Up and Use a Free
AI Coding Agent with NVIDIA Nemotron 3 Ultra 550B and Cline" (Sayanteka
Chakraborty): "Changing the Model ID alone does not automatically make
a text-only model multimodal... The replacement model must support
image input, and the provider's API must expose that capability."

CHECKED, NOT TAKEN ON THE ARTICLE'S WORD:

- NVIDIA's own model card for `nvidia/nemotron-3-ultra-550b-a55b`
  (served at `https://integrate.api.nvidia.com/v1`, the exact base URL
  and model ID the article walks through) states "Input Type(s):
  Text" -- no image modality -- independently corroborated by
  Artificial Analysis's own model page. The article's "text-input
  focused... does not directly accept image input" claim is accurate.
- A real NVIDIA-hosted multimodal model exists at the SAME base URL:
  `meta/llama-3.2-90b-vision-instruct` (Meta's own well-documented
  Llama 3.2 Vision release). Both fixtures below are real model
  identifiers, not invented ones.
- Cline's real "OpenAI Compatible" provider has a manual, user-set
  "Supports Images" toggle under its own "Model Configuration"
  section -- confirmed via several independent setup guides, one of
  which documents the exact failure message ("Cline says the model
  does not support images") and its fix (turn the toggle on).

THE GAP THIS MODULE CLOSES. The article's own warning only covers one
direction: don't assume a model is multimodal just because you changed
its ID. But Cline's toggle is a THIRD, independently-settable value --
the CLIENT's own belief about image support -- that can drift out of
sync with the model's TRUE capability in either direction, and the
article never names the toggle or the second failure direction:

  1. The model genuinely supports images, but the client is still
     configured as if it doesn't (left over from a previous, text-only
     model) -- the image gets dropped or refused client-side even
     though the model could have handled it. A needless, silent
     capability loss, not a crash.
  2. The client is configured to believe images are supported (maybe
     left on from a previous, multimodal model) but the real model
     behind the current (base_url, model_id) pair cannot handle
     images at all -- the request reaches the model and fails
     unpredictably. The more dangerous direction: it doesn't fail
     until the model actually sees the request.

Checked `/builds/` first: nothing in this project checks a request's
modality against a model's declared capability before routing it --
`contextual-bandit-router`/`jarvis_model_router.py` route by
reliability/speed, never by whether the request type (text vs. image)
is even one the chosen model can accept.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional


class CompatibilityVerdict(str, Enum):
    COMPATIBLE = "COMPATIBLE"
    CLIENT_WILL_REJECT_SUPPORTED_IMAGE = "CLIENT_WILL_REJECT_SUPPORTED_IMAGE"
    MODEL_CANNOT_HANDLE_IMAGE = "MODEL_CANNOT_HANDLE_IMAGE"
    UNKNOWN_MODEL_REFUSE_BY_DEFAULT = "UNKNOWN_MODEL_REFUSE_BY_DEFAULT"


@dataclass(frozen=True)
class ModelEndpoint:
    """A model is identified by the FULL (base_url, model_id) pair --
    never model_id alone. The same model_id string could, in
    principle, mean something different under a different provider's
    base_url; this module never assumes otherwise."""

    base_url: str
    model_id: str


@dataclass(frozen=True)
class ModelProfile:
    endpoint: ModelEndpoint
    true_supports_image: bool
    source: str
    """Where true_supports_image was confirmed -- e.g. "NVIDIA model
    card, Input Type(s): Text" -- never left implicit."""


@dataclass(frozen=True)
class CompatibilityResult:
    verdict: CompatibilityVerdict
    explanation: str


def check_image_request_compatibility(
    endpoint: ModelEndpoint,
    request_has_image: bool,
    client_configured_supports_images: bool,
    known_profiles: Dict[ModelEndpoint, ModelProfile],
) -> CompatibilityResult:
    """Decide whether a request is safe to send to `endpoint`, given
    what the client is configured to believe about it and what's
    actually known to be true.

    A request with no image never has a modality mismatch to surface,
    regardless of either flag -- matches ordinary text-only usage
    (the article's own default case) without ever needing a known
    profile for it at all.

    An endpoint not present in `known_profiles` is refused by default,
    never assumed compatible -- the same "the caller supplies what it
    already knows, the module never guesses" discipline this project
    applies elsewhere (assessment.AssessmentRequest.gate_declined_scopes,
    pitch_cost_disclosure_check's caller-supplied feature keyword):
    this module will not infer a model's modality from its name or
    any heuristic, only from a profile the caller has actually
    confirmed and supplied.
    """
    if not request_has_image:
        return CompatibilityResult(
            CompatibilityVerdict.COMPATIBLE,
            "No image in this request -- a modality mismatch can't arise.",
        )

    profile = known_profiles.get(endpoint)
    if profile is None:
        return CompatibilityResult(
            CompatibilityVerdict.UNKNOWN_MODEL_REFUSE_BY_DEFAULT,
            f"{endpoint.model_id!r} at {endpoint.base_url!r} isn't in the known "
            "registry -- its real image-input capability can't be confirmed, so "
            "this request is refused by default rather than assumed safe.",
        )

    if client_configured_supports_images and not profile.true_supports_image:
        return CompatibilityResult(
            CompatibilityVerdict.MODEL_CANNOT_HANDLE_IMAGE,
            f"The client believes {endpoint.model_id!r} supports images, but its "
            f"real, confirmed capability says otherwise ({profile.source}) -- the "
            "request will reach a model that cannot actually handle it.",
        )

    if (not client_configured_supports_images) and profile.true_supports_image:
        return CompatibilityResult(
            CompatibilityVerdict.CLIENT_WILL_REJECT_SUPPORTED_IMAGE,
            f"{endpoint.model_id!r} genuinely supports image input ({profile.source}), "
            "but the client's own configuration says it doesn't -- the image will be "
            "dropped or refused even though the model could have handled it.",
        )

    return CompatibilityResult(
        CompatibilityVerdict.COMPATIBLE,
        "The client's configured belief matches the model's real, confirmed capability.",
    )
