# Galore trading-agent examples

> **Galore runs live with real money.** Add `https://connect.trygalore.com/mcp` to Claude, ChatGPT or any MCP client and sign in. Every trade your AI sends is checked against rules you approved before it reaches your brokerage. Supported: Alpaca, Robinhood, Interactive Brokers, Kalshi and Polymarket. Start at [trygalore.com](https://trygalore.com/) or read the [MCP server docs](https://trygalore.com/developers/mcp).

First-party educational reference code from [Galore](https://trygalore.com/). These are the same public downloads served on trygalore.com. They are teaching code, not the live Galore service.

## Galore Gate: contract and software evidence

Galore is broker-independent infrastructure for customer-reviewed trading permissions, checks on routed AI agent orders and records linked to broker outcomes. An MCP-capable AI tool or an application adapter can supply a proposed order through an agreed integration. Existing chat-broker connector reviews remain review-only, with the original provider retaining confirmation and execution.

The actual Gate runtime is separate from the educational Python programs in this repository:

- [Gate evaluation and availability](https://trygalore.com/developers/gate-evaluation): version 0.1.0-eval.1, with 26 HTTP/MCP scenario checks and 447 component/regression checks reported by Galore. These use synthetic actors, prices and an in-process broker.
- [Complete versioned Gate integration contract](https://trygalore.com/developers/gate-integration-contract): account and actor binding, member confirmation, tool input/output schemas, retries, errors and limits.
- [Machine-readable contract](https://trygalore.com/releases/galore-gate-evaluation/0.1.0-eval.1/integration-contract.json) and [captured evaluation results](https://trygalore.com/releases/galore-gate-evaluation/0.1.0-eval.1/verification.json).
- [Broker and AI-tool integration paths](https://trygalore.com/developers/broker-and-ai-tool-integration): distinguish a review-only chat handoff from a Gate broker adapter.

The [runnable Gate evaluator and tests](https://github.com/mehek-builds/galore-gate-evaluation) and [versioned package](https://trygalore.com/releases/galore-gate-evaluation/0.1.0-eval.1/galore-gate-evaluation-0.1.0-eval.1.tgz) are public. The package retains its UNLICENSED designation and does not assert an open-source license grant. Public source and captured checks do not independently certify production reliability. Recorded broker-connected execution evidence is Alpaca paper trading. A self-service live-broker SDK, per-account Gate tariff, arbitrary broker certification and immutable external audit archive are not established by these downloads.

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
- [Galore MCP server](https://trygalore.com/developers/mcp): the live service at `https://connect.trygalore.com/mcp`, with real money on Alpaca, Robinhood, Interactive Brokers, Kalshi and Polymarket.

## Boundaries

The caller, clock and supplied account evidence are trusted inputs. These examples implement no authentication, broker connection, financial exposure reservation, live execution or complete production risk engine. The SQLite audit table is not an immutable archive. A local database transaction does not establish exactly-once execution at a broker. Read each guide before adapting the code.

Galore checks orders supplied by an agent; it does not choose investments. These examples are for learning. To trade live, connect your AI to `https://connect.trygalore.com/mcp` and sign in.

This repository mirrors public educational downloads. It contains no private Galore application source or account data.
