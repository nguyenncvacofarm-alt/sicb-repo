# SICB ↔ n8n / Render Integration Specification

**Version:** 1.0 · **Status:** locked for adapter implementation, pending dry-run against live Sheets.

## 1. Topology

SICB API/worker ↔ Neon (business state)  
SICB → Google Sheets `SICB_RENDER_BRIDGE` → n8n adapter → existing renderer sheets → existing render workflow  
n8n render callbacks → `SICB_EVENTS` + SICB callback API → Neon

Sheets is the operational hand-off interface. Neon remains authoritative for SICB business state and approval decisions.

## 2. Bridge tabs
See exact header order in `contracts/sheets/`.

### SICB_OUTBOX
One row per render job. Key: `SICB_Job_ID`; unique production correlation key: `Video_ID`.
SICB writes the brief, gate results and approval. Adapter writes dispatch status. Renderer callback writes render state, final link and error summary.

### SICB_SCENES
One row per scene. Composite uniqueness: (`SICB_Job_ID`, `Scene_No`). Do not pack all scenes into a single JSON cell.
For Review Hub: exactly 5 scenes and durations `4,6,6,4,4`.
For RADAR: exactly 8 scenes with role order configured in the RADAR workflow. Scene asset type controls which prompt fields are required.

### SICB_EVENTS
Append-only. Deterministic `Event_ID`; duplicate events must be ignored. Event types:
`DISPATCHED`, `RENDER_PROGRESS`, `RENDER_RETRY`, `RENDER_FAILED`, `RENDER_SUCCEEDED`, `DRIVE_UPLOADED`, `COMPOSE_FAILED`.

## 3. Dispatch gates (all required)
- `Human_Approval = APPROVED`
- `Evidence_Confidence >= configured threshold`
- `Fact_Verification_Status = VERIFIED`
- `Policy_Status = PASS`
- `Scene_Validation_Status = PASS`
- `Video_ID` and `SICB_Job_ID` are unique and non-empty
- `Pipeline_Target` is one of `review_hub`, `radar`
- payload schema version supported

Never treat an opportunity score as a substitute for evidence confidence. Never treat policy PASS as fact VERIFIED.

## 4. Review Hub mapping
- Target sheet: existing `PRODUCTION_WIDE` in Review Hub spreadsheet.
- Exactly 5 scenes.
- Preserve current columns and update logic keyed by `Video_ID`.
- Map scene fields to `S1..S5` fields: `S#_Duration`, `S#_Video_Prompt`, `S#_Voiceover`, `S#_Char_Names`, `S#_OnScreen_Text`.
- The current selector should be patched to read `S#_OnScreen_Text` rather than emitting an empty string when a value exists.
- Preserve lineage metadata in selector output through all nodes.

## 5. RADAR mapping
- Target sheet: existing `PRODUCTION_WIDE` in RADAR spreadsheet.
- Exactly 8 scenes; role plan is `hook,context,data,mechanism,explain,impact,angle,takeaway`.
- Map scene role, voiceover, prompt slots, stat value and stat label to the existing `S#_*` columns.
- Preserve lineage metadata through selector and completion event path.

## 6. Insertion points
### Input adapter
In each branch, insert after branch config and before existing `Đọc PRODUCTION_WIDE`:
1. Read eligible `SICB_OUTBOX`.
2. Read matching `SICB_SCENES`.
3. Filter by target and all approval/evidence/fact/policy gates.
4. Validate target-specific scene contract.
5. Map to existing `PRODUCTION_WIDE` schema.
6. Upsert by `Video_ID`; never overwrite `PROCESSING` or `SUCCESS`.
7. Mark OUTBOX `DISPATCHED` and append event.

### Output adapter
After existing progress/completion/error update nodes:
- append deterministic event to `SICB_EVENTS`;
- update matching OUTBOX row by `SICB_Job_ID`;
- callback SICB API where configured.
Events must carry lineage keys. Do not rely on a selector field that was discarded earlier.

## 7. Lineage columns
Add to the existing production sheets and downstream history/post queue where possible:
`SICB_Job_ID`, `Editorial_Brief_ID`, `Research_Run_ID`, `Source_Snapshot_ID`, `Topic_ID`, `Pillar_ID`, `Angle_ID`, `Channel_ID`, `Evidence_Confidence`, `Fact_Verification_Status`, `Policy_Status`, `Editorial_Score`, `Scoring_Version`, `Payload_Version`.

## 8. Idempotency and concurrency
Google Sheets does not provide multi-tab transactions. Use one logical writer per job, sequential writes, deterministic event IDs and duplicate checks. Use `Video_ID` for renderer row matching and `SICB_Job_ID` for bridge correlation. A PROCESSING lock in an existing workflow is local to that pipeline/sheet; do not assume it is a global cross-pipeline lock.

## 9. Rollout
1. Create bridge spreadsheet and headers.
2. Add lineage columns to existing production tabs without deleting/renaming existing columns.
3. Implement adapter in a copied/staging workflow.
4. Run validation-only dry-run; no writes to production tabs.
5. Run one approved test job per target in staging.
6. Verify progress, failure, retry, completion, Drive link and lineage.
7. Enable production dispatch behind a feature flag.
8. Keep rollback path: disable adapter dispatch; existing manual workflow remains usable.

## 10. Known integration caveats
- Review Hub selector currently hardcodes `on_screen: ''`; patch is needed if using on-screen text.
- Ensure selector outputs carry lineage metadata; otherwise callbacks lose correlation.
- Use append-or-update if available in installed n8n Google Sheets node; otherwise read-by-key then update/append.
- Do not split workflows in this integration phase.
