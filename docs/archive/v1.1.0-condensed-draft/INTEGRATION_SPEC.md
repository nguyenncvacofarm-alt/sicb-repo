# SICB Integration Specification v1.1.0

## Flow
Discovery → Research Run → Source Snapshot → Evidence/Claim Review → Topic Scoring → Editorial Brief → API human approval → WF2.5 scene production → adapter dispatch-check → existing renderer → events → reconciliation.

## Dispatch check
`POST /v1/jobs/{job_id}/dispatch-check` denies unless API approval is recorded with actor/time; approved payload hash matches; HMAC validates; fact is VERIFIED or NOT_REQUIRED; policy is PASS; lineage exists; target scene validation passes; job is not already dispatched/completed. Return allowed/job_id/hash/version/target/reason_codes/checked_at. Never trust a Sheet cell as approval.

## SICB_OUTBOX
Headers: `SICB_Job_ID, Video_ID, Pipeline_Target, Channel_ID, Editorial_Brief_ID, Research_Run_ID, Source_Snapshot_ID, Topic_ID, Pillar_ID, Angle_ID, Evidence_Confidence, Fact_Verification_Status, Policy_Status, Editorial_Score, Scoring_Version, Payload_Version, Schema_Version, Payload_Hash, Payload_Signature, Approval_ID, Approval_Status, Human_Approval, Adapter_Dispatch_Status, Adapter_Dispatched_At, Adapter_Error_Code, Adapter_Error_Message, Renderer_Status, Renderer_Retry_Count, Renderer_Run_Date, Drive_Link, Renderer_Error_Log, Created_At, Updated_At`.
`Human_Approval` is display-only.

## SICB_SCENES
One row per scene; preserve job/video/target/scene number/role/asset type/duration/prompts/voiceover/character/on-screen text. Creative workflow creates; SICB validates only.

## SICB_EVENTS
Append-only columns: `Event_ID, Producer_Event_Key, Producer, SICB_Job_ID, Video_ID, Pipeline_Target, Event_Type, Event_Status, Event_Payload_JSON, Occurred_At, Received_At, Processed_At, Processing_Status, Processing_Error`.
Event types: RENDER_QUEUED, RENDER_PROGRESS, RENDER_RETRY, RENDER_FAILED, RENDER_SUCCEEDED, DRIVE_UPLOADED, COMPOSE_FAILED.

## Ownership and recovery
SICB owns business/lineage/gates/approval/integrity fields; adapter owns Adapter_*; renderer owns Renderer_*. Producers append events. Reconciliation inserts each event once, updates Neon, retries transient failures, dead-letters permanent failures, and periodically compares active jobs with bridge state. Late events cannot downgrade terminal state.

## Renderer mapping
Review Hub: exactly 5 scenes, durations 4/6/6/4/4; selector fields include duration/video prompt/voiceover/character/on-screen text. Previously inspected selector hardcodes on_screen empty; verify live workflow before patching.
RADAR: 8 roles in canonical order; inspected asset mapping 3 video + 5 image; verify deployed config. Preserve existing production/history sheets, retry/credit, Clips_JSON, compose, GWR and Drive behavior.
WF2.5 mapping remains OPEN pending actual export. Do not invent it.
