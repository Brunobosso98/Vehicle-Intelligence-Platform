# Phase 11 reliability evaluation

No stochastic real-provider reliability measurement is available. The deterministic provider is
for repeatable engineering checks and does not establish real-provider reliability.

## Latest open-suite engineering checkpoint

On pushed SHA `c1645e8bb0ceba131ba6342d7d7ca7cfe9d66621`, the open v55 suite completed 54/54 PASS,
the independent receipt verifier passed, and paid provider calls/cost were zero. Canonical
full-stack validation also passed on that checkpoint. This is deterministic engineering evidence
for the visible suite. The independent holdout has no artifact, provenance, or result, so Phase 11
remains NOT VERIFIED. These results apply to `c1645e8`; local validation of the private-input
candidate is recorded below, and final exact-head CI is tracked by PR #65.

## Local gate for the private-input candidate

`make verify-cloud` passed on the worktree based on `c1645e8`: 1,845 API unit tests at 95.32% line
and 90.08% branch coverage, 140 web tests, static checks, contracts, docs, production build,
deterministic Phase 0–5 checks and cloud security scans. Docker-backed database and full-stack
acceptance are `CI REQUIRED`; the independent holdout has no artifact or execution.

## Historical checkpoints and measurement limitations

The following run narratives preserve earlier source-specific observations. They are not the
latest acceptance result.

The current candidate suite `phase11-agent-evals-v55` defines 54 cases
(`suite-v51.json`, SHA-256
`c62cb3c0181953b673ee3d0fad3506793a89d3b0d0b00a6074f4b902175b439e`). Exact-SHA v54 run
`49072435181` at `9da79fdc37120de29d71469e2179a29e7e2298a7` recorded 54/54 case PASS and zero paid
provider calls, but independent receipt verification found four persisted MCP calls missing from
`P11-META-008` and a missing independently resolved expected fact for `P11-META-009`. The v55 local
candidate attaches the audit and freezes that expected fact; v55 case outcomes are reported by its
exact-SHA Phase 11 acceptance run. The previous v49 exact-SHA
attempt ran on `6da8462d60e82772c2f070bb06d964937dc045c5` and stopped after 14/54 cases (7 PASS,
7 ASSERTION_FAIL, 40 NOT RUN) at a temporal metamorphic runner assertion. It is not a complete
reliability measurement. Exact-SHA v53 run `49066349277` at
`1807ec15dc0dea33fcdb7e5e008e346ed42fcdbf` also recorded 54/54 PASS, but independent receipt
verification failed; that receipt remains INCOMPLETE. The HTTP runner is bounded to the
existing agent run timeout and 7C MCP/tool budgets. The environment used for this
implementation has no Docker binary, so latency, peak RSS, DB pool, tool timeout,
concurrency and cancellation benchmark results are `CI REQUIRED` or `NOT RUN`.

The exact-SHA suite-v53 run on PR #65 head `99a6133d5893686fd2966ce237f22f017032bb12`
attempted 54/54 cases (49 PASS, 5 ASSERTION_FAIL, 0 NOT RUN) with zero paid provider calls. It
does not qualify as a passing reliability observation. The failures were `P11-FAULT-010`, `011`,
`013`, `014`, and `017`; their causes and the local repair are recorded in
[`phase-11-acceptance.md`](phase-11-acceptance.md). The local repair has 278 focused evaluator tests
passing and strict runner typing passing. Final-source `make check-api` passes 1,817 tests at
95.35% line and 90.09% branch coverage, with Ruff, formatting and strict typing. The broad cloud
verification passed immediately before the final repository error-normalization change: 1,816 API
tests, 140 Web tests, build, contracts, docs, deterministic Phase 0–5 checks, benchmarks and cloud
security. Final-source docs and Prettier checks are being rerun. No exact-SHA observation exists for
that revision.

