"""scheduler.py -- a standalone, dependency-free reimplementation of
Wan2.2's real "timestep-partitioned MoE" mechanism, read directly from
the real source (Wan-Video/Wan2.2, cloned 2026-12-10, commit 1ea34ff)
rather than guessed from the README's "Effective MoE Architecture"
bullet. See README.md for the full analysis.

The real mechanism, read from wan/text2video.py (and shared, with the
same shape, across image2video.py/textimage2video.py):

- Wan2.2's "Mixture-of-Experts" is NOT a learned per-token gating
  network choosing among many experts (the usual meaning in
  transformer MoE literature, e.g. Mixtral). It's a fixed, single
  scalar threshold -- `boundary`, a config constant tuned per model
  family (0.875 for T2V-A14B, 0.900 for I2V-A14B, as a fraction of
  `num_train_timesteps = 1000`) -- that assigns exactly TWO experts
  across the diffusion denoising trajectory: a `high_noise_model` for
  early steps (t at or above the boundary) and a `low_noise_model` for
  later steps (t below it). Confirmed directly in
  `_prepare_model_for_timestep`: `if t.item() >= boundary:
  required_model_name = 'high_noise_model'`.
- The classifier-free-guidance scale is ALSO chosen per regime, from a
  2-element tuple whose own code comment states the convention
  explicitly: `sample_guide_scale = (3.0, 4.0)  # low noise, high
  noise`, selected as `guide_scale[1] if t.item() >= boundary else
  guide_scale[0]` -- the exact same `>=` comparison, so the regime
  split for the guidance scale and for which expert runs are always
  in lockstep, never independently misaligned.
- With `offload_model=True`, only the currently-needed expert sits on
  the compute device at any instant; the other is moved to host
  memory -- and the real code checks each model's CURRENT device
  before moving it (`if next(...).parameters()).device.type ==
  'cuda': ... .to('cpu')`), so a run of consecutive timesteps in the
  same regime causes zero redundant transfers, not one swap per step.
  This is what lets a model with two full ~14B-parameter expert
  networks run on a consumer GPU that could never hold both at once.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar

T = TypeVar("T")


class UnknownRegimeError(ValueError):
    pass


@dataclass(frozen=True)
class RegimeSplit(Generic[T]):
    """A per-regime value pair, matching the real `(low_noise_value,
    high_noise_value)` tuple convention -- named fields instead of a
    bare index, since the real code's own in-line comment is the only
    thing that documents index 0 vs. index 1."""
    low_noise: T
    high_noise: T


class TimestepMoERouter:
    """Decides which of exactly two regimes a given diffusion timestep
    falls into, using the real inclusive `>=` comparison on the
    high-noise side. `boundary` is given here already in raw timestep
    units (boundary_fraction * num_train_timesteps), matching what the
    real code computes once before its sampling loop
    (`boundary = self.boundary * self.num_train_timesteps`)."""

    def __init__(self, boundary: float):
        self.boundary = boundary

    def regime_for(self, t: float) -> str:
        return "high_noise" if t >= self.boundary else "low_noise"

    def select(self, t: float, split: RegimeSplit[T]) -> T:
        return split.high_noise if t >= self.boundary else split.low_noise


class ExpertResidencyManager:
    """Keeps exactly one of two named experts "resident" on a compute
    device at a time, moving the other to host storage -- idempotent,
    the same way the real `_prepare_model_for_timestep` is: calling
    `ensure_resident()` again for the SAME regime does not re-issue a
    transfer, matching the real code's own device-check-before-move.
    `device`/`host` are plain labels (no torch here, no GPU in this
    sandbox) -- what's being proven is the swap COUNT and the
    single-residency invariant, not a real memory transfer.
    """

    def __init__(self, device: str = "cuda", host: str = "cpu"):
        self.device = device
        self.host = host
        self._location: dict[str, str] = {"low_noise": host, "high_noise": host}
        self.transfer_log: list[tuple[str, str, str]] = []  # (expert, from, to)

    def location_of(self, expert_name: str) -> str:
        return self._location[expert_name]

    def ensure_resident(self, required_expert: str) -> None:
        if required_expert not in ("low_noise", "high_noise"):
            raise UnknownRegimeError(required_expert)
        offload_expert = "low_noise" if required_expert == "high_noise" else "high_noise"

        if self._location[offload_expert] == self.device:
            self.transfer_log.append((offload_expert, self.device, self.host))
            self._location[offload_expert] = self.host

        if self._location[required_expert] == self.host:
            self.transfer_log.append((required_expert, self.host, self.device))
            self._location[required_expert] = self.device

    def resident_experts(self) -> set[str]:
        return {name for name, loc in self._location.items() if loc == self.device}

    def transfer_count(self) -> int:
        return len(self.transfer_log)


@dataclass
class TimestepMoEScheduler:
    """Ties the router, the residency manager, and an arbitrary
    per-regime value split together -- the one object a real sampling
    loop would call once per denoising step, matching the real
    `_prepare_model_for_timestep` + the real guide_scale selection line
    as a single combined step."""

    boundary: float
    offload: bool = True
    device: str = "cuda"
    host: str = "cpu"
    router: TimestepMoERouter = field(init=False)
    residency: ExpertResidencyManager = field(init=False)

    def __post_init__(self):
        self.router = TimestepMoERouter(self.boundary)
        self.residency = ExpertResidencyManager(self.device, self.host)

    def step(self, t: float, guide_scale: RegimeSplit[float]) -> tuple[str, float]:
        """Returns (active_expert_name, active_guide_scale) for this
        timestep, performing any needed residency swap along the way
        if offloading is enabled."""
        regime = self.router.regime_for(t)
        if self.offload:
            self.residency.ensure_resident(regime)
        scale = self.router.select(t, guide_scale)
        return regime, scale
