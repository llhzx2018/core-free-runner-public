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

## 固定生产控制 Tag 条件采纳（2026-12-07）

S03_FIXED_PAGES_CONTROL=abfaa7082a08d37b6741b7bf1f6a3e8eaa144281:e544fa1a7b8a900b044026905681ff4c9d422966

独立审查的 SYS03 PR #4786 已正常合并，以上身份绑定唯一固定控制 Tag `vf-pages-control-v1`，而非随日常 main 更新。可信 main 仅处理 Owner 评论/已授权 W01 每小时调度，不能取得生产凭据；固定 Tag 独立验证真实事件、精确请求、有效期、防重放、撤销及实际控制身份。继续复用原版制品、独立项目授权、固定目标、私有读取与生产凭据隔离、实际 Provider 与匿名全文件/浏览器反验。未经独立确认的候选或普通 main 不得成为生产控制。

本条件采纳不代表平台配置或 Provider 权限已通过，不替代正式版本 GO。只有实际 Tag Source/Tree、无 bypass 的 Active 精确 Tag 创建/修改/删除保护、正向固定入口及适用负向准入、生产 Environment 仅该 Tag（无 main、其他分支/Tag 或管理员绕过）、既有 Secret 作用域及完整控制审查全部获得独立确认和必要 Owner 平台变更授权后，才可取消重复 Environment 人工审批。在此之前现有 Required reviewers 及保护不变；不重放过期请求，不降低 3600 秒请求有效期或 600 秒上传前 Authority 凭证时效。控制变更须独立审查及重新绑定，普通产品/main 变化不触发日常人工审批。实际生产写入、线上验收仍须单独取得证据。
