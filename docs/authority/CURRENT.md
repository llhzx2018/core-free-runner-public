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


## SYS03 controlled Pages execution adoption

S03_PAGES_EXECUTION_ADOPTED=YES
S03_WEB01_APP_HOURLY_CONTROL=ac6500c081b5f9e0764df6772452766e72873bc1

Only effective after normal merge and independent verified main/Environment controls under
[GOV-DOC #264](https://github.com/llhzx2018/gov-doc/blob/main/projects/current/P09_VF_UI/02_CURRENT.md#s03-controlled-pages-execution).
Dedicated exact Owner-comment entries only: pages-owner-deploy.yml and pages-readonly-probe.yml.
The independent Owner must review exact control SHA/tree and actual GitHub configuration before
any Environment credential access. The required check and candidate-owned blob pins are
necessary lint, **not** independent review or platform credential proof. No automatic push,
PR, Release or sync deploy. D01 v0.8.4 uses formally merged owning #68/#69 exact Git-graph
admission; PR API 403 remains denied. W01 retains its independent ordinary PR gate and
one-active-writer/cutover and hourly gates. No private source or Registry handoff.
A same-exact-main successful read-only probe is mandatory before fresh independent
version-specific Owner GO. Candidate/adoption never equals Provider write authorization.
