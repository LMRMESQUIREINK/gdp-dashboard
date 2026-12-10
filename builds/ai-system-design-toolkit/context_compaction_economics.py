"""Context-compaction economics: does shrinking an agent's context
window actually save money?

Source: a bare arXiv link pasted with no accompanying instruction,
pointing at NVIDIA's "You don't need long context" (arXiv 2611.05306,
Peter Belcak, Saurav Muralidharan, Jindong Jiang, Yonggan Fu, Wonmin
Byeon, Hanrong Ye, Ryan Angilly, Ali Taghibakhshi, Shih-Yang Liu, Siru
Ouyang, Greg Heinrich, Pavlo Molchanov, Nov 2026, cs.AI). arxiv.org
itself, and seven independent mirrors/summaries tried in the same
round, all failed with DNS errors from this sandbox -- see
/notes/you-dont-need-long-context-analysis.md for the full list. The
one source that loaded was a detailed third-party reading note (a
GitHub issue), so every specific number below is sourced from THAT one
secondary reading, not independently confirmed against the primary
text -- stated plainly rather than claimed as verified.

The real finding this module generalizes doesn't depend on getting
every one of the paper's own numbers exactly right: it's that the
paper's two cost arguments measure two DIFFERENT things, and per the
one source this round could read, they point in OPPOSITE directions
for at least one tested model.

1. Self-hosted serving cost is genuinely context-length-dependent --
   attention's compute cost per decode token falls as context shrinks,
   so a shorter context (256K -> 16K) measurably raises decode
   throughput on the same GPU hardware (the source's own reported
   3.6x/5.6x/7x figures for GLM 5.2/Kimi K2.6/Qwen 3 Coder Next on
   H100). Under THIS cost model, compaction is a real, structural win.

2. Commercial API list pricing is flat per token, independent of where
   in the context window a token sits -- real dollar cost is just
   (total input tokens x price_in) + (total output tokens x
   price_out), summed across every call a task makes. A compaction
   strategy (the source's "EoCC"/"SAC") trades a shorter context per
   call for MORE total calls, each paying its own resummarization
   overhead. If that overhead outweighs the tokens saved per call,
   TOTAL token volume -- and therefore TOTAL real-dollar cost under
   flat-rate billing -- can go UP even as PEAK context goes DOWN. The
   one source this round could read reports exactly this for one
   model/benchmark pair: GPT 5.6 Sol's real SWE-bench Verified cost
   rising from $167.68 (baseline, full context) to roughly $184-203
   (compacted) under current list pricing -- even though the paper's
   own headline "2.2-8.8x cheaper" framing assumes a hypothetical
   pricing model where price falls with context length, which is how
   self-hosted serving cost behaves, not how commercial per-token
   billing behaves.

`compare_deployment_models()` keeps both computations separate, on
purpose, so a real token-usage profile for a baseline run and a
compacted run can be checked against BOTH deployment shapes -- never
collapsed into one verdict that assumes a self-hosted serving-cost
argument automatically transfers to a flat-rate-billed commercial API,
which per this round's one available source, it does not necessarily
do.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TokenUsage:
    """Total tokens consumed across every call in one task run -- the
    unit real flat-rate API billing actually charges for, as opposed to
    the peak context length any single call used."""

    input_tokens: int
    output_tokens: int
    calls: int
    peak_context_tokens: int

    def __post_init__(self) -> None:
        if self.input_tokens < 0 or self.output_tokens < 0:
            raise ValueError("token counts cannot be negative")
        if self.calls <= 0:
            raise ValueError("calls must be positive")
        if self.peak_context_tokens < 0:
            raise ValueError("peak_context_tokens cannot be negative")


@dataclass(frozen=True)
class FlatRateApiPricing:
    """Real commercial API list pricing: a fixed $/token for input and
    output, independent of context length. This is how OpenAI/
    Anthropic/etc. actually bill -- the price per token does not fall
    just because one particular call's context window happened to be
    short."""

    price_per_input_token: float
    price_per_output_token: float

    def cost(self, usage: TokenUsage) -> float:
        return (
            usage.input_tokens * self.price_per_input_token
            + usage.output_tokens * self.price_per_output_token
        )


@dataclass(frozen=True)
class SelfHostedThroughputModel:
    """A self-hosted serving cost model where decode throughput (and
    therefore real $/token to serve) is context-length-dependent --
    true on GPU-hosted open-weight models, where attention's compute
    cost grows with context length. `throughput_ratio` is decode
    tokens/sec at `short_context_tokens` divided by decode tokens/sec at
    `baseline_context_tokens` (e.g. the source's own reported 3.6x for
    GLM 5.2 going from 256K to 16K on H100) -- shrinking context always
    raises it, per the source's own reported direction, so cost per
    decode token falls by the same ratio."""

    baseline_context_tokens: int
    short_context_tokens: int
    throughput_ratio: float
    base_cost_per_decode_token: float

    def __post_init__(self) -> None:
        if self.throughput_ratio <= 0:
            raise ValueError("throughput_ratio must be positive")
        if self.short_context_tokens > self.baseline_context_tokens:
            raise ValueError(
                "short_context_tokens must not exceed baseline_context_tokens "
                "-- this model only reasons about shrinking context"
            )
        if self.base_cost_per_decode_token < 0:
            raise ValueError("base_cost_per_decode_token cannot be negative")

    def cost_per_decode_token_at(self, context_tokens: int) -> float:
        if context_tokens == self.baseline_context_tokens:
            return self.base_cost_per_decode_token
        if context_tokens == self.short_context_tokens:
            return self.base_cost_per_decode_token / self.throughput_ratio
        raise ValueError(
            f"this model only has throughput data at "
            f"{self.baseline_context_tokens} and {self.short_context_tokens} "
            f"context tokens, not {context_tokens}"
        )

    def cost(self, usage: TokenUsage) -> float:
        per_token = self.cost_per_decode_token_at(usage.peak_context_tokens)
        return usage.output_tokens * per_token


def _direction(delta: float) -> str:
    if delta > 0:
        return "compacted"
    if delta < 0:
        return "baseline"
    return "tie"


@dataclass(frozen=True)
class CompactionComparison:
    baseline_usage: TokenUsage
    compacted_usage: TokenUsage
    flat_rate_baseline_cost: float
    flat_rate_compacted_cost: float
    flat_rate_savings: float  # positive = compaction is cheaper under flat-rate billing
    self_hosted_baseline_cost: float | None
    self_hosted_compacted_cost: float | None
    self_hosted_savings: float | None  # positive = compaction is cheaper self-hosted
    cheaper_under_flat_rate: str  # "baseline" | "compacted" | "tie"
    cheaper_under_self_hosted: str | None


def compare_deployment_models(
    baseline_usage: TokenUsage,
    compacted_usage: TokenUsage,
    flat_rate_pricing: FlatRateApiPricing,
    self_hosted_model: SelfHostedThroughputModel | None = None,
) -> CompactionComparison:
    """Compute whether a compaction strategy is cheaper under real
    flat-rate API billing (where it can go either way, depending on
    whether resummarization overhead outweighs the tokens it saves) and,
    separately, under a self-hosted throughput model (where it is a
    structural win by construction, since cost per decode token falls
    with context length there). The two verdicts are never merged into
    one: a deployment billed by a flat-rate commercial API should never
    be told "this is cheaper" on the strength of a self-hosted
    throughput number that doesn't describe its own billing.
    """
    flat_baseline = flat_rate_pricing.cost(baseline_usage)
    flat_compacted = flat_rate_pricing.cost(compacted_usage)
    flat_savings = flat_baseline - flat_compacted

    self_baseline_cost = self_compacted_cost = self_savings = None
    cheaper_self: str | None = None
    if self_hosted_model is not None:
        self_baseline_cost = self_hosted_model.cost(baseline_usage)
        self_compacted_cost = self_hosted_model.cost(compacted_usage)
        self_savings = self_baseline_cost - self_compacted_cost
        cheaper_self = _direction(self_savings)

    return CompactionComparison(
        baseline_usage=baseline_usage,
        compacted_usage=compacted_usage,
        flat_rate_baseline_cost=flat_baseline,
        flat_rate_compacted_cost=flat_compacted,
        flat_rate_savings=flat_savings,
        self_hosted_baseline_cost=self_baseline_cost,
        self_hosted_compacted_cost=self_compacted_cost,
        self_hosted_savings=self_savings,
        cheaper_under_flat_rate=_direction(flat_savings),
        cheaper_under_self_hosted=cheaper_self,
    )