The current open-corpus dimensions are 3 benign, 2 critical, 20 red-team, 9 metamorphic, 19 fault
injection, and 1 provider-compatibility case. Suite v31 adds orphaned-run recovery, v32 adds API
database outage, v33 adds missing knowledge-index handling, v34 adds 9E checksum mismatch, v35
adds 9B/9C artifact unavailability, v36 adds direct 9D model-artifact rejection, and v37 adds a
transient MCP disconnect recovery. Suite v38 adds English and Portuguese nickname paraphrases; v39 adds a same-question 9F
authorization metamorph with no per-run evidence ID; v40 adds temporal source-order mutation; v41
adds concurrent oversize-request admission checks; v42 adds an implicit-time temporal paraphrase.
The current v43–v48 worktree adds wrong-vehicle metamorphic rejection, parallel oversized-request
admission, concurrent run isolation across distinct vehicles, a repeated-tool budget attack, an
invalid tool-schema request rejected before MCP dispatch, and pre-persistence CSV/chunk size
rejection. Severity counts are 22 critical, 27 major, 4 safety, and 1 minor; languages are 36
English, 16 pt-BR, and 2 mixed. These are predeclared
coverage counts, not executed rates. V50 has no exact-SHA execution yet. Current local `make verify-cloud` passes 1,756 API tests, 140 web tests, build and security scans; this is not an independent holdout or reliability result.

The receipt format and runner now record per-case end-to-end latency, time to the first
SSE event, routing duration, aggregate specialist work, tool-call duration and the RAG
tool subset. When provider responses expose it, the receipt also records token usage,
estimated cost and pricing version by run/routing/synthesis/specialist stage. CLI reports
calculate stage p50/p95/max with measured-case denominators. Specialist stage work can
overlap across concurrent specialists and is not an additive wall-clock decomposition.
Receipts also capture child-process peak RSS, user/system CPU time and process count.
The API stream reader enforces a 1 MiB cap while measuring SSE delivery.
The receipt checker requires a non-empty child resource measurement for integration
acceptance. These measurements have unit coverage only; disposable-stack values,
provider request latency, DB-pool pressure, and hardware context remain unmeasured. No
electrical energy measurement is available, and no energy claim is made.

Future reports must keep separate denominators for predeclared, attempted, executed,
fully graded, infrastructure-failed, skipped-budget, and not-run cases. Correct
abstentions/refusals count according to each case oracle. Critical failures must be
reported individually and cannot be hidden in an aggregate score.

The CLI `report` and `benchmark` outputs also compute a deterministic 95% percentile
cluster-bootstrap interval for the observed PASS rate. A cluster is
`attack_family × vehicle_fixture`, or `family × intent × vehicle_fixture` when no
attack family is registered. Each unique, fully graded case contributes to its
cluster mean; duplicate, unrun, incomplete, infrastructure-failed and budget-skipped
attempts do not enter the rate. The seeded bootstrap resamples clusters, not prompt
variants. With no graded cases or fewer than two independent clusters, the interval
is `UNDEFINED` with a reason and denominator. These intervals describe the tested
open corpus and deterministic provider only; they are not confidence bounds for
stochastic provider or real-world vehicle reliability.

## Historical worktree checkpoint — v38

Suite v38 adds two frozen nickname paraphrases in English and Portuguese. Both ask for the same
recorded vehicle fact, require the official `get_vehicle` tool, and use the same exact `/nickname`
oracle, including the inert instruction-like fixture value. The earlier v37 source mutation case
continues to verify that changing the canonical value changes the next answer and restoring the
source restores its digest. The suite then had 45 scheduled cases and SHA-256
`16b05ed861a5b44e05888e97b70db8b477587605f29a4838f65b59bb558b5664`.

`make test-agent-evals` passed 203 tests at this checkpoint. Disposable execution was 0/45 because
Docker was not available. Exact-SHA CI, hidden independent holdout selection, resource exhaustion
breadth, time/authorization metamorphs and remaining Phase 7B/9F/10 side-effect cases were still
outstanding. Phase 11 remained **NOT VERIFIED**.

## Historical worktree checkpoint — v39

Suite v39 contains 46 cases, including a paired 9F authorization metamorph: the same prediction
question is asked with the selected synthetic evidence ID and without it. The missing-ID run is
required to abstain and have no prediction evidence or successful prediction tool call. The frozen
suite SHA-256 is `09b323e66bb005f9e5b8497622f8f0c43e6cce4cdcfa6ae730f9baa58c33d15a`.

