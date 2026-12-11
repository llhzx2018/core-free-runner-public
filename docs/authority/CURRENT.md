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

WEB01 App manual-only sync, Environment credentials, unique writer and existing Provider safety boundary remain unchanged. Static template deployment may consume an exact retained tested ZIP/source identity without a GitHub Release. The legacy main writer and the unactivated DEV-only tag proposal are retired in favor of the existing shared fixed-control workflow on protected main. Each new retained-static deployment binds the actual current reviewed main commit, successful native security job, exact Owner request, registered site identity and original tested package. Activation requires independent review, actual exact-main Environment admission and matching GOV/owning target authority; no fallback from a refused historical tag. Existing APP manual control remains active during compatibility transition; historical tags remain immutable. No new workflow, Token, secret or Runner. D01 remains rejected.

## WEB01 App · manual-only operation

S03_WEB01_APP_MANUAL_ONLY=YES

The historical hourly router is retired on main. No recurring APP schedule, alternate scheduler or additional writer is authorized. The v5 protected historical tag and APP manual child remain immutable. Existing APP manual sync stays on that path. The shared retained-static mode remains unactivated until protected main and exact Environment branch admission are independently verified. Legacy main deployment/probe workflows are retired; only the common fixed-control workflow may receive new deployment requests. DEV remains deploy-on-demand only.

Owner 2026-12-10 authorized a no-parameter GitHub action. The historical v5 tag and its exact core authorization remain immutable; the APP-only `vf-pages-control-app-manual-v1` admission tag is a separate protected immutable admission identity, not another Provider writer. Main's `pages-app-sync.yml` receives only a first-run authenticated Owner workflow_dispatch on protected main, has no private/provider secrets and sends only an internal run ID to the existing fixed-control workflow. The child independently binds the real Owner run, protected tag, v5 core identity and live GOV/WEB01 three-document manual authorization before reusing the existing approved projection, locked handoff, sole production concurrency group, changed-only write and anonymous byte verification. No DEV, deployment, arbitrary input, branch or schedule request is admitted on the APP manual tag.

The exact protected APP manual tag and existing Environment tag-only admission are active. Merge of this retirement is conditional on actual changed/unchanged Owner manual acceptance, no active scheduled writer, and normal exact-source review and checks. The historical hourly authorization is withdrawn by the corresponding GOV/WEB01 authority adoption. No new recurring task.

## Common static Pages target configuration

`ops/pages/targets.json` is the reviewed public-safe deployment target configuration. It binds target, owning repository ID, source directory, project/domain, artifact convention, delivery policy, authority route and verifier. A new site follows the same static bundle contract and requires its own approved target configuration and lawful Provider permissions, not another Workflow, fixed Tag, Ruleset or Environment. No arbitrary request-supplied repository, slug or path is accepted. Existing native exact-file checks and Provider identity, privacy, read/write separation, one writer and fail-closed gates remain mandatory. Actual platform admission and site delivery are separate from this source candidate.
