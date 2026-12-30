"""Tests for policy/redaction_vault.py -- the Blueprint article's
redaction-by-destination table with a request-scoped PII vault."""
from __future__ import annotations

import unittest

from policy.redaction_vault import (
    Destination,
    FieldPolicy,
    PIICategory,
    PIIVault,
    PseudonymNotFound,
    RedactionAction,
    RedactionTable,
    VaultActionRequiresVault,
    redact_record_for_destination,
)


def build_table() -> RedactionTable:
    table = RedactionTable()
    table.add(FieldPolicy(
        field_name="email", category=PIICategory.EMAIL,
        actions={
            Destination.MODEL: RedactionAction.VAULT,
            Destination.TELEMETRY: RedactionAction.REDACT,
            Destination.EVAL: RedactionAction.REDACT,
        },
    ))
    table.add(FieldPolicy(
        field_name="name", category=PIICategory.NAME,
        actions={
            Destination.MODEL: RedactionAction.PASS_THROUGH,
            Destination.TELEMETRY: RedactionAction.REDACT,
            Destination.EVAL: RedactionAction.PASS_THROUGH,
        },
    ))
    table.add(FieldPolicy(
        field_name="ssn", category=PIICategory.SSN,
        actions={
            # SSN is never recoverable anywhere, even at the MODEL
            # destination where email gets a reversible pseudonym.
            Destination.MODEL: RedactionAction.REDACT,
            Destination.TELEMETRY: RedactionAction.REDACT,
            Destination.EVAL: RedactionAction.REDACT,
        },
    ))
    return table


RECORD = {"email": "alice@example.com", "name": "Alice Smith", "ssn": "123-45-6789"}


class TestRedactByDestination(unittest.TestCase):
    def setUp(self):
        self.table = build_table()

    def test_model_destination_vaults_email_passes_name_redacts_ssn(self):
        vault = PIIVault(request_id="req-001")
        result = redact_record_for_destination(RECORD, self.table, Destination.MODEL, vault=vault)
        self.assertNotEqual(result["email"], RECORD["email"])
        self.assertTrue(result["email"].startswith("[PII:EMAIL:"))
        self.assertEqual(result["name"], "Alice Smith")
        self.assertEqual(result["ssn"], "[REDACTED:SSN]")

    def test_telemetry_destination_redacts_email_and_name_both_irreversibly(self):
        result = redact_record_for_destination(RECORD, self.table, Destination.TELEMETRY)
        self.assertEqual(result["email"], "[REDACTED:EMAIL]")
        self.assertEqual(result["name"], "[REDACTED:NAME]")
        self.assertEqual(result["ssn"], "[REDACTED:SSN]")
        # no vault token of any kind should appear -- telemetry gets a
        # completely different treatment of the same field than MODEL does
        self.assertNotIn("[PII:", result["email"])

    def test_eval_destination_passes_name_but_still_redacts_email_and_ssn(self):
        result = redact_record_for_destination(RECORD, self.table, Destination.EVAL)
        self.assertEqual(result["name"], "Alice Smith")
        self.assertEqual(result["email"], "[REDACTED:EMAIL]")
        self.assertEqual(result["ssn"], "[REDACTED:SSN]")

    def test_the_vaulted_token_resolves_back_to_the_real_value(self):
        vault = PIIVault(request_id="req-002")
        result = redact_record_for_destination(RECORD, self.table, Destination.MODEL, vault=vault)
        self.assertEqual(vault.resolve(result["email"]), "alice@example.com")

    def test_a_different_vault_instance_cannot_resolve_another_requests_token(self):
        vault_a = PIIVault(request_id="req-A")
        result = redact_record_for_destination(RECORD, self.table, Destination.MODEL, vault=vault_a)
        token = result["email"]

        vault_b = PIIVault(request_id="req-B")
        with self.assertRaises(PseudonymNotFound):
            vault_b.resolve(token)
        # the original vault still resolves it fine -- the failure is
        # specific to the wrong vault, not a general breakage
        self.assertEqual(vault_a.resolve(token), "alice@example.com")

    def test_vault_action_with_no_vault_supplied_raises(self):
        with self.assertRaises(VaultActionRequiresVault) as ctx:
            redact_record_for_destination(RECORD, self.table, Destination.MODEL, vault=None)
        self.assertEqual(ctx.exception.field_name, "email")

    def test_an_unclassified_field_defaults_to_redact_at_every_destination(self):
        record_with_extra = dict(RECORD, phone_number="555-0100")
        for destination in Destination:
            vault = PIIVault(request_id=f"req-{destination.value}")
            result = redact_record_for_destination(record_with_extra, self.table, destination, vault=vault)
            self.assertEqual(result["phone_number"], "[REDACTED:UNKNOWN]")

    def test_resolving_an_unminted_token_in_the_same_vault_also_fails(self):
        vault = PIIVault(request_id="req-003")
        with self.assertRaises(PseudonymNotFound):
            vault.resolve("[PII:EMAIL:req-003:999]")

    def test_two_vaulted_fields_in_the_same_request_get_distinct_tokens(self):
        table = RedactionTable()
        table.add(FieldPolicy(
            field_name="email", category=PIICategory.EMAIL,
            actions={Destination.MODEL: RedactionAction.VAULT},
        ))
        table.add(FieldPolicy(
            field_name="phone", category=PIICategory.PHONE,
            actions={Destination.MODEL: RedactionAction.VAULT},
        ))
        vault = PIIVault(request_id="req-004")
        result = redact_record_for_destination(
            {"email": "a@b.com", "phone": "555-0100"}, table, Destination.MODEL, vault=vault,
        )
        self.assertNotEqual(result["email"], result["phone"])
        self.assertEqual(vault.resolve(result["email"]), "a@b.com")
        self.assertEqual(vault.resolve(result["phone"]), "555-0100")


if __name__ == "__main__":
    unittest.main()