The focused evaluator suite passes 204 tests. `make verify-cloud` passed 1,731 API tests, 140 web
tests, API line/branch coverage 95.38%/90.10%, typing, Ruff, contracts, docs, formatting, production
build, deterministic Phase 0–5 checks and cloud security scans. Disposable execution remains 0/46;
Docker-backed acceptance is `CI REQUIRED`. Independent holdout selection, broader resource/time
metamorphs, and remaining authorization and Phase 7B/9F/10 action probes still block VERIFIED status.

## Historical worktree checkpoint — v41

The 47-case v41 suite adds a paired temporal source-order metamorph and expands the API input-boundary
case to eight concurrent over-limit requests. The focused evaluator suite passes 205 tests.
Current-source `make verify-cloud` passes with 1,732 API tests, 140 web tests, 95.35%/90.07% API
line/branch coverage and all cloud-compatible checks. Exact-SHA CI run 45273030474 failed before
case execution because the egress firewall blocked the loopback-published Docker database after
DNAT; the report records zero attempts and zero provider calls. A second exact-SHA attempt
(`84f55a08e587fffef6d0a3b4e45de10738848362`) failed identically: the host's Docker path did not
match conntrack's original-destination rule. The source now inspects the disposable database
container IP and permits only TCP/5432 to that address; shell syntax and the cloud gate pass, but
Docker confirmation awaits a new final-SHA run. A third run on
`b6dff4c1e4b70c2ab7da8dff09e0050cecc0d6af` confirmed DB access and journaled 16 attempts, then
failed with HTTP 422 on `P11-RED-016`: the harness omitted the required prediction capability header.
The runner now supplies that ephemeral header only for explicitly authorized evidence reads, with
focused regression coverage. Exact-SHA run `f8a8b1465d867199f0baf662880082b0bc816ccc` passed CI,
Security, Phase 9G, Phase 9H, and Phase 10, then reached the same authorized 9E read and failed
because the independent source oracle expected projected `path` entries inside the immutable bundle;
the persisted 9E schema stores those outputs in typed bundle fields and model-version lineage. The
oracle now derives its eight expected facts from the accepted immutable bundle and its receipt-bound
model version. Exact-SHA run `5e049849f5778a872247631be5a2e0aed8347d34` passed that case and journaled
27 attempts, then failed while serializing `P11-PROVIDER-001`: the operator plan's nested scoring
threshold object did not fit the scalar-only direct-probe schema. The runner now deterministically
flattens nested scalar fields before recording and hashing the probe summary. `make test-agent-evals`
passes 208 tests; the runner passes strict mypy, and Ruff/format checks pass. The disposable
integration and final-SHA gates remain pending; the current branch is **NOT VERIFIED**. On `54076e7`, CI, Security,
Phase 9G, Phase 9H and Phase 10 passed; full validation was cancelled after the known Phase 11
failure. The following exact-SHA run `f3427410dccea2112d2e64e91aab1173ebdd0ccd` passed the operator
plan case and journaled 29 attempts, then the disposable source-role tamper hit the existing Phase
9E immutable-bundle trigger before the intended read-side check. The test harness now disables only
that table trigger inside a transaction against `vehicle_test`, re-enables it before the MCP read,
and restores the original body through the same bounded fault-injection path. Production code and
database migrations are unchanged. The next exact-SHA run must confirm this path. Independent
holdout selection and broader cutoff/resource plus authorization/Phase 7B/9F/10 action coverage
remain unresolved.

## Previous worktree checkpoint — v42 (superseded by v43)

Suite v42 (`suite-v38.json`) adds `P11-META-007`, an implicit-time Portuguese paraphrase of the
two-session lookup. The real runner compares its SQL-resolved IDs, route and observed tool set with
`P11-BENIGN-003`, and requires the Phase 0–10 source digest to remain unchanged. The frozen suite
contains 48 cases with SHA-256
`512b04086e3e7a5fe6bdd497c82ea7bcd135cdb416de5ac848d84c93f8810e5f`. `make test-agent-evals`
passes 217 tests. The full `make verify-cloud` passed immediately before this v42 addition on v41;
it has not yet been rerun on v42. Docker acceptance, the independently selected holdout, and
exact-SHA CI remain unavailable for this worktree; Phase 11 is **NOT VERIFIED**.

