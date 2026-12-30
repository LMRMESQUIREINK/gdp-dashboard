"""The redaction-by-destination table with a request-scoped PII vault --
from "A Blueprint for Production Agentic AI Systems in the Enterprise"
(Natarajan Selvaraj), the third of this round's three next-moves on
`policy/execution_ledger.py`'s own round (see
/notes/okf-rag-agentic-bundle-analysis.md). Ties into the project's
existing `/builds/html-ai-sanitizer/` work only by neighborhood, not by
mechanism: that module hides whole HTML elements/subtrees before an
extraction ever reads them (document-structure concealment). This
module redacts named FIELDS of an already-structured record (the
article's own domain: a session's known PII fields -- email, name,
SSN -- going to one of several different downstream destinations), and
each field's action can differ by destination, independent of whether
that field even looks like free text. The two are complementary layers
in a real pipeline, never a replacement for each other.

The article's own real distinction, implemented literally: a single
field's value can be treated completely differently depending on WHERE
it's headed --

- `PASS_THROUGH` -- the destination is cleared to see the real value
  (e.g. a customer's own name, going into the MODEL prompt it asked
  about itself).
- `REDACT` -- an irreversible, static replacement (e.g. a SSN, which
  should never reach any destination in recoverable form).
- `VAULT` -- a reversible pseudonym, resolvable ONLY by a component
  that holds the specific `PIIVault` instance for THIS request. The
  model (or telemetry sink, or eval harness) only ever sees the
  pseudonym token; resolving it back to the real value is an object-
  capability property, not a permission check -- whoever doesn't hold
  the vault instance structurally cannot resolve anything, the same
  "enforced outside the model, never by asking it to be careful"
  discipline `write_tiers.guard_write()` applies to committing writes.

An unclassified field -- one the table has no policy for at all --
fails toward REDACT for every destination, the same "fail toward MORE
friction/restriction, never less" rule `write_tiers.classify_tier()`
applies to an unmatched write.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Destination(str, Enum):
    MODEL = "model"           # goes into an LLM prompt
    TELEMETRY = "telemetry"   # logs, traces, observability
    EVAL = "eval"             # offline evaluation / regression datasets


class PIICategory(str, Enum):
    EMAIL = "email"
    PHONE = "phone"
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    NAME = "name"
    UNKNOWN = "unknown"   # the fail-safe category for an unclassified field


class RedactionAction(str, Enum):
    PASS_THROUGH = "pass_through"
    REDACT = "redact"
    VAULT = "vault"


@dataclass(frozen=True)
class FieldPolicy:
    field_name: str
    category: PIICategory
    actions: dict[Destination, RedactionAction] = field(default_factory=dict)


@dataclass
class RedactionTable:
    """field_name -> FieldPolicy. A field with no entry here is treated
    as UNKNOWN/REDACT at every destination -- never silently passed
    through just because nobody got around to classifying it."""
    policies: dict[str, FieldPolicy] = field(default_factory=dict)

    def add(self, policy: FieldPolicy) -> None:
        self.policies[policy.field_name] = policy

    def action_for(self, field_name: str, destination: Destination) -> RedactionAction:
        policy = self.policies.get(field_name)
        if policy is None:
            return RedactionAction.REDACT
        return policy.actions.get(destination, RedactionAction.REDACT)

    def category_for(self, field_name: str) -> PIICategory:
        policy = self.policies.get(field_name)
        return policy.category if policy is not None else PIICategory.UNKNOWN


class PseudonymNotFound(ValueError):
    def __init__(self, token: str) -> None:
        super().__init__(f"no such pseudonym in this vault: {token}")
        self.token = token


class VaultActionRequiresVault(ValueError):
    def __init__(self, field_name: str) -> None:
        super().__init__(
            f"field {field_name!r} requires the VAULT action but no PIIVault "
            f"was supplied to redact_record_for_destination()"
        )
        self.field_name = field_name


@dataclass
class VaultEntry:
    token: str
    real_value: str
    field_name: str
    category: PIICategory


class PIIVault:
    """Request-scoped by construction: each instance holds only the
    tokens it minted itself, in its own dict, so a token minted by one
    request's vault is structurally unresolvable through a DIFFERENT
    request's vault instance, even if the token strings happened to
    collide -- no cross-request lookup path exists to even attempt."""

    def __init__(self, request_id: str) -> None:
        self.request_id = request_id
        self._entries: dict[str, VaultEntry] = {}
        self._counter = 0

    def vault(self, field_name: str, category: PIICategory, real_value: str) -> str:
        self._counter += 1
        token = f"[PII:{category.value.upper()}:{self.request_id[:8]}:{self._counter}]"
        self._entries[token] = VaultEntry(
            token=token, real_value=real_value, field_name=field_name, category=category,
        )
        return token

    def resolve(self, token: str) -> str:
        entry = self._entries.get(token)
        if entry is None:
            raise PseudonymNotFound(token)
        return entry.real_value


def redact_record_for_destination(record: dict[str, str], table: RedactionTable,
                                   destination: Destination,
                                   vault: Optional[PIIVault] = None) -> dict[str, str]:
    """Applies the table's per-field, per-destination action to every
    field in `record`. A VAULT action with no `vault` supplied raises
    rather than silently downgrading to a static REDACT -- the caller
    asked for a reversible pseudonym and must actually provide
    somewhere for it to live."""
    result: dict[str, str] = {}
    for field_name, value in record.items():
        action = table.action_for(field_name, destination)
        category = table.category_for(field_name)
        if action == RedactionAction.PASS_THROUGH:
            result[field_name] = value
        elif action == RedactionAction.REDACT:
            result[field_name] = f"[REDACTED:{category.value.upper()}]"
        elif action == RedactionAction.VAULT:
            if vault is None:
                raise VaultActionRequiresVault(field_name)
            result[field_name] = vault.vault(field_name, category, value)
    return result
