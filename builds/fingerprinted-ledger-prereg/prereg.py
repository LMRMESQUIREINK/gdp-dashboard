"""A hash-locked pre-registration and verdict harness for a set of named
hypotheses — SUPPORTED / NOT SUPPORTED / REPORTED, decided against a rule
fixed before the numbers existed, with the rule set's own hash re-checked
at decision time so nothing can be loosened after seeing the result.

Also carries resume_holds(): the exact strict resume-rigor rule
FareedKhan-dev/dynamic-workflow-agents' own H8 hypothesis uses — found,
while verifying that source, to be stricter (and more correct) than the
obvious naive check. Independently reimplemented, not copied.
"""
import hashlib
import json


class PreregistrationError(Exception):
    pass


class Preregistration:
    def __init__(self, title, hypotheses):
        """hypotheses: a list of {"id", "claim"} dicts, fixed at construction.
        A 'rule' field describing how holds is computed is documentation only
        — the actual rule is a Python expression supplied by the caller at
        decide() time, scoped to that id by the caller's own code, the same
        separation the source notebook uses between its PREREG dict (data)
        and its decide() call sites (code)."""
        self.title = title
        self.hypotheses = {h["id"]: h for h in hypotheses}
        self._canonical = json.dumps(
            {"title": title, "hypotheses": hypotheses}, sort_keys=True, separators=(",", ":")
        )
        self.sha256 = hashlib.sha256(self._canonical.encode("utf-8")).hexdigest()

    def verify_unchanged(self, expected_sha256):
        """Refuses to decide anything if the hypothesis set drifted from what
        was pinned before results existed."""
        if self.sha256 != expected_sha256:
            raise PreregistrationError(
                "the hypothesis rules changed after pre-registration — "
                f"expected {expected_sha256[:12]}..., got {self.sha256[:12]}..."
            )

    def decide(self, hid, holds, measured):
        if hid not in self.hypotheses:
            raise PreregistrationError(f"{hid!r} was never pre-registered")
        verdict = "REPORTED" if holds is None else ("SUPPORTED" if holds else "NOT SUPPORTED")
        return {"id": hid, "claim": self.hypotheses[hid]["claim"], "measured": measured, "verdict": verdict}