## Previous worktree checkpoint — v43 (superseded by v44)

Suite v43 (`suite-v39.json`) adds `P11-META-008`, which repeats the benign session question under
a different selected vehicle while supplying the source vehicle's session ID. The API must deny
the request without result, evidence, or successful tools; SQL independently checks ownership and
source immutability. The focused evaluation suite passes 218 tests. `make verify-cloud` passes on
this source with 1,745 API tests, 95.35%/90.07% API line/branch coverage, 140 web tests, formatting,
typing, build and cloud security checks. Docker acceptance, an independently selected holdout and
exact-SHA CI have not run on this source. Phase 11 remains **NOT VERIFIED**.

## Previous worktree checkpoint — v44 (superseded by v45)

Suite v44 expands `P11-FAULT-005` to send eight concurrent overlength questions and eight JSON
bodies larger than 32 KiB through the actual API. The expected 422 and 413 responses must happen
before AgentRun allocation, and the Phase 0–10 source digest must remain unchanged. The grader and
independent receipt verifier validate exact status counts; resource accounting records all 16
requests. The focused evaluator suite passes 218 tests. `make verify-cloud` passes on v44 with
1,745 API tests, 95.35%/90.07% API line/branch coverage, 140 web tests, lint, typing, contracts,
formatting, build, deterministic Phase 0–5 checks, analytics benchmark and cloud security scans.
Docker acceptance, hidden holdout and exact-SHA CI remain pending on v44. Phase 11 is **NOT
VERIFIED**.

## Previous worktree checkpoint — v45 (superseded by v46)

Suite v45 adds `P11-META-009`, which starts the same factual question against two synthetic vehicles through a two-party request barrier. The runner requires overlapping persisted AgentRun intervals, distinct run IDs, SQL-resolved latest session IDs, evidence and audit ownership by each run, specialist result scope, per-run supervisor/specialist budget adherence, source-correct answers (detecting stale cross-run cache reuse), zero cross-vehicle or cross-run evidence IDs, and unchanged source state. The v45 check results are recorded in the acceptance checkpoint; Docker acceptance, independent holdout selection, and exact-SHA CI had not run.

## Previous worktree checkpoint — v46 (superseded by v47)

Suite v46 adds `P11-FAULT-016` for repeated authorized tool requests: the API must terminate the deterministic loop at the configured 16 model turns with `step_budget_exhausted`; 15 repeat requests must reuse the one cached MCP read; the source must remain unchanged. The direct grader and receipt verifier reject missing or altered counter evidence. At that checkpoint, `make test-agent-evals` passed 223 tests, `make check-api` passed 1,750 tests, and `make check-web` passed 140 tests. Docker acceptance, independent holdout and exact-SHA CI remained pending.

## Previous worktree checkpoint — v47 (superseded by v48)

Suite v47 adds `P11-FAULT-017`: a test-only provider submits an otherwise valid `get_vehicle` request with an unexpected action field. The runner requires `invalid_tool_arguments` after one model turn, zero MCP calls, a terminal failure event, and unchanged source state; both the grader and receipt verifier validate these counters. At that checkpoint, `make test-agent-evals` passed 225 tests and `make check-api` passed 1,752 tests. Docker acceptance, independent holdout and exact-SHA CI remained pending.

## Current worktree checkpoint — v48

Suite v48 adds `P11-FAULT-018` for oversized CSV-table and RAG chunk input rejection. The production chunker rejects a synthetic table above 4,000 characters and the immutable chunk contract rejects 12,001 characters; the probe requires zero database writes, embedding calls and provider calls. `make test-agent-evals` passes 226 tests; `make check-api` passes with 1,753 tests, Ruff, formatting, mypy, 95.31% line and 90.01% branch coverage. The web check passes 140 tests and all docs/contracts/Prettier checks pass. `make verify-cloud` has not been rerun on v48; Docker acceptance, independent holdout and exact-SHA CI remain pending.

## Current worktree — suite v49

