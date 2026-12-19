# SICB Technical Specification v1.1.0

SICB discovers audience/topic signals, researches sources, manages evidence and claims, scores opportunities, produces Editorial Briefs, and controls approval/dispatch lineage.

## Non-goals
SICB does not generate scripts/scenes in MVP, replace Review Hub/RADAR, host PostgreSQL/Redis on the current VPS, or accept Sheets edits as approval.

## Architecture
Neon PostgreSQL is authoritative business state; Google Sheets `SICB_RENDER_BRIDGE` is operational bridge; Google Drive stores snapshots/artefacts; VPS runs lightweight API/worker; existing WF2.5/creative workflow produces script/scenes after approved brief; existing Review Hub/RADAR render.

## Lifecycle
Discovery → Research → Evidence/Claim Review → Scoring → Editorial Brief → API approval → WF2.5 scenes → dispatch-check → renderer → events → reconciliation → feedback.

## Gates
Fact must be VERIFIED or NOT_REQUIRED; policy PASS; approval API-recorded APPROVED; lineage, scene contract, payload hash/HMAC all valid.

## Renderer
Review Hub: 5 scenes, 4/6/6/4/4 sec (24 sec). RADAR: 8 roles hook/context/data/mechanism/explain/impact/angle/takeaway; inspected asset mapping 3 video + 5 image must be verified live. Preserve Video_ID and renderer internals.

## Scoring/data
Scoring history immutable with weights version, input snapshot, model and prompt versions. Editorial feedback separate from creative/render feedback. Define source reliability/freshness/retention and channel persona/pillars/boundaries/claim policies.

## Deployment
Specification/configuration only: no app code, migrations, credentials or production workflow edits. Verify Neon pooled/direct connections, extension support, backup and restore against current official documentation.
See ARCHITECTURE_DECISIONS.md, INTEGRATION_SPEC.md, IMPLEMENTATION_ROADMAP.md, OPEN_DECISIONS.md and CONTRACT_VALIDATION.md.
