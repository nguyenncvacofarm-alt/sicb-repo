# SICB MVP Roadmap v1.1.0
0. Audit live renderer contracts, actual WF2.5 export, exact sheet headers.
1. Foundation: verify Neon pooled/direct connection settings; schema/migrations reviewed separately; secrets outside Git; IDs/audit/versioning/idempotency.
2. Research/evidence: source registry/snapshots/research runs/topics/evidence/claim registry/manual claim review; define reliability/freshness/retention.
3. Intelligence/approval: immutable scoring versions and inputs; Editorial Briefs only; fact/policy gates; API approval and signed dispatch-check.
4. Creative/renderer integration: integrate inspected WF2.5 contract; validate 5-scene Review Hub and 8-scene RADAR; adapter/events/reconciliation; renderer internals unchanged.
5. Feedback/hardening: separate editorial vs creative feedback; evaluation/backtest; test duplicate events, missed callbacks, partial writes, retries, stale locks, terminal states, alerts and restore.
Production gate: WF2.5 mapping confirmed; sheet cannot forge approval; hash/HMAC tested; enums normalized; reconciliation proven; renderer regressions pass.