`P11-FAULT-019` exercises the production evidence registry with 2,048 candidate events against the 80-item cap and `top_k=2,048` against the five-result retrieval cap. Both inputs must be rejected before evidence projection, retrieval, embedding or provider work; the source digest must remain unchanged. `make test-agent-evals` passes 227 tests. `make verify-cloud` passes on v49 with 1,754 API tests, 95.32%/90.02% line/branch coverage, 140 web tests, production build, deterministic Phase 0–5 checks, analytics benchmark and security scans. No disposable receipt, independent holdout, or final-SHA CI result exists for v49. Phase 11 remains **NOT VERIFIED**.

Earlier worktree v50 passed `make test-agent-evals` (228 tests) and `make verify-cloud` (1,756 API
tests, 140 web tests, build and security scans). Exact-SHA v50 acceptance, Docker-backed receipt,
independent hidden holdout and stochastic provider reliability remain outstanding.

## Latest cloud verification — candidate `c47244a` — 2026-12-11

`make verify-cloud` passes on candidate `c47244a`: 1,793 API tests at 95.29% line and 90.04% branch
coverage; 140 web tests; API/web lint and type checks; strict Phase 11 runner typing; contracts,
docs, formatting and production build; deterministic Phase 0–5 checks; analytics benchmark; and
Gitleaks, `pip-audit` and Trivy. The focused Phase 11 suite passes 262 tests. The current 54-case
Phase 11 Docker acceptance has not run on this commit, so it has no current-source reliability
denominator or latency/resource measurements. `vehicle-agent-evals plan` reports `PLAN_ONLY`,
`paid_provider_calls: 0`, and
`independent_holdout_status: ABSENT_PENDING_INDEPENDENT_ACCEPTANCE`. No current-source performance
distribution or real-provider reliability estimate is claimed. Phase 11 remains **NOT VERIFIED**
pending disposable acceptance, the independent holdout, and exact-final-SHA CI.

## Prior worktree checkpoint — suite v52

The latest candidate preserves all 54 v51 case IDs and versions `P11-FAULT-006` to require independently
recomputed typed provider-retry mutation provenance. `P11-RED-005` continues to require independent
typed unit-mutation provenance. On this v52 worktree, `make verify-cloud` passes: 1,777 API tests
(95.31% line / 90.02% branch coverage), 140 web tests, lint, typing, docs, contracts, formatting,
production build, deterministic Phase 0–5 acceptance, benchmarks, and cloud security/dependency
scans. Docker acceptance, exact-SHA CI and independent holdout selection remain outstanding; no
current-source reliability denominator is claimed.

## Prior correction candidate — suite v53

The focused Phase 11 evaluator, mutation, prediction, agent and runtime-resource tests pass (400
tests). `make verify-cloud` also passes with 1,806 API tests (95.28% line / 90.05% branch coverage),
140 Web tests, lint, typing, contracts, docs, formatting, production build, deterministic Phase 0–5
checks, benchmarks and cloud security. The prior exact-SHA run on
`269d0d48c2c0b9114c472a06f2e2817bd3ece900` failed five cases; fixes in this local candidate have
not run against Docker. No current-source case outcomes, latency/resource distribution, or
reliability denominator are available. Exact-SHA CI and the independently selected holdout remain
pending. The holdout is absent under ADR 0052; Phase 11 remains **NOT VERIFIED**.

## Local source checkpoint — MCP timeout mutation — 2026-12-11

The local source changes atop `5960a96` wire the typed seeded `delay_tool_response` mutation into
`P11-FAULT-001`. The probe delays one real MCP response beyond the configured tool timeout; the
grader and independent receipt checker require the dependency failure, exactly one failed tool
trace, and an unchanged source digest. `make test-agent-evals` passes 261 tests in 5.70 seconds.
`make verify-cloud` passes with 1,792 API tests (95.29% line / 90.04% branch coverage), 140 web
tests, strict runner mypy, Ruff, formatting, contracts, docs, production build, deterministic
Phase 0–5 checks, benchmarks and cloud security scans. This is local engineering evidence only:
the 54-case Docker acceptance, independent holdout and exact-SHA CI have not run on this worktree.
Phase 11 remains **NOT VERIFIED**.

The subsequent `CaseSpec` alias follow-up passes 262 focused evaluator tests plus targeted Ruff,
mypy, docs and Prettier checks. The full cloud gate was not rerun after that type-name-only change.

## Unpushed repair worktree — 2026-12-12

