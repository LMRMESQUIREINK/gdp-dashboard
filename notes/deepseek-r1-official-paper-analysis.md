# deepseek-ai/DeepSeek-R1 (official repo) analysis

**Source**: a bare GitHub repo link, `https://github.com/deepseek-ai/DeepSeek-R1.git`
— the real, official DeepSeek-AI repo, confirmed genuinely new before
touching anything (distinct from `FareedKhan-dev/train-deepseek-r1`,
the reproduction repo already fully analyzed in an earlier round —
`/notes/deepseek-r1-from-scratch-analysis.md` — and re-declined as a
repeat just one round before this one).

## Measure first

Cloned fresh (`GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1`, commit
`0cf7856`, "fixing a typo"). Real MIT license, copyright DeepSeek 2023.
Four real files: `README.md` (277 lines), `DeepSeek_R1.pdf` (1.3MB, the
real tech report), `LICENSE`, `figures/`. Extracted the PDF directly
with `pdftotext -layout` (1,095 lines) rather than trusted on anyone's
paraphrase of it, including this project's own prior rounds, which had
only ever compared Fareed Khan's reproduction against a third-party
reproduction (`huggingface/open-r1`) — never against DeepSeek's own
primary paper.

## The central finding: a reward-function count mismatch against the primary source

DeepSeek's own paper is precise and narrow about its reward system,
confirmed by reading section 2.2.2 (Reward Modeling) in full: "we
adopt a rule-based reward system that **mainly consists of two types
of rewards**: Accuracy rewards... Format rewards..." — stated for
DeepSeek-R1-Zero. Section 2.3.2 (Reasoning-oriented Reinforcement
Learning) adds exactly one more, for R1's own RL stage only: "we
introduce a language consistency reward during RL training, which is
calculated as the proportion of target language words in the CoT...
we combine the accuracy of reasoning tasks and the reward for language
consistency by directly summing them." Three reward types total,
across the whole real pipeline — never more.

Grepped the full 1,095-line `pdftotext` output directly for `cosine`,
`repetition`, and `reasoning_steps`/`reasoning step` as potential
reward mechanisms: zero hits for any of the three as a named reward
anywhere in the paper (the one `repetition` hit is about decoding
repetition rates during *evaluation*, unrelated to training; the one
`reasoning step` hit is about MCTS node search in the "Unsuccessful
Attempts" section, not a reward function).

Fareed Khan's already-analyzed reproduction (`train-deepseek-r1`)
implements five named reward functions:
`accuracy_reward`/`format_reward`/`reasoning_steps_reward`/
`get_cosine_scaled_reward`/`get_repetition_penalty_reward`. Three of
these — `reasoning_steps`, `cosine_scaled`, `repetition_penalty` — are
not documented anywhere in DeepSeek's own official methodology.
(Separately already confirmed, in an earlier round, that two of these
three match Hugging Face's `open-r1` project character-for-character —
so this isn't a case of the reproduction inventing something
wholesale; it's extending the real pipeline with a third party's
own additions, without ever flagging that departure from the primary
source anywhere in the reproduction's own text.)

A second, smaller finding runs the opposite direction: the paper's own
real third reward, **language consistency**, is never one of the
reproduction's five claimed functions at all. The reproduction doesn't
just add three extra rewards beyond the paper — it also omits the one
real reward the paper documents for exactly the problem (language
mixing) the reproduction's own text explicitly discusses as one of
"Two main problems with R1 Zero."

## Other claims checked directly, not repeated

- GRPO's real advantage formula (Eq. 1-3): the group-relative baseline,
  normalizing each reward by the group's own mean and standard
  deviation rather than a learned critic — matches how this project's
  prior rounds have described GRPO, now confirmed against the primary
  source's own equations rather than a paraphrase.
- The real R1-Zero training template (Table 1): `<think>...</think>
  <answer>...</answer>`, matching what every prior round's reproduction
  analysis already assumed.
- The real cold-start data format (section 2.3.1) is `|special_token|
  <reasoning_process>|special_token|<summary>` — a distinct, two-part
  delimiter scheme for R1's SFT stage, separate from R1-Zero's
  `<think>/<answer>` tags. Noted as a precise detail for any future
  round building directly from the cold-start mechanism, not chased
  further this round.
- Headline benchmark numbers (AIME 2024 pass@1 15.6%→71.0%, cons@64
  86.7%; DeepSeek-R1's 79.8% AIME/97.3% MATH-500 vs. OpenAI-o1-1217;
  the 800K-sample distillation corpus; distilled models get SFT only,
  explicitly no RL stage) — all read directly from the paper's own
  tables, not re-derived or disputed this round.
- The paper's own "Unsuccessful Attempts" section (PRM, MCTS) — a real,
  stated instance of DeepSeek disclosing what didn't work and why,
  credited directly as the same kind of honest-negative-result
  disclosure this project has credited in other sources (the Jev and
  quantum-computing rounds' own honestly-reported negative results).

## Built

Checked `/builds/` first: `content-provenance-check` detects undisclosed
*textual* reuse between two corpora — a different mechanism from
checking whether a reproduction's claimed methodology is actually
documented in its own cited primary source. `self-pitch-fact-check`'s
`check_completeness_claims()` is exactly this shape (an item claimed as
complete/present, checked against an authoritative per-item status
table) — already built, from an unrelated commercial-pitch round.
Extended it rather than building a new tool: added
`DEEPSEEK_R1_CLAIMED_REWARD_FUNCTIONS` and
`DEEPSEEK_R1_PAPER_REWARD_STATUS` fixtures (the real five claimed
functions, the real three documented ones) and a new test class,
`TestCompletenessClaimsDeepSeekR1RewardFunctions`, proving the exact
finding above as a permanent regression test — 3 of 5 claimed reward
functions correctly report `NOT_IN_AUTHORITATIVE_SOURCE`, the other 2
correctly report `MATCHES_CLAIM`, plus the reverse-direction check
that `language_consistency` is a real, documented reward the claimed
list never names. 17/17 tests pass (up from 15). No bug found in this
round's extension, stated plainly rather than manufactured.

## Deliberately not built

A standalone GRPO/reward-function implementation from this primary
source — the reward-function mechanics themselves are already covered
by this project's existing reproduction-analysis work
(`/notes/deepseek-r1-from-scratch-analysis.md`,
`/builds/content-provenance-check/`'s literal-token reuse detector);
re-deriving the GRPO math or benchmark numbers independently, since
nothing here disputes them.
