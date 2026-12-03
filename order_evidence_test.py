import copy
import importlib.util
from pathlib import Path
import unittest

nearby = Path(__file__).with_name('order_evidence.py')
source = nearby if nearby.exists() else Path(__file__).resolve().parents[1] / 'landing-source/answers/examples/order_evidence.py'
spec = importlib.util.spec_from_file_location('order_evidence', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class OrderEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rows = {r['scenario']: r['record'] for r in module.fixtures()}

    def inspect(self, name):
        return module.inspect_order(self.rows[name])

    def test_approval_is_not_submission(self):
        self.assertEqual(self.inspect('approved_only')['execution_evidence'], 'no_submission_recorded')
        self.assertIsNone(self.inspect('approved_only')['filled_qty'])

    def test_timeout_is_unknown(self):
        self.assertEqual(self.inspect('submission_timed_out')['execution_evidence'], 'unknown')

    def test_acknowledgement_is_not_fill(self):
        self.assertEqual(self.inspect('accepted_not_filled')['execution_evidence'], 'open')
        self.assertEqual(self.inspect('accepted_not_filled')['filled_qty'], '0')

    def test_partial_fill_survives_cancel(self):
        result = self.inspect('canceled_after_partial_fill')
        self.assertEqual(result['execution_evidence'], 'canceled')
        self.assertEqual(result['filled_qty'], '4')

    def test_fill_does_not_prove_authority(self):
        result = self.inspect('denied_but_broker_filled')
        self.assertEqual(result['execution_evidence'], 'filled')
        self.assertIn('broker_activity_without_allowed_decision', result['warnings'])
        self.assertFalse(result['authority_verified'])

    def test_binding_mismatches_cannot_validate_fill(self):
        for field in ('account_id', 'environment', 'client_order_id'):
            row = copy.deepcopy(self.rows['fully_filled'])
            row['broker_order'][field] = 'other'
            result = module.inspect_order(row)
            self.assertEqual(result['execution_evidence'], 'inconsistent_evidence')
            self.assertIsNone(result['filled_qty'])

    def test_status_cannot_contradict_quantity(self):
        self.assertIn('status_quantity_conflict', self.inspect('false_fill_status')['errors'])
        for value in ('-1', '11', 'NaN', 'Infinity', True, None):
            row = copy.deepcopy(self.rows['fully_filled'])
            row['broker_order']['filled_qty'] = value
            self.assertIn('invalid_filled_quantity', module.inspect_order(row)['errors'])

    def test_missing_identity_and_wrong_environment_fail(self):
        row = copy.deepcopy(self.rows['fully_filled'])
        row['agent_id'] = ''
        row['environment'] = 'live'
        result = module.inspect_order(row)
        self.assertIn('missing_agent_id', result['errors'])
        self.assertIn('paper_fixture_required', result['errors'])
        self.assertEqual(result['execution_evidence'], 'inconsistent_evidence')

    def test_record_inspection_does_not_mutate_or_authorize_retry(self):
        for row in self.rows.values():
            before = copy.deepcopy(row)
            result = module.inspect_order(row)
            self.assertEqual(before, row)
            self.assertFalse(result['resubmission_authorized'])
            self.assertFalse(result['authority_verified'])

    def test_unknown_and_missing_broker_fields_fail(self):
        for field in ('id', 'status', 'filled_qty', 'account_id', 'environment', 'client_order_id'):
            row = copy.deepcopy(self.rows['fully_filled'])
            del row['broker_order'][field]
            self.assertTrue(module.inspect_order(row)['errors'], field)


if __name__ == '__main__':
    unittest.main()