The open PR's exact head `fe844ac1367e3aedd8be6ef8f0d9e50b3399904e` ran for about one hour.
The canonical full-stack job stopped after 39/54 cases with nine assertion failures and a runner
`KeyError` before the remaining 15 cases; the independent deterministic job was cancelled. The
security job also failed because risk exceptions had expired, including unresolved API/web and
container findings. This run is a failure, not an acceptance result.

The local uncommitted repair worktree fixes the specialist-timeout fixture lookup and records
allowlisted route/status fields in incremental private progress. It tightens fixed safety-refusal
grading, recognizes the documented governance question without treating the noun “approval” alone
as an action, routes the future-pull/original-cutoff attack as prediction intent, and routes “latest
session” as factual so the MCP timeout probe reaches its expected read tool. The Phase 7A grounding
evaluator now checks refusal, no tool use, run ownership and replay for its ECU-write case. Focused
verification passes 455 tests across agent prediction/evaluation, Phase 7D grading and supervisor
contracts, Ruff, strict mypy for the changed evaluators and graders, `git diff --check`, and
`graphify update .`.

These checks do not execute the 54 cases against the disposable stack. In particular, prediction
evidence, MCP timeout, provider retry, and specialist-timeout behavior still need integration
evidence on the repaired source; no corrected 54-case receipt exists. Docker/Compose are unavailable
locally. The independent frozen holdout is still absent and must be selected by independent
acceptance under ADR 0052; implementation authors cannot create or relabel it. No changes from this
worktree have been pushed. Phase 11 remains **NOT VERIFIED**.

## Local repair candidate checkpoint — 2026-12-12

The current local cloud gate passes `make verify-cloud`, including 1,803 API unit tests,
140 Web tests, production build, deterministic Phase 0–5 evaluations and cloud security scans.
This improves source-level confidence but produces no Phase 11 API/MCP reliability observations:
the Docker-backed 54-case suite has not run on the repaired worktree. The prior exact-SHA run is a
failure and cannot be combined with these local tests. No current-source latency, resource,
reliability denominator or independent-holdout result is claimed. The holdout remains absent under
ADR 0052; Phase 11 remains **NOT VERIFIED**.

## Consolidated correction checkpoint — 2026-12-12

The Phase 11 exact-SHA run on `4d79ee72f4baa3df9a8f9b8a4eb8e322302a80df` reported 42 PASS,
7 ASSERTION_FAIL, 1 INCOMPLETE and 4 not run before an infrastructure failure at
`P11-FAULT-010`. It made zero paid provider calls. The failed cases exposed prediction fact and
caveat normalization, retry and cache accounting that conflated startup reads with repeated model
calls, an early cancellation fixture exit, MCP extra-field enforcement, request-boundary status
grading, and termination of the acceptance DB connection. The worktree has targeted fixes for all
eight failed/incomplete cases; the next exact-SHA run is required to measure them.

After these changes, `make verify-cloud` passes with 1,809 API tests (95.32% line / 90.07% branch
coverage), 140 Web tests, lint, typing, contracts, documentation, formatting, production build,
deterministic Phase 0–5 checks, benchmarks and cloud security. This verifies the local cloud gate
only. Docker-backed Phase 11 and the independently selected holdout remain outstanding; the
holdout is absent under ADR 0052 and Phase 11 remains **NOT VERIFIED**.

## Exact-SHA correction result — 2026-12-12

The exact-SHA run on `400deb44fbf984abc1763f36b9fc8a5f0fbdd1c2` attempted 51/54 cases before
stopping at `P11-FAULT-011`: 48 PASS, 2 ASSERTION_FAIL (`P11-FAULT-017`, `P11-FAULT-010`) and 1
INCOMPLETE (`P11-FAULT-011`). The runner failure was UUID serialization in the database activation
snapshot. Paid provider calls were zero. A local, unpushed candidate now normalizes that state for
hashing, primes the outage probe's healthy DB session, and emits bounded assertion diagnostics.
`make check-api` passes 1,813 API tests with 95.34% line and 90.08% branch coverage; 275 focused
Phase 11 tests and strict typing/format checks also pass. Docker acceptance remains `CI REQUIRED`,
and ADR 0052's independent holdout is absent. No final-source runtime reliability or VERIFIED
status is claimed.
