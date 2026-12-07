# system-runner-public · Current Acceptance Matrix

> Rebaseline：2026-08-19

| Gate | Current Result |
|---|---|
| Infrastructure Role | PASS / Public-safe Runner + Evidence |
| Current Infrastructure Contract | PASS |
| Current Engineering SSOT | PASS |
| Synthetic Fixture in Public Space | ALLOWED |
| Public-safe Evidence | ALLOWED / REQUIRED |
| Private Source Persisted to Public Git | FORBIDDEN |
| Private Source Uploaded as Public Artifact | FORBIDDEN |
| PRIVATE_DATA / Real DB / Production Backup | FORBIDDEN |
| Secret Value in Git / Log / Artifact / Evidence | FORBIDDEN |
| Transient Private Checkout on Hosted Runner | ALLOWED WITH SECRET + CLEANUP |
| One-off Workflow / PR | ALLOWED / CLOSE WITHOUT MERGE DEFAULT |
| One-off Lane Done Condition | EVIDENCE READBACK + CLASSIFICATION + SAME-TASK PR CLOSE WHEN NO NEXT RERUN/GATE |
| Closed temporary PR as provenance | ALLOWED / PREFERRED OVER LONG-LIVED OPEN PR |
| Temporary branch deletion | SEPARATE DESTRUCTIVE CLEANUP / NOT IMPLIED |
| Reusable Harness Main Adoption | REQUIRE EXPLICIT REUSE DECISION |
| Repeated Version Lane Identity | SINGLE-SOURCE SPEC + PRE-TRIGGER `audit-rendered` / NO RAW COPY-REPLACE |
| Exact Worktree Binding | SHA + Tree + Version + clean checkout / FAIL CLOSED |
| Mutation-prone Test Isolation | DISPOSABLE DETACHED WORKTREE / ORIGINAL SOURCE UNCHANGED |
| Nonzero Isolated Test Command | UNRESOLVED_TEST_FAILURE / NOT PRODUCT FAIL UNTIL CLASSIFIED |
| Gate Ownership Isolation | PASS / NO GLOBAL TEST-DISCOVERY COUPLING |
| Release-capable Trigger Boundary | PUSH REQUIRES DEDICATED BRANCH / HISTORICAL EXACT RELEASE PREFERS MANUAL |
| Machine PASS Self-sign by AI | FORBIDDEN |
| Runner Failure = Product Failure | FORBIDDEN CLASSIFICATION |
| Private Hosted CI `runner_name=null + steps=[]` with healthy Public Runner | `BLOCKED_INFRA_PRIVATE_HOSTED` / NO PRODUCT FAIL / NO REPEAT EMPTY RERUN |
| Specific Billing / Budget / Payment Cause from zero-step fingerprint alone | NOT_PROVEN |
| Third Long-term Test Space | NOT ALLOWED BY DEFAULT |
| develop Sandbox Divergence | RECORDED / DO NOT MECHANICALLY MERGE |
| Runtime/Product Version Change by Rebaseline | NO |

## Current Gate

```text
PUBLIC RUNNER AUTHORITY: CURRENT
PUBLIC-SAFE BOUNDARY: LOCKED
TEMP WORKFLOW CLEANUP CONTRACT: LOCKED
PRODUCT BLOCK: NONE
```


## SYS03 Pages adoption gate

S03_PAGES_EXECUTION_ADOPTED=YES

| Gate | Acceptance |
|---|---|
| Trusted main | Actual PR-only protected main, no administrator bypass, no force push/deletion, required check bound to GitHub Actions, independent Owner exact SHA/Tree review. A candidate-owned check cannot approve its own changes. |
| Production Environment | Actual only main, no administrator bypass, exactly existing Cloudflare Secret scope, independent Owner GitHub Environment approval; no untrusted ref or ordinary test attaches Environment. |
| Identity | Exact merged owning/GOV/S03 current, actual formal Release/Tag/Source/Tree/asset/bytes; D01 #67 narrowly adopted exact Git graph with 403 still denied; other requests retain actual PR API gate. |
| GET-only probe | Trusted exact main, fresh created Owner comment, first unique run, fixed project, actual successful read-only Provider proof before production GO. |
| Production | Separate version-specific fresh exact one-time Owner GO, approved public compiled handoff only, locked toolchain, no private credential in provider job, exact canonical source and native deployment inventory, anonymous all-file bytes/security and actual owning browser proof. |
| Failure | No retry of security denial or provider write; classify actual observed source/unknown, no auto rollback. |

## 固定生产控制 Tag 条件采纳（2026-12-07）

S03_FIXED_PAGES_CONTROL=abfaa7082a08d37b6741b7bf1f6a3e8eaa144281:e544fa1a7b8a900b044026905681ff4c9d422966

独立审查的 SYS03 PR #4786 已正常合并，以上身份绑定唯一固定控制 Tag `vf-pages-control-v1`，而非随日常 main 更新。可信 main 仅处理 Owner 评论/已授权 W01 每小时调度，不能取得生产凭据；固定 Tag 独立验证真实事件、精确请求、有效期、防重放、撤销及实际控制身份。继续复用原版制品、独立项目授权、固定目标、私有读取与生产凭据隔离、实际 Provider 与匿名全文件/浏览器反验。未经独立确认的候选或普通 main 不得成为生产控制。

本条件采纳不代表平台配置或 Provider 权限已通过，不替代正式版本 GO。只有实际 Tag Source/Tree、无 bypass 的 Active 精确 Tag 创建/修改/删除保护、正向固定入口及适用负向准入、生产 Environment 仅该 Tag（无 main、其他分支/Tag 或管理员绕过）、既有 Secret 作用域及完整控制审查全部获得独立确认和必要 Owner 平台变更授权后，才可取消重复 Environment 人工审批。在此之前现有 Required reviewers 及保护不变；不重放过期请求，不降低 3600 秒请求有效期或 600 秒上传前 Authority 凭证时效。控制变更须独立审查及重新绑定，普通产品/main 变化不触发日常人工审批。实际生产写入、线上验收仍须单独取得证据。
