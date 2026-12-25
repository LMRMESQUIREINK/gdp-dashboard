"""
Real-world fixtures from the Cline/NVIDIA Nemotron article round:
both model identifiers, the base URL, and the true-capability
determinations below are real, independently confirmed facts, not
synthetic placeholders (see modality_gate.py's module docstring for
the sources).
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from modality_gate import (
    CompatibilityVerdict,
    ModelEndpoint,
    ModelProfile,
    check_image_request_compatibility,
)

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

NEMOTRON_ENDPOINT = ModelEndpoint(base_url=NVIDIA_BASE_URL, model_id="nvidia/nemotron-3-ultra-550b-a55b")
LLAMA_VISION_ENDPOINT = ModelEndpoint(base_url=NVIDIA_BASE_URL, model_id="meta/llama-3.2-90b-vision-instruct")

REAL_PROFILES = {
    NEMOTRON_ENDPOINT: ModelProfile(
        endpoint=NEMOTRON_ENDPOINT,
        true_supports_image=False,
        source="NVIDIA's own model card: Input Type(s) = Text, corroborated by Artificial Analysis",
    ),
    LLAMA_VISION_ENDPOINT: ModelProfile(
        endpoint=LLAMA_VISION_ENDPOINT,
        true_supports_image=True,
        source="Meta's Llama 3.2 Vision release, a real multimodal model hosted at the same NVIDIA endpoint",
    ),
}


class TestTheArticlesOwnSetup(unittest.TestCase):
    """The article's literal walkthrough: Nemotron 3 Ultra, text-only
    requests (asking it to write code/a limerick). No image in any of
    these -- compatible regardless of whatever the client's own
    "Supports Images" toggle happens to be set to, since a text-only
    request never exercises the mismatch."""

    def test_text_only_request_is_always_compatible(self):
        for configured in (True, False):
            with self.subTest(configured=configured):
                result = check_image_request_compatibility(
                    NEMOTRON_ENDPOINT,
                    request_has_image=False,
                    client_configured_supports_images=configured,
                    known_profiles=REAL_PROFILES,
                )
                self.assertEqual(result.verdict, CompatibilityVerdict.COMPATIBLE)


class TestTheGapTheArticleDoesntName(unittest.TestCase):
    """The article's Step 8 warns against assuming a NEW model is
    multimodal just because its ID changed. It never names Cline's own
    separate "Supports Images" toggle, or either direction the two
    can drift apart."""

    def test_switching_to_a_real_vision_model_but_leaving_the_toggle_off(self):
        # A user follows Step 8, switches Model ID to the real,
        # genuinely multimodal Llama Vision endpoint, sends an image
        # -- but never flipped Cline's own toggle (it was left off
        # from the original Nemotron setup).
        result = check_image_request_compatibility(
            LLAMA_VISION_ENDPOINT,
            request_has_image=True,
            client_configured_supports_images=False,
            known_profiles=REAL_PROFILES,
        )
        self.assertEqual(result.verdict, CompatibilityVerdict.CLIENT_WILL_REJECT_SUPPORTED_IMAGE)
        self.assertIn("genuinely supports image input", result.explanation)

    def test_leftover_toggle_sends_an_image_to_the_original_text_only_model(self):
        # The more dangerous direction: the toggle got left ON from a
        # later experiment, then the user switched back to the
        # original Nemotron setup for a text task -- but this time
        # attaches a screenshot out of habit.
        result = check_image_request_compatibility(
            NEMOTRON_ENDPOINT,
            request_has_image=True,
            client_configured_supports_images=True,
            known_profiles=REAL_PROFILES,
        )
        self.assertEqual(result.verdict, CompatibilityVerdict.MODEL_CANNOT_HANDLE_IMAGE)
        self.assertIn("cannot actually handle it", result.explanation)

    def test_correctly_configured_vision_model_is_compatible(self):
        result = check_image_request_compatibility(
            LLAMA_VISION_ENDPOINT,
            request_has_image=True,
            client_configured_supports_images=True,
            known_profiles=REAL_PROFILES,
        )
        self.assertEqual(result.verdict, CompatibilityVerdict.COMPATIBLE)


class TestUnknownModelRefusedByDefault(unittest.TestCase):
    def test_an_endpoint_not_in_the_registry_is_refused_not_assumed_safe(self):
        unknown = ModelEndpoint(base_url=NVIDIA_BASE_URL, model_id="some/brand-new-model")
        result = check_image_request_compatibility(
            unknown,
            request_has_image=True,
            client_configured_supports_images=True,
            known_profiles=REAL_PROFILES,
        )
        self.assertEqual(result.verdict, CompatibilityVerdict.UNKNOWN_MODEL_REFUSE_BY_DEFAULT)

    def test_an_unknown_model_with_no_image_in_the_request_is_still_fine(self):
        # Confirms the "refuse by default" rule is specifically about
        # unverifiable IMAGE capability -- an unknown model answering
        # an ordinary text request needs no profile at all.
        unknown = ModelEndpoint(base_url=NVIDIA_BASE_URL, model_id="some/brand-new-model")
        result = check_image_request_compatibility(
            unknown,
            request_has_image=False,
            client_configured_supports_images=False,
            known_profiles=REAL_PROFILES,
        )
        self.assertEqual(result.verdict, CompatibilityVerdict.COMPATIBLE)


class TestEndpointIsKeyedOnTheFullPairNotModelIdAlone(unittest.TestCase):
    """Proves the registry can't be fooled by a bare model_id match
    across a different provider -- a real possible naming collision,
    not a synthetic edge case."""

    def test_the_same_model_id_string_under_a_different_base_url_is_unknown(self):
        same_id_different_provider = ModelEndpoint(
            base_url="https://api.some-other-vendor.example/v1",
            model_id="meta/llama-3.2-90b-vision-instruct",
        )
        result = check_image_request_compatibility(
            same_id_different_provider,
            request_has_image=True,
            client_configured_supports_images=True,
            known_profiles=REAL_PROFILES,
        )
        # NOT assumed to inherit LLAMA_VISION_ENDPOINT's real,
        # confirmed True capability just because the model_id string
        # matches -- a different provider could serve a differently
        # named or differently capable model under the same ID.
        self.assertEqual(result.verdict, CompatibilityVerdict.UNKNOWN_MODEL_REFUSE_BY_DEFAULT)


if __name__ == "__main__":
    unittest.main()
