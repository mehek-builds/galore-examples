# Galore trading-agent examples

First-party educational reference code from [Galore](https://trygalore.com/). These are the same public downloads served on trygalore.com. They are not a third-party endorsement, a Galore Gate SDK or a live trading system.

## Run locally

Python 3.10 or later, standard library only. No package installation, credentials, network requests or broker orders.

```sh
python3 pre_trade_check.py
python3 order_retry_journal.py
python3 order_retry_journal_test.py
python3 order_evidence.py
python3 order_evidence_test.py
```

The pre-trade example prints fourteen hypothetical decisions. The SQLite journal prints thirteen scenarios and its test file runs twelve behavior checks, including concurrent writers, restart recovery, payload conflicts, revoked permissions and terminal outcome transitions. The read-only evidence inspector prints ten scenarios and its test file runs ten behavior checks. It separates a recorded permission decision from submission and fill evidence, rejects inconsistent account/order records and never authorizes another order. Expected JSON outputs are included.

## Reproducible checks

The public example workflow runs twelve retry checks and ten evidence checks, and compares all three programs with their published JSON outputs on Python 3.10 and 3.13. [View actual run results](https://github.com/mehek-builds/galore-examples/actions/workflows/examples.yml). Passing these local examples does not certify the Galore Gate service or live broker execution.

## What to inspect

- [Fail-closed pre-trade checks](https://trygalore.com/learn/pre-trade-check-python): reject unavailable account state, invalid values and mismatched or expired permissions.
- [Order retries and revoked permissions](https://trygalore.com/learn/prevent-duplicate-trading-orders): persist one intended order, keep unknown outcomes unresolved, and recheck permission before a local dispatch claim.
- [Approved but not filled](https://trygalore.com/learn/trade-approved-but-not-filled): inspect paper records without contacting a broker or resubmitting an order.
- [Evaluate a Gate paper pilot](https://trygalore.com/developers/evaluate-pre-trade-gateway): separate integration surfaces, acceptance criteria and pricing questions.
- [Compare integration approaches](https://trygalore.com/compare/pre-trade-tools): distinguish a permission gateway, a self-hosted risk system, a policy verdict and a broker API.
- [Galore integration scope](https://trygalore.com/developers): current recorded Gate execution evidence is Alpaca paper trading. The separate public paper-account API is a different surface.

## Boundaries

The caller, clock and supplied account evidence are trusted inputs. These examples implement no authentication, broker connection, financial exposure reservation, live execution or complete production risk engine. The SQLite audit table is not an immutable archive. A local database transaction does not establish exactly-once execution at a broker. Read each guide before adapting the code.

Galore checks orders supplied by an agent; it does not choose investments. Additional broker support, live execution and proposed cover require separate evidence and terms. Request the actual integration contract before connecting an account.

This repository mirrors public educational downloads. It contains no private Galore application source or account data.
