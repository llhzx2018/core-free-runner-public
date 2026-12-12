# system-runner-public · CURRENT

> 唯一 Current Infrastructure Authority 入口

## Current Truth

```text
Role: Public-safe GitHub Hosted Runner + Evidence infrastructure
Canonical Branch: main
Private source persistence in public Git/Artifact: FORBIDDEN
Transient private checkout: ALLOWED under runtime secret + cleanup
One-off project PR/workflow: CLOSE WITHOUT MERGE by default
Runner activation: ON DEMAND ONLY
```

## Read Path

普通已路由到本 Runner 的 bounded task：

```text
CURRENT
→ task-relevant workflow / harness / script only
→ task-relevant Run / Job / Artifact / Evidence only
```

只有 Runner governance / authority change 才扩展读取：

```text
INFRASTRUCTURE_CONTRACT
→ SSOT
→ ACCEPTANCE_MATRIX
→ affected workflow surface
```

禁止为了“完整”机械读取整个 `.github/workflows/`、全部 Harness、全部历史 Evidence 或 README。

Active workflow 名称、数量、Run / Job / Artifact、临时 branch 与 trigger 都是动态 Git / Runner Truth，需要时 live-read，不复制为长期 Current 值。

Historical sandbox / request / trigger files are execution provenance, not Current Contract.


## SYS03 Pages · DEV01 retired, WEB01 direct static delivery (Owner 2026-12-11)

S03_PAGES_EXECUTION_ADOPTED=YES
S03_D01_PAGES_OPERATOR=REVOKED

The former DEV01/vf-ui Pages execution path is RETIRED. DEV01 v0.8.4 Tag, Release, eight original assets, and the historical locked v2/v3/v4 Pages-control tags remain immutable; the old D01 route must not be resumed, dispatched, deployed, rolled back or probed by a current main workflow. DEV01 now owns only Private design assets, Registry, installers and local preview. Physical Cloudflare vf-ui deletion is a final independent Owner dashboard operation; this main source change does not perform a Provider mutation.

WEB01 App manual-only sync, Environment credentials, unique writer and existing Provider safety boundary remain unchanged. Static template deployment may consume an exact retained tested ZIP/source identity without a GitHub Release. The legacy main writer and the unactivated DEV-only tag proposal are retired in favor of the existing shared fixed-control workflow on protected main. Each new retained-static deployment binds the actual current reviewed main commit, successful native security job, exact Owner request, registered site identity and original tested package. Activation requires independent review, actual exact-main Environment admission and matching GOV/owning target authority; no fallback from a refused historical tag. The historical APP manual control is retired as a current dispatch route at the shared-main cutover; historical tags remain immutable. No new workflow, Token, secret or Runner. D01 remains rejected.

## WEB01 App · manual-only operation

S03_WEB01_APP_MANUAL_ONLY=YES
S03_WEB01_APP_SHARED_MANUAL=YES

After independently verified exact-main Environment admission, paired GOV/WEB01 normal adoption and no active historical Writer, the unchanged Owner-facing no-parameter `pages-app-sync.yml` routes APP manual sync to the same shared protected main control used for new static template deployment. The independently revalidated child binds the actual Owner first run and current reviewed main commit, real main security job, exact approved template (existing Release or retained original), live three-document authority, approved projection, same production concurrency group, changed-only operation and anonymous byte verification. No other site is admitted through APP-specific catalog sync. Historical protected v5 and APP tags and existing evidence stay immutable; their historical admission is not a new active routing authorization. No recurring schedule, no restoration of legacy main or historical tag writer. If any required identity/permission/authority is absent, fail closed; preserve current site.

## Common static Pages target configuration

`ops/pages/targets.json` is the reviewed public-safe deployment target configuration. It binds target, owning repository ID, source directory, project/domain, artifact convention, delivery policy, authority route and verifier. A new site follows the same static bundle contract and requires its own approved target configuration and lawful Provider permissions, not another Workflow, fixed Tag, Ruleset or Environment. No arbitrary request-supplied repository, slug or path is accepted. Existing native exact-file checks and Provider identity, privacy, read/write separation, one writer and fail-closed gates remain mandatory. Actual platform admission and site delivery are separate from this source candidate.

## Reusable governance source verification

The existing shared public-safe test entry also admits GOV01/gov-doc only for the fixed `gov-source-review` test ID. It binds the real Owner PR, reviewed live main, exact source/tree and existing read-only credential before temporary checkout. The native GOV source commands are reused with an argv allowlist, never a shell or user-provided command; raw private output is suppressed, no private artifact is uploaded, and the checkout and private PR metadata are cleaned. No new Workflow, Runner, Token or per-version control. This capability requires normal exact-source security/functional review and actual execution proof before adoption; it does not authorize a GOV merge, release, provider write or bypass a rejected operation.

## Shared retained-original Private software Publisher

The reviewed protected main admits one reusable exact Owner GO comment on
the merged common Publisher control PR. Ordinary versions change only the
approved request data: project, version, exact main Source/Tree, live GOV and
owning Current, immutable Private Hold/Tree, complete approved asset paths,
Git blobs/bytes/SHA256 and applicable actual evidence Run/Job references.
The profile allowlist is a permission/asset boundary, not a second project
registry; identity is independently checked against GOV's current registry.
Existing owning acceptance, independent exact Formal Release GO and applicable
historical exceptions remain authoritative. Only admitted private software
and versioned engineering-asset profiles are eligible; sealed/retired
projects, public CLI distribution and Pages are not implicitly admitted.
New ordinary versions need no new workflow, token, control branch or
Publisher script. Different legitimate asset shapes require normal reviewed
profile maintenance, not an automatic change to an existing product contract.

The native main entry verifies the real fresh unedited Owner comment,
protected main and successful main security job, exact scope, actual
successful nonempty proof jobs, original bytes and complete asset inventory.
The existing independent product acceptance determines proof applicability;
the common transport verifies evidence identity, not product behavior.
Only issuance receives the existing release-write credential, apart from an
optional authenticated strictly GET-only scope probe. No product code runs;
only approved original files are staged ephemerally, never in public Git or
Artifact. Create a new draft, exact tag and approved assets, publish once,
then independently re-download all official bytes with the existing read
credential. Existing tag/release/draft, unknown output, scope or permission
denial, source drift or byte mismatch stop without retry, replacement or
automatic rollback. Partial draft/tag is an explicit recovery case, not
permission to replay. No channel, Production, migration, build or automatic
product release. Normal exact candidate review and actual representative
read-only proof are required before adoption. Historical workflows and assets
are retained.