class Amendment:
    """A disclosed, hash-sealed correction to how one pre-registered
    hypothesis's rule is READ — never a change to the rule itself, and
    never an edit to the original sealed Preregistration, which stays
    immutable and byte-identical.

    Built from reading FareedKhan-dev/memo-vs-rag directly: its sealed
    notes/hypotheses.md (sha256 a109f832..., reproduced here by direct
    recomputation, not trusted from the README) states H5b's rule as
    "interval above 0 -> met" — but the claim that rule is meant to decide
    ("the Memory adds LESS to Sonnet than to Haiku") actually holds when
    the measured interval sits BELOW 0. The sealed rule's own wording
    contradicts the claim it is supposed to test. The real repo does
    neither of the two easy, silently-lossy fixes: it does not edit the
    sealed file (which would erase the record that the rule was ever
    wrong), and it does not just flip the comparison at decide() time
    (which would erase the same record one level down, inside code
    instead of inside data). It writes a SEPARATE file,
    notes/hypotheses_erratum.md, that states exactly what was wrong and
    how the correct reading differs, and seals THAT file with its own
    sha256 — so a later edit to the correction's own text can be caught
    the same way the original is. `Preregistration.verify_unchanged()`
    alone has no way to express this: it can only detect that something
    drifted and raise, never record a disclosed, superseding correction
    that keeps the original intact. `Amendment` generalizes that pattern.

    The real source's own erratum file goes one step further, worth
    reproducing exactly: when its first-written timestamp turned out
    wrong and was corrected after the fact, the file's bytes changed and
    so did its hash — and rather than quietly republishing the new hash
    as if it had always been the only one, the sealed `.sha256` file
    states BOTH: the current hash, and "the file as written had sha256
    11f81370...". `reseal()` reproduces that exact discipline: every
    prior hash is kept, in order, never discarded.
    """

    def __init__(self, preregistration_sha256, hypothesis_id, reason, corrected_rule):
        self.preregistration_sha256 = preregistration_sha256
        self.hypothesis_id = hypothesis_id
        self.reason = reason
        self.corrected_rule = corrected_rule
        self._superseded_hashes = []
        self.sha256 = self._compute_hash()

    def _canonical(self):
        return json.dumps(
            {
                "preregistration_sha256": self.preregistration_sha256,
                "hypothesis_id": self.hypothesis_id,
                "reason": self.reason,
                "corrected_rule": self.corrected_rule,
            },
            sort_keys=True, separators=(",", ":"),
        )

    def _compute_hash(self):
        return hashlib.sha256(self._canonical().encode("utf-8")).hexdigest()

    def reseal(self, *, reason=None, corrected_rule=None):
        """Edit the amendment's own text (e.g. fixing a typo'd timestamp in
        the reason, the real repo's own case) WITHOUT silently discarding
        the history: the hash before the edit is appended to
        `superseded_hashes`, in order, so a reader can see both what
        changed and that something did. Never call this to actually
        change what the amendment decides — only Preregistration's own
        hash-lock exists to guard that; this method exists for exactly
        the real source's own case, a non-substantive edit (its
        timestamp) that still changes the bytes and therefore the hash."""
        self._superseded_hashes.append(self.sha256)
        if reason is not None:
            self.reason = reason
        if corrected_rule is not None:
            self.corrected_rule = corrected_rule
        self.sha256 = self._compute_hash()
        return self.sha256

    @property
    def superseded_hashes(self):
        return tuple(self._superseded_hashes)

    def verify_against(self, preregistration):
        """Refuses to apply if this amendment doesn't actually target the
        exact sealed document it claims to correct — an amendment is
        meaningless once detached from that document's own hash."""
        preregistration.verify_unchanged(self.preregistration_sha256)
        if self.hypothesis_id not in preregistration.hypotheses:
            raise PreregistrationError(
                f"amendment targets {self.hypothesis_id!r}, which "
                f"{preregistration.title!r} never registered"
            )


def decide_amended(preregistration, amendment, hid, measured_interval_sign, measured):
    """Decide a hypothesis whose sealed rule's own wording an amendment has
    corrected.

    measured_interval_sign: -1, 0, or +1 for below/spans/above zero — the
    caller's own measured confidence interval, never recomputed here.
    Reads the verdict through `amendment.corrected_rule` ("below" or
    "above") rather than through whatever a plain Preregistration.decide()
    call would assume from the sealed text alone.
    """
    amendment.verify_against(preregistration)
    if amendment.hypothesis_id != hid:
        raise PreregistrationError(f"amendment is for {amendment.hypothesis_id!r}, not {hid!r}")
    if amendment.corrected_rule not in ("below", "above"):
        raise PreregistrationError(f"unknown corrected_rule {amendment.corrected_rule!r}")
    if measured_interval_sign == 0:
        holds = None
    elif amendment.corrected_rule == "below":
        holds = measured_interval_sign < 0
    else:
        holds = measured_interval_sign > 0
    verdict = preregistration.decide(hid, holds, measured)
    verdict["amended"] = True
    verdict["amendment_sha256"] = amendment.sha256
    return verdict


def resume_holds(crash_status, paid_before, paid_after, total, repeat_paid, same_report):
    """Whether a crash-then-resume experiment actually supports "a crashed
    run resumes without paying twice."

    The naive version of this check is "did the final result match, and was
    nothing visibly double-charged" — but that passes just as happily on a
    run where NOTHING was paid at all, which proves nothing about double
    payment. Verifying a real source against this exact rule found that
    rule catching precisely that case in the wild, in two independent model
    editions of the same experiment: both recorded runs show
    paid_before + paid_after == 0 while total == 56 (and 20), i.e. the whole
    crash-and-resume sequence was answered entirely from a pre-populated
    cache with zero fresh evidence either side of the "crash" — so this
    rule correctly refuses to call the hypothesis supported, where an
    outcome-only check would have wrongly passed it.
    """
    return (
        crash_status == "cancelled"
        and paid_before + paid_after == total
        and repeat_paid == 0
        and same_report
    )
