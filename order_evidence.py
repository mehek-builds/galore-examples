"""Read-only educational order evidence check. No credentials or broker calls.

Input is a trusted local fixture, not authenticated proof. This is not Gate code,
production reconciliation, a risk check, or permission to submit another order.
"""
import json
import sys
from decimal import Decimal, InvalidOperation


def inspect_order(record):
    """Keep a check decision separate from validated broker outcome evidence."""
    errors = []
    required = ('account_id', 'agent_id', 'permission_id', 'operation_id')
    for key in required:
        if not isinstance(record.get(key), str) or not record[key].strip():
            errors.append('missing_' + key)
    if record.get('environment') != 'paper':
        errors.append('paper_fixture_required')
    if type(record.get('permission_version')) is not int or record['permission_version'] < 1:
        errors.append('invalid_permission_version')
    decision = record.get('decision')
    if decision not in ('allow', 'deny', 'hold'):
        errors.append('invalid_decision')
    if type(record.get('submission_attempted')) is not bool:
        errors.append('invalid_submission_flag')
    try:
        qty = Decimal(record['requested_qty'])
        if not isinstance(record['requested_qty'], str) or not qty.is_finite() or qty <= 0:
            raise ValueError()
    except (KeyError, TypeError, InvalidOperation, ValueError):
        qty = Decimal(0)
        errors.append('invalid_requested_quantity')
    broker = record.get('broker_order')
    execution = 'unknown' if record.get('submission_attempted') else 'no_submission_recorded'
    filled = None
    if broker is not None:
        if not isinstance(broker, dict):
            errors.append('invalid_broker_record')
        else:
            for field, expected in (('account_id', record.get('account_id')),
                                    ('environment', record.get('environment')),
                                    ('client_order_id', record.get('operation_id'))):
                if broker.get(field) != expected:
                    errors.append('broker_' + field + '_mismatch')
            if not isinstance(broker.get('id'), str) or not broker['id'].strip():
                errors.append('missing_broker_order_id')
            if record.get('submission_attempted') is not True:
                errors.append('broker_record_without_submission')
            status = broker.get('status')
            try:
                filled = Decimal(broker['filled_qty'])
                if not isinstance(broker['filled_qty'], str) or not filled.is_finite() or not 0 <= filled <= qty:
                    raise ValueError()
            except (KeyError, TypeError, InvalidOperation, ValueError):
                filled = None
                errors.append('invalid_filled_quantity')
            if status not in ('new', 'partially_filled', 'filled', 'rejected', 'canceled', 'expired'):
                errors.append('unsupported_broker_status')
            elif filled is not None:
                if ((status in ('new', 'rejected') and filled != 0)
                    or (status == 'partially_filled' and not 0 < filled < qty)
                    or (status == 'filled' and filled != qty)
                    or (status in ('canceled', 'expired') and filled == qty)):
                    errors.append('status_quantity_conflict')
                execution = {'new': 'open', 'partially_filled': 'partial', 'filled': 'filled',
                             'rejected': 'rejected', 'canceled': 'canceled', 'expired': 'expired'}[status]
    warnings = []
    if broker is not None and decision != 'allow':
        warnings.append('broker_activity_without_allowed_decision')
    if errors:
        execution = 'inconsistent_evidence'
        filled = None
    return {'recorded_decision': decision, 'execution_evidence': execution,
            'filled_qty': str(filled) if filled is not None else None,
            'errors': errors, 'warnings': warnings,
            'authority_verified': False, 'resubmission_authorized': False}


def fixtures():
    def case(name, *, attempted=True, status=None, filled='0', decision='allow', **changes):
        r = dict(environment='paper', account_id='paper-demo', agent_id='agent-demo',
                 permission_id='permission-demo', permission_version=1,
                 operation_id='operation-demo', requested_qty='10', decision=decision,
                 submission_attempted=attempted, broker_order=None)
        if status:
            r['broker_order'] = dict(id='broker-demo', client_order_id='operation-demo',
                                    account_id='paper-demo', environment='paper',
                                    status=status, filled_qty=filled)
        r.update(changes)
        return {'scenario': name, 'record': r}
    rows = [case('approved_only', attempted=False), case('submission_timed_out'),
            case('accepted_not_filled', status='new'),
            case('partial_fill', status='partially_filled', filled='4'),
            case('fully_filled', status='filled', filled='10'),
            case('broker_rejected', status='rejected'),
            case('canceled_after_partial_fill', status='canceled', filled='4'),
            case('denied_but_broker_filled', status='filled', filled='10', decision='deny'),
            case('wrong_account', status='filled', filled='10'),
            case('false_fill_status', status='filled', filled='0')]
    rows[8]['record']['broker_order']['account_id'] = 'different-paper-account'
    return rows


if __name__ == '__main__':
    if len(sys.argv) == 2:
        with open(sys.argv[1], encoding='utf-8') as f:
            print(json.dumps(inspect_order(json.load(f)), indent=2))
    elif len(sys.argv) == 1:
        print(json.dumps({'kind': 'synthetic_read_only_evidence_checks',
                          'results': [{'scenario': r['scenario'], **inspect_order(r['record'])}
                                      for r in fixtures()]}, indent=2))
    else:
        raise SystemExit('Usage: python3 order_evidence.py [local-record.json]')
