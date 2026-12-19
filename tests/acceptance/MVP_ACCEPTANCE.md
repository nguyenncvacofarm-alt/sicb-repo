# MVP Acceptance Checklist

- [ ] Create research job with idempotency key; same request returns same job.
- [ ] Same idempotency key with changed request returns 409.
- [ ] Source disabled or ToS not approved cannot be ingested.
- [ ] Every signal has source provenance and collected_at.
- [ ] Topic deduplication is channel-scoped and explainable.
- [ ] Opportunity score is deterministic and versioned.
- [ ] Evidence confidence is independent from opportunity score.
- [ ] Fact verification and policy status are separate hard gates.
- [ ] No brief can become approved without a human actor and reason.
- [ ] Brief export writes OUTBOX + SCENES with stable schema version.
- [ ] Review Hub adapter rejects anything other than exactly 5 valid scenes.
- [ ] Vua Nấm adapter rejects anything other than exactly 4 valid scenes with roles hook/mechanism/evidence/takeaway (after OQ-18 is closed).
- [ ] RADAR adapter rejects anything other than exactly 8 valid scenes/roles.
- [ ] Duplicate Video_ID / SICB_Job_ID is rejected or safely reconciled.
- [ ] Adapter never overwrites PROCESSING or SUCCESS renderer rows.
- [ ] Events are append-only and duplicate Event_ID is ignored.
- [ ] Render callbacks preserve lineage IDs.
- [ ] Drive link and final status return to matching OUTBOX row.
- [ ] Editorial and creative feedback are stored as separate layers.
- [ ] No production migration or VPS deployment occurs without approval.

## Added in v1.1
- [ ] SICB never authors scenes; it accepts scenes from any authorized producer and rejects scenes that violate the target template with a specific reason.
- [ ] Each channel maps to exactly one target; a brief or job whose `Pipeline_Target` differs from `channel_targets[Channel_ID]` is denied with `CHANNEL_TARGET_MISMATCH`.
- [ ] `policy_guard_sync` is not `DRIFT` before production dispatch is enabled.
- [ ] Every approval decision, including denied requests, is in `approval_audit_log` with a non-empty reason; `actor_source=system` can never approve.
- [ ] Reconciliation repairs a lost renderer callback, ignores duplicate/late events, and rewrites hand-edited SICB-owned cells and `SICB_SCENES` from Neon (spec 17.6.1).
- [ ] Scenes may only reference claims that belong to the approved brief; a scene with `Stat_Value` must carry `Claim_IDs`.
- [ ] Brief approval and render approval are separate; render cannot be dispatched on brief approval alone.
- [ ] Editing `Human_Approval`, gate columns or `Approval_Signature` on Sheets by hand never produces a dispatch (`dispatch-check` returns `allowed=false`).
- [ ] `Reviewer_Action` on Sheets is only a request: SICB re-validates all gates and writes the result back to its own columns.
- [ ] A claim with `limited` evidence cannot reach `VERIFIED`; a brief with no claim requiring verification gets `NOT_REQUIRED` and can dispatch.
- [ ] Policy status is merged worst-of across brief, claims and scenes.
- [ ] `production_contract.target_duration_sec` equals 24 for `review_hub` (28 for `vua_nam`) and matches the scene durations.
- [ ] Each Sheets column has exactly one writing owner; protected ranges are in place.
- [ ] A missed renderer callback is repaired by `reconcile` and Neon ends in the correct state.
- [ ] `sicb_app` cannot UPDATE/DELETE append-only tables (verified with a real attempt on staging).
- [ ] `tests/contracts` passes in CI.
