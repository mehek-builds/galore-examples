"""Behavior checks for the public, local-only SQLite example."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import importlib.util
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

source = Path(__file__).resolve().with_name("order_retry_journal.py")
if not source.exists():
    source = Path(__file__).resolve().parents[1] / "landing-source/answers/examples/order_retry_journal.py"
spec = importlib.util.spec_from_file_location("order_retry_journal", source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.path = str(Path(self.temp.name) / "journal.sqlite")
        self.j = module.Journal(self.path)
        self.intent = module.Intent("account", "agent", "EXAMPLE", 2, 10000)
        self.j.create_permission("permission", "account", "agent", 100)

    def tearDown(self):
        self.j.close()
        self.temp.cleanup()

    def reserve(self, key="order", intent=None, now=10):
        return self.j.reserve(key, "permission", intent or self.intent, now=now)

    def test_timeout_never_grants_a_second_dispatch(self):
        self.assertEqual(self.reserve(), "reserved_for_simulation")
        self.assertEqual(self.j.claim_dispatch("order", now=10), "dispatch_once_for_simulation")
        self.assertEqual(self.reserve(), "reconcile_required")
        self.assertEqual(self.j.claim_dispatch("order", now=11), "reconcile_required")

    def test_crash_after_dispatch_claim_survives_reopen(self):
        self.reserve()
        self.j.claim_dispatch("order", now=10)
        self.j.close()
        self.j = module.Journal(self.path)
        self.assertEqual(self.reserve(), "reconcile_required")
        self.assertEqual(self.j.claim_dispatch("order", now=12), "reconcile_required")

    def test_payload_changes_and_other_permissions_conflict(self):
        self.reserve()
        for field, value in [("account", "other"), ("agent", "other"), ("symbol", "OTHER"),
                             ("quantity", 3), ("limit_cents", 10001)]:
            with self.subTest(field=field):
                self.assertEqual(self.reserve(intent=replace(self.intent, **{field: value})), "idempotency_conflict")
        self.assertEqual(self.j.reserve("order", "other", self.intent, now=10), "idempotency_conflict")

    def test_revoke_between_reserve_and_claim_blocks_dispatch(self):
        self.reserve()
        self.j.revoke("permission")
        self.assertEqual(self.j.claim_dispatch("order", now=11), "permission_revoked")
        self.assertEqual(self.reserve("new-order"), "permission_revoked")
        self.assertNotEqual(self.j.claim_dispatch("order", now=11), "dispatch_once_for_simulation")

    def test_expiry_is_checked_again_at_dispatch(self):
        self.reserve(now=99)
        self.assertEqual(self.j.claim_dispatch("order", now=100), "permission_expired")
        self.assertEqual(self.reserve("new-order", now=100), "permission_expired")

    def test_unknown_and_wrong_identity_never_reserve(self):
        self.assertEqual(self.j.reserve("order", "missing", self.intent, now=10), "permission_unknown")
        self.assertEqual(self.reserve(intent=replace(self.intent, agent="other")), "identity_mismatch")
        self.assertEqual(self.j.db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], 0)

    def test_invalid_values_fail_closed(self):
        for value in [True, False, 1.0, "2", 0, -1, 10**13]:
            with self.subTest(value=value):
                self.assertEqual(self.reserve(intent=replace(self.intent, quantity=value)), "invalid_intent")
                self.assertEqual(self.reserve(intent=replace(self.intent, limit_cents=value)), "invalid_intent")
        self.assertEqual(self.reserve(now=True), "invalid_intent")
        self.assertEqual(self.reserve(key=""), "invalid_intent")

    def test_concurrent_writers_get_only_one_reservation_and_dispatch_claim(self):
        def reserve(_):
            journal = module.Journal(self.path)
            try:
                return journal.reserve("shared", "permission", self.intent, now=10)
            finally:
                journal.close()
        def claim(_):
            journal = module.Journal(self.path)
            try:
                return journal.claim_dispatch("shared", now=10)
            finally:
                journal.close()
        with ThreadPoolExecutor(max_workers=4) as executor:
            reserved = list(executor.map(reserve, range(8)))
            claimed = list(executor.map(claim, range(8)))
        self.assertEqual(reserved.count("reserved_for_simulation"), 1)
        self.assertEqual(claimed.count("dispatch_once_for_simulation"), 1)

    def test_a_revoked_permission_cannot_be_recreated_by_upsert(self):
        self.j.revoke("permission")
        with self.assertRaises(sqlite3.IntegrityError):
            self.j.create_permission("permission", "account", "agent", 1000)
        self.assertEqual(self.reserve(), "permission_revoked")

    def test_audit_update_delete_and_partial_transaction_are_rejected(self):
        for sql in ["UPDATE audit SET event='changed'", "DELETE FROM audit"]:
            with self.assertRaises(sqlite3.IntegrityError):
                self.j.db.execute(sql)
        before = self.j.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
        with self.assertRaises(RuntimeError):
            with self.j.transaction():
                self.j.event("order", "uncommitted")
                raise RuntimeError("synthetic interrupted transaction")
        self.assertEqual(self.j.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0], before)

    def test_acknowledgement_is_not_fill_and_terminal_outcomes_cannot_change(self):
        self.reserve()
        with self.assertRaises(ValueError):
            self.j.record_outcome("order", "FILLED")
        self.j.claim_dispatch("order", now=10)
        self.j.record_outcome("order", "ACKNOWLEDGED")
        self.assertEqual(self.j.db.execute("SELECT state FROM attempts").fetchone()[0], "ACKNOWLEDGED")
        self.j.record_outcome("order", "FILLED")
        self.j.record_outcome("order", "FILLED")
        with self.assertRaises(ValueError):
            self.j.record_outcome("order", "REJECTED")
        self.assertEqual(self.reserve(), "already_recorded")

    def test_published_scenarios_are_reproducible_and_make_no_broker_requests(self):
        first = module.scenarios()
        self.assertEqual(first, module.scenarios())
        self.assertEqual(first["broker_requests"], 0)
        self.assertEqual(len(first["results"]), 13)
        self.assertEqual(first["dispatch_claims_for_simulation"], 1)
        self.assertEqual(sum(r["result"] == "dispatch_once_for_simulation" for r in first["results"]), 1)


if __name__ == "__main__":
    unittest.main()
