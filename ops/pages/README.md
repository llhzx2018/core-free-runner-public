# S03 Pages deployment candidate — locked before adoption

This candidate is NOT active production authority. GOV-DOC #264 and owning adoption,
actual branch/Environment protection and independent Owner exact GO remain gates.
The read-only template in this directory is not an active Workflow, and its job is
explicitly disabled. No token or provider write is used by candidate CI.

## Reviewed stage separation
1. Exact Owner created comment, attempt 1, fresh, live reread, fixed target,
   exact GOV/owning/S03 main, successful formal Release PR + Tag/Source/Tree/asset.
2. Separate private-read preparation job: fetch original released assets by verified
   identity, never rebuild; run owning existing verifier with no Cloudflare credential.
   D01: scripts/verifyPagesBundle.py + verifyPagesAccess.mjs publicFiles.
   W01: src/sync/issued_template.py and owning public projection checks.
3. Additional public static-file allowlist, hash and handoff validation in
   scripts/pages_release_admission.py; no original private ZIP or Registry in public
   Git/Artifact; only explicitly authorized compiled files may cross job boundary.
4. Future dedicated main-only Environment job uses fixed reviewed S03 code and locked
   Wrangler dependency, checks the exact handoff again, rechecks approval immediately
   before Direct Upload; no product source/scripts or private-read credential in this job.
5. Existing owning Provider canonical source, anonymous actual full-file bytes,
   headers and functional/browser readback remain mandatory. Separate public browser
   verification job has no production credential. W01 hourly is independent and
   disabled pending one-active-writer cutover plus complete owning sync validation.

The current candidate implements the additional release/handoff predicates and locked
GET-only template. Runtime dispatch wiring, formal owning artifact checks and actual
production upload/readback are still pending; do not treat this document as readiness.
