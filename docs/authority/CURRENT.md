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

The existing reviewed WEB01 App/Dev Pages controls and v4 fixed-Tag provider boundary, separate site releases, W01 existing Owner manual sync policy, Environment credentials and all App/Dev writer admission remain unchanged. Only main event ingress rejects D01. No new control version, Token, secret or Runner.

## WEB01 App · manual-only ingress after actual Owner sync acceptance

S03_WEB01_APP_MANUAL_ONLY=YES

Owner 2026-12-10: no recurring APP schedule, alternate scheduler, or provider feedback. Main no longer declares a Pages schedule trigger or hourly router job. The existing Owner-only fresh comment ingress, immutable v5 fixed-control tag, exclusive Writer inventory, exact authority checks, changed-only behavior, protected Environment and provider/HTTPS verification are unchanged. Historical schedule proof and the immutable v5 scheduled child code remain provenance, not a new scheduling authorization. The v5 GOV/WEB01 runtime compatibility authorization markers are not permission to re-enable scheduling.

Merge only after the actual new APP manual entry, issued template, Owner-triggered synchronization and changed-only verification are accepted. Confirm zero active/pending scheduled writer runs before normal retirement; do not disable the shared fixed-control workflow or alter DEV, fixed tags, provider credentials or the sole Writer.
