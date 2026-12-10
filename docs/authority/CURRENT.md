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


## SYS03 Pages · DEV01 retired, WEB01 unchanged (Owner 2026-12-08)

S03_PAGES_EXECUTION_ADOPTED=YES
S03_D01_PAGES_OPERATOR=REVOKED

The former DEV01/vf-ui Pages execution path is RETIRED. DEV01 v0.8.4 Tag, Release, eight original assets, and the historical locked v2/v3/v4 Pages-control tags remain immutable; the old D01 route must not be resumed, dispatched, deployed, rolled back or probed by a current main workflow. DEV01 now owns only Private design assets, Registry, installers and local preview. Physical Cloudflare vf-ui deletion is a final independent Owner dashboard operation; this main source change does not perform a Provider mutation.

The existing reviewed WEB01 App/Dev Pages controls and v4 fixed-Tag provider boundary, separate site releases, W01 hourly policy, Environment credentials and all App/Dev writer admission remain unchanged. Only main event ingress rejects D01. No new control version, Token, secret or Runner.

## WEB01 App · approved existing v5 hourly router adoption

S03_WEB01_APP_HOURLY_CONTROL=904253491928586af9dc6b4fa7e06861fd65ab60

Owner approved APP-only hourly operation after actual v5 Writer inventory recovery and actual changed-only public sync. Existing immutable v5 control, GOV01/WEB01 authority, exact issued App v0.6.2 template, reviewed projection, exclusive writer, complete inventory and fail-closed checks remain mandatory at runtime. The existing UTC hourly router uses the fixed reviewed tag, with no alternate writer or Dev scheduling. Actual scheduled execution and unchanged/no-write verification remain separate delivery evidence; this marker alone is not delivery PASS.

## WEB01 App · proposed zero-input manual admission (not activated)

Owner 2026-12-10 authorized a no-parameter GitHub action. The historical v5 tag and its exact core authorization remain immutable; the APP-only `vf-pages-control-app-manual-v1` admission tag is a separate immutable candidate, not another Provider writer. Main's `pages-app-sync.yml` receives only a first-run authenticated Owner workflow_dispatch on protected main, has no private/provider secrets and sends only an internal run ID to the existing fixed-control workflow. The child independently binds the real Owner run, protected tag, v5 core identity and live GOV/WEB01 three-document manual authorization before reusing the existing approved projection, locked handoff, sole production concurrency group, changed-only write and anonymous byte verification. No DEV, deployment, arbitrary input, branch or schedule request is admitted on the APP manual tag.

No tag creation, environment expansion or live activation until independent exact-source review, protected Tag and existing Environment tag-only admission, and accurate GOV/WEB01 adoption. Existing schedule remains until actual APP manual acceptance, after which PR #4981 retires schedule ingress; no new recurring task.
