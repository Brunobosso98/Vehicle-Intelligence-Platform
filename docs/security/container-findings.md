# Container scan findings and risk review

## Exact-SHA scan follow-up — 2026-12-12

The image reports from canonical run `48920236924` on
`fe844ac1367e3aedd8be6ef8f0d9e50b3399904e` contain no CRITICAL findings. The policy
failed before evaluating images because the exception file expired on 2026-12-05. A
separate offline comparison of those reports with the policy's exact image, CVE and
package matcher, ignoring expiry only to identify remediation work, found the following
HIGH records with no matching exception:

| Image                   | Unmatched records | Vulnerability IDs                                                                                    |
| ----------------------- | ----------------: | ---------------------------------------------------------------------------------------------------- |
| Kafka                   |                12 | CVE-2026-107494, CVE-2026-119373, CVE-2026-119374, CVE-2026-119379, CVE-2026-124709, CVE-2026-140044 |
| OpenTelemetry collector |                 2 | GHSA-vf52-ppm4-c35w                                                                                  |
| Prometheus              |                 2 | CVE-2026-116591                                                                                      |
| Tempo                   |                 3 | CVE-2026-116591, GHSA-vf52-ppm4-c35w                                                                 |
| Grafana                 |                 9 | CVE-2026-107494, CVE-2026-116591, CVE-2026-124709, CVE-2026-137181, CVE-2026-140044                  |

The API and web reports have 47 and 46 HIGH records respectively that match expired
exceptions by image, CVE and package; those matches are **not accepted** while expired.
The TimescaleDB local image report contains no HIGH or CRITICAL records. These counts
describe that run's scanner database and images, not a current rescan. Remediation or
fresh, individually reviewed risk decisions and a new image scan remain required.

The local Kafka Dockerfile now pins Alpine 3.24 packages at the fixed versions listed
in that report: BusyBox 1.37.0-r32, OpenSSL 3.5.10-r0 and SQLite 3.54.1-r0.
The Alpine 3.24 x86_64 package index was checked on 2026-12-12. The rebuilt image,
Kafka operation and a fresh scan remain CI REQUIRED because Docker is unavailable locally.

The upstream [Tempo 3.1.2 release](https://github.com/grafana/tempo/releases/tag/v3.1.2)
reports a fix for CVE-2026-116591. A Docker-independent Trivy remote image scan on
2026-12-12 resolved `grafana/tempo:3.1.2` to
`sha256:9864b014568ad47fb5e8aab0a7b177c93fd4c0de73d80b2d7375a17cf0b0a731` and
reported two HIGH occurrences of GHSA-vf52-ppm4-c35w in the embedded collector
configuration modules, with zero CRITICAL findings. This candidate is not a clean
replacement and has not been tested against this project's observability stack.

On 2026-12-12, Docker-independent Trivy scans of the Collector 0.165.0 core and
contrib images found zero HIGH or CRITICAL records in the scanner database used locally.
Both local Compose pins were updated to the scanned digests. Docker startup, telemetry
integration and the canonical image security gate remain CI REQUIRED.

Prometheus 3.17.0 was scanned remotely with Trivy on 2026-12-12 at digest
`sha256:6f3b8b7ead4fb2d146b89503b5d244ee51dfa58316badee0fabbbca78c141438`;
the report contained zero HIGH or CRITICAL records. The local Compose pin now uses
that digest. Startup, configuration compatibility and canonical CI remain required.

Remote Trivy scans on 2026-12-12 examined Grafana 12.4.17 and Grafana 13.4.0.
The latter's Ubuntu variant resolved to
`sha256:65d9af843625316b85b9cb89aad4c70f12db7238630a1cc7e66a20fc94205855` and
reported four HIGH records: two libc records fixed by the image's apt upgrade and two
embedded Tempo module findings. `infra/docker/observability/grafana.Dockerfile` pins this
base, upgrades Ubuntu packages and asserts the fixed libc version. The candidate image has
not been built or scanned locally because Docker is unavailable; its build and final-image
scan remain CI REQUIRED.

The exact run `48920237015` API/web reports were rechecked on 2026-12-12 against the
11 remaining package-scoped API/Web exceptions. All 47 API and 46 Web HIGH records match
the recorded image, CVE and package. The two OpenSSL exceptions were removed because the
reports contained no matching records. The 11 residual risks were explicitly reviewed and
expire again on 2026-12-19; the current code change does not add or enable the affected
system-package paths. These are temporary risk acceptances, not remediations, and do not
establish a pass for a rebuilt image.

The Tempo 3.1.2 candidate has two package-scoped GHSA-vf52-ppm4-c35w occurrences in its OTLP
configuration modules. The Grafana custom-image candidate retains the two embedded Tempo CVEs
that cannot be removed by upgrading Ubuntu packages. Each residual finding has a separate
image-specific exception expiring 2026-12-19. Collector 0.165.0 and Prometheus 3.17.0 remote
scans contain no HIGH or CRITICAL records; Kafka package pins target the versions reported as
fixed, but its rebuild and rescan remain CI REQUIRED. None of these source reviews passes the
canonical security gate; only the exact-SHA image scan can do that.

## Upstream base-image spot check — 2026-12-12

Trivy 0.75.0 scanned the current remote Debian base tags without Docker. The Python base tag
`ghcr.io/astral-sh/uv:python3.12-trixie-slim` resolved to
`ghcr.io/astral-sh/uv@sha256:aaa014c13a1440b307ca45e18a8e70258f3045b48ca5f54ad29b90bd83446eb2`
(Debian 13.8) and reported 56 HIGH / 0 CRITICAL records. The pinned Node base
`node:24.19.0-trixie-slim` resolved to
`node@sha256:ab3eebe934147fee049b5eb83c570f68c849a13c930bdfa482de99fcdfa3b3de`
(Debian 13.6) and reported 102 HIGH / 4 CRITICAL records. These are upstream base-image scans,
not scans of the final API/web images: their Dockerfiles upgrade Debian packages, and the web
runtime removes npm/npx. They identify why a clean final-image rebuild and scan is still required;
they do not establish the final image finding count. No risk exception is extended by this check.

## Latest completed Phase 10 exact-head scan — SHA c5114e0

Security run [44988811008](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44988811008)
passed on SHA `c5114e07972456a9922f7d06f8c1925129adc351`; its machine-readable results are in
[artifact 14740608479](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44988811008/artifacts/14740608479).
All selected runtime images have zero Critical and zero blocked High findings. The artifact reports
107 accepted High package occurrences: API 50, Web 48, OpenTelemetry Collector 1, Prometheus 2,
Tempo 2, Grafana 4, Kafka 0, and custom TimescaleDB 0. The 20 exact High-risk records were reviewed
on 2026-11-21 and expire 2026-12-05. The zlib exception that expired 2026-11-12 remains removed;
selected application images report no zlib CVE. The upstream TimescaleDB image separately reports
271 High and 3 Critical findings; it is not selected for runtime, and the rebuilt custom image has
zero High and Critical findings. No scanner is disabled, and no exception is silently extended.
The final report-only update creates a new SHA and triggers its own exact-head scan.

## Previous Phase 10 exact-head scan — SHA 5b0c92f

Security run [44973958613](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44973958613)
scanned SHA `5b0c92f9f44945af0680b97474721b7ea48145e9`; machine-readable results are in
[artifact 14735002475](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44973958613/artifacts/14735002475).
It likewise reported 107 accepted High occurrences and zero Critical or blocked findings.

## Previous Phase 10 exact-head scan — SHA da31da9

Security run [44971412567](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44971412567)
scanned SHA `da31da985ebf2f13cf62cf3ae7762606742238e1`; machine-readable results are in
[artifact 14733941386](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44971412567/artifacts/14733941386).
It likewise reported 107 accepted High occurrences and zero Critical or blocked findings. The
upstream TimescaleDB image and dated zlib review remain described in the detailed current scan above.

## Previous Phase 10 exact-head scan — SHA 74797be

Security run [44970219136](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44970219136)
scanned SHA `74797be570e301444671cc9b307306647c15efcf`; machine-readable results are in
[artifact 14733790199](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44970219136/artifacts/14733790199).
All selected runtime images have zero Critical and zero blocked High findings. The artifact reports
107 accepted High package occurrences: API 50, Web 48, OpenTelemetry Collector 1, Prometheus 2,
Tempo 2, Grafana 4, Kafka 0, and custom TimescaleDB 0. Each accepted finding matches an exact
image/CVE/package risk record active on the scan date. The 20 High-risk records are reviewed on
2026-11-21 and expire 2026-12-05. The zlib exception expiring 2026-11-12 remains removed; selected
application images show no zlib CVE. The upstream TimescaleDB image separately reports 271 High and
3 Critical findings; the rebuilt selected image has zero High and Critical. No scanner is disabled
and no exception was silently extended. The later UUID serializer correction needs a new exact-head
scan.

## Previous exact-head scan — SHA 2a9a91b

Security run [44967839980](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44967839980)
scanned SHA `2a9a91b5174a95f8114662d12aed5197b3f96c04`; machine-readable results are in
[artifact 14732242668](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44967839980/artifacts/14732242668).
All selected runtime images have zero Critical and zero blocked High findings. The artifact reports
107 accepted High package occurrences: API 50, Web 48, OpenTelemetry Collector 1, Prometheus 2,
Tempo 2, Grafana 4, Kafka 0, and custom TimescaleDB 0. Each accepted finding matches an exact
image/CVE/package risk record active on the scan date.

The 20 exact High-risk records are reviewed on 2026-11-21 and expire 2026-12-05. The old zlib
exception for `CVE-2026-76844` expired on November 12 and remains removed; selected API/Web images
use patched Debian zlib and show no selected-image zlib CVE. The upstream
`timescale/timescaledb:2.30.2-pg17` scan separately reports 271 High and 3 Critical occurrences;
the selected custom TimescaleDB image reports zero High and zero Critical. No scanner is disabled,
no finding is hidden or downgraded, and no expiry is silently extended. The correction SHA still
requires its own scan.

## Prior exact-head scan — SHA 59d40e5

Security run [44966623657](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44966623657)
scanned SHA `59d40e58823bab24114f508204a6732dc6c9f06a`; its machine-readable image and policy
reports are in [artifact 14731604483](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44966623657/artifacts/14731604483).
All selected runtime images have zero Critical and zero blocked High findings. The report contains
107 accepted High package occurrences: API 50, Web 48, OpenTelemetry Collector 1, Prometheus 2,
Tempo 2, Grafana 4, Kafka 0, and custom TimescaleDB 0. Each accepted finding matches an exact
image/CVE/package risk record; the policy checker verified that records were active on scan date.

The 15 earlier exception records had expired on November 18 or 20. Commit `f8dfe32`, dated
November 21, explicitly reviewed and replaced them, and added five exact reviews for newly
surfaced findings. The resulting 20 records all state `reviewed_on: 2026-11-21` and expire
December 5; none is an unrecorded or silent expiry extension. The old zlib exception for
`CVE-2026-76844` remains removed. The final API/Web images contain patched Debian zlib, and Kafka
contains Alpine zlib 1.4-r0. The exact scan reports neither zlib CVE in selected images.

The upstream `timescale/timescaledb:2.30.2-pg17` scan separately reports 271 High and 3 Critical
occurrences. This upstream image is not selected for runtime: the custom
`vehicle-platform-timescaledb:local` image scans with zero High and zero Critical. These findings
remain visible in the raw artifact and are not described as fixed in the upstream image.

## Phase 10 previous scan — 2026-11-21

Security run [44945659454](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44945659454)
scanned commit `54cf982445e21b9d4eb2cb268525a1b8e3bf0e75`; its raw scan artifact is
[14724120634](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/44945659454/artifacts/14724120634).
The scan completed, but the Security job failed closed because the policy still contained 15
expired exception records (13 expired November 18 and two expired November 20). Commit `f8dfe32`
then explicitly reviewed those records and added five exact image/CVE/package reviews. The fresh
November 22 exact-head result above supersedes this failed receipt.

The exact selected-image inventory was API 50 High / 0 Critical, Web 48 / 0, custom TimescaleDB
0 / 0, Kafka 3 / 0, OpenTelemetry Collector 1 / 0, Prometheus 2 / 0, Tempo 2 / 0, and Grafana
4 / 0. The API/Web scans also found newly published OpenSSL `CVE-2026-124709`; the four
observability images each reported `CVE-2026-78661` in `golang.org/x/net`. The updated policy
records an explicit November 21 review for the 15 previously expired High exception records
present in the raw scans and five additional exact image/CVE/package reviews for newly reported
findings. Each is short-lived through December 5, retains the affected package and image, states
the runtime boundary and remediation condition, and does not claim the binary is fixed. The
passing exact-head scan above verifies those records against the selected images.

The same artifact separately reports 271 High and 3 Critical occurrences in the upstream
`timescale/timescaledb:2.30.2-pg17` image. This is not the selected runtime image: the repository
rebuilds the helper binaries and removes `timescaledb-parallel-copy`; the actual
`vehicle-platform-timescaledb:local` scan contains zero High and zero Critical. Both reports are
retained and the upstream findings are not described as fixed by the scan of our custom image.

The prior API/Web zlib exception for `CVE-2026-76844` expired November 12 and remains removed.
The fresh artifact shows no zlib CVE in either final API/Web image; it does show
`CVE-2026-85091` in the upstream Alpine Timescale image, while our rebuilt Timescale runtime has
no High or Critical findings. The Kafka Dockerfile now pins the scanner-reported fixed Alpine
versions for `musl`, `musl-utils`, and `libfontenc`; the exact-head scan above confirms zero High
and Critical findings for the rebuilt Kafka image. No scanner is disabled, and no finding is hidden
or downgraded.

## Web framework security update — 2026-11-21

The local build's security guard rejected Next.js 16.4.1. The 2026-11-03 Next.js
security release identifies a High cross-tenant cache disclosure in affected
16.4.x releases and lists 16.4.5 as patched. The repository now pins `next` and
`eslint-config-next` to 16.4.6; the production build completed with that version.
The lockfile refresh reused the package cache and downloaded 12 packages. This
does not replace the required exact-image scan or current `pnpm audit` receipt.

The 2026-11-21 locked Python dependency audit initially found
[`CVE-2026-126360` / `GHSA-mf5v-w3w3-f6cg`](https://github.com/advisories/GHSA-mf5v-w3w3-f6cg)
in `opentelemetry-api` 1.45.1. The API and SDK are now pinned to 1.45.2, and
SQLAlchemy instrumentation plus semantic conventions were aligned to 0.66b2 to
keep the lock compatible. The repeated locked `pip-audit` check reports no known
Python vulnerabilities. The full security workflow and exact-image scan remain
required for the final SHA.

The earlier zlib exception for `CVE-2026-76844` expired on 2026-11-12 and was
removed after the 2026-11-14 rebuilt application images contained a newer
`zlib1g` package with neither reported zlib CVE. No zlib expiry was extended.
The 15 other records were later explicitly re-reviewed on November 21, with
five additional exact reviews for new findings; the current status and scan
evidence appear at the top of this report.

## Local application-image refresh — 2026-11-14

Fresh, uncached API and Web builds installed Debian Trixie `zlib1g`
`1:1.3.dfsg+really1.3.1-1+deb13u1`. Both Dockerfiles now reject older versions.
Trivy 0.75.0 with a refreshed vulnerability database found neither `CVE-2026-76844`
nor `CVE-2026-85091` in either rebuilt image. Their exception records were removed;
the expired record was not extended. The remaining local image scans contained 47 High occurrences in API
and 46 in Web, zero Critical, and zero unaccepted findings under the remaining,
unchanged risk records. These findings remain subject to their stated expiry dates.
This is local image evidence; the complete image set and final commit still require CI.

## Latest exact-head Security scan — 2026-11-06

Security run [`42236159288`](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/42236159288)
passed repository policy on implementation SHA `801caee54086701ff8ef55c36b69a0b5aa1c4adc`.
The machine-readable reports are in
[`container-security-43073c13dd12ecb36defc00d0becefd3bb833d7c`](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/42236159288/artifacts/13511327058).
There were 101 accepted High package occurrences, zero Critical findings and zero blocked Highs:

| Component               | Selected image                       | High / accepted | Critical | Policy |
| ----------------------- | ------------------------------------ | --------------: | -------: | ------ |
| API                     | `vehicle-platform-api:local`         |         49 / 49 |        0 | PASS   |
| Web                     | `vehicle-platform-web:local`         |         48 / 48 |        0 | PASS   |
| TimescaleDB             | `vehicle-platform-timescaledb:local` |           0 / 0 |        0 | PASS   |
| Kafka                   | `vehicle-platform-kafka:local`       |           0 / 0 |        0 | PASS   |
| OpenTelemetry Collector | pinned 0.164.0 image                 |           0 / 0 |        0 | PASS   |
| Prometheus              | pinned 3.15.1 image                  |           0 / 0 |        0 | PASS   |
| Tempo                   | pinned 3.0.5 image                   |           1 / 1 |        0 | PASS   |
| Grafana                 | pinned 12.4.14 image                 |           3 / 3 |        0 | PASS   |

Accepted Highs remain visible time-bounded risk, not fixed findings. Freshly surfaced API/Web
records include SQLite `CVE-2026-119374` and `CVE-2026-119379` and zlib `CVE-2026-85091`; they
were reviewed 2026-11-06 and expire 2026-11-20. Prior Debian and vendor records retain their
individual November 12 or 18 expiries. Details and exact scope are in
[`phase-9h-security-review.md`](phase-9h-security-review.md) and
[`container-risk-acceptance.yaml`](container-risk-acceptance.yaml). The Security job also passed
filesystem/IaC, locked dependency, secret scans, Dependency Review and both CodeQL jobs. This scan
proves only the implementation SHA; current exact-head image and delivery results are linked from
[PR #57 checks](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/pull/57/checks).

## Reviewed exact-head scan — 2026-11-05

Security run [`42112442920`](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/42112442920)
scanned PR head `e27dbc264558b6468846b5929ad197fa8b89cd94` with Trivy 0.76.1 and passed the
repository policy at that revision. The Security job does not retain downloadable Trivy JSON; its exact image
results are in the run log. All selected runtime images had zero Critical and zero unaccepted High
findings (95 accepted High package occurrences): API 46/46 accepted, Web 45/45, Tempo 1/1, and
Grafana 3/3. Kafka, TimescaleDB, Collector, and Prometheus each had zero High and zero Critical.
These are policy-accepted residual findings, not a claim that the affected binaries were fixed.

The scan confirms `CVE-2026-76844` in `zlib1g` 1:1.3.dfsg+really1.3.1-1+b1 in API and Web. Debian
bug #1153063 says the Trixie package remains vulnerable and provides a backport patch, while Debian
has not published a fixed stable package. The exact API/Web record is time-limited through
2026-11-12 in [`container-risk-acceptance.yaml`](container-risk-acceptance.yaml). The vulnerability
requires a failed underlying write followed by another gzip write; a repository search found no
direct zlib/gzip API calls, but does not prove that runtime dependencies cannot reach the code.
See [Debian bug #1153063](https://go.mail-archive.com/debian-bugs-dist%40lists.debian.org/msg2131737.html)
and the [CVE description](https://www.suse.com/security/cve/CVE-2026-76844.html). This remains a
recorded short-lived risk, not a remediation claim. The prior run on `5e402da` correctly failed
because this finding had no accepted record at that time; the new record was reviewed and then
confirmed by the final-image scan.

## Canonical Phase 9H scan — 2026-11-04

The canonical Docker/full-stack workflow built and scanned the Phase 9H PR image set at
`0ed6553243346e7bf37854d7722ea14570ea6eba` with Trivy 0.76.1 and its refreshed 2026-11-04
database (run [`41890926830`](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/41890926830)).
The exact reports are retained in that run's `security/images/` artifact. Selected runtime images
had 93 High package occurrences and zero Critical findings:

| Component               | Selected image                       |             Findings | Review                                                                         |
| ----------------------- | ------------------------------------ | -------------------: | ------------------------------------------------------------------------------ |
| API                     | `vehicle-platform-api:local`         | 45 High / 0 Critical | Eight previously reviewed Debian CVEs plus `CVE-2026-119373` in `libsqlite3-0` |
| Web                     | `vehicle-platform-web:local`         | 44 High / 0 Critical | Eight previously reviewed Debian CVEs plus `CVE-2026-119373` in `libsqlite3-0` |
| TimescaleDB             | `vehicle-platform-timescaledb:local` |  0 High / 0 Critical | Rebuilt helper binaries; vulnerable parallel-copy binary removed               |
| Kafka                   | `vehicle-platform-kafka:local`       |  0 High / 0 Critical | Patched runtime image                                                          |
| OpenTelemetry Collector | 0.164.0, pinned digest               |  0 High / 0 Critical | Core distribution selected in place of affected contrib image                  |
| Prometheus              | 3.15.1, pinned digest                |  0 High / 0 Critical | No current High or Critical findings                                           |
| Tempo                   | 3.0.5, pinned digest                 |  1 High / 0 Critical | `CVE-2026-116587`, embedded go-jose 4.1.4                                      |
| Grafana                 | 12.4.14, pinned digest               |  3 High / 0 Critical | `CVE-2026-116587`, `CVE-2026-21728`, `CVE-2026-28377`                          |

The separate upstream TimescaleDB base scan reported 96 High and 3 Critical occurrences. Those
findings are not in the selected runtime: the repository rebuilds `gosu` and `timescaledb-tune`
with its pinned Go builder and removes `timescaledb-parallel-copy`; the selected final image scan
reported zero High and Critical findings.

The API and Web counts include 89 package occurrences across nine Debian CVEs. The ninth,
`CVE-2026-119373`, is in `libsqlite3-0` 3.46.1-7+deb13u2. [Debian's tracker](https://security-tracker.debian.org/tracker/CVE-2026-119373)
describes the affected Trixie package and the FTS5 prefix-query preconditions; the application has no FTS5 tables or
`MATCH` queries and uses PostgreSQL for vehicle records. The exact image/CVE/package exposure
review is in [`phase-9h-security-review.md`](phase-9h-security-review.md), and all accepted records
are listed in [`container-risk-acceptance.yaml`](container-risk-acceptance.yaml). No Criticals,
unlisted findings, scanner exclusions or severity downgrades are accepted. The prior run correctly
failed policy enforcement because 12 records had expired; after reviewing current evidence, 13
exact records are now time limited through 2026-11-18. Their matching against the retained reports
passed local policy preflight, but the refreshed policy still requires a new Security workflow and
canonical full-stack run on the final Phase 9H SHA.

The selected image scan is not yet a clean vulnerability result: it contains accepted, time-limited
High findings. Acceptance depends on those exact records matching, the expiry being enforced, and
the final-head CI scans passing. The canonical run at the SHA above also failed generic E2E and
stopped Phase 9H before disposable-database/browser acceptance; it is historical diagnostic
evidence, not final delivery validation.

## Current Alpine package refresh — 2026-12-11

The canonical CI run on 2026-12-11 exposed that Alpine's v3.23 and v3.24 repositories had
advanced `libexpat` from the previously pinned `2.10.0-r0` to `2.11.0-r0`. The hardened
TimescaleDB image inherits Alpine v3.23; the pinned Apache Kafka 4.2.2 image uses Alpine 3.24.2.
Both Dockerfiles now pin `libexpat=2.11.0-r0`. Other explicit Kafka Alpine package pins remain
available in the v3.24 repository at this review. The new exact-SHA CI run must rebuild and scan
both images and rerun disposable database and stack acceptance before this refresh is verified.

## Previous Alpine package refresh — 2026-11-04

The canonical CI image build exposed that Alpine's repository had advanced `libexpat` to
`2.10.0-r0` while the hardened TimescaleDB and Kafka recipes still pinned `2.9.0-r0`. Both
Dockerfiles now pin the patched package version selected by `apk upgrade`. The images must be
rebuilt, scanned, and integration-tested on the final Phase 9H commit before this refresh is
considered verified.

## Historical review — 2026-10-30 (superseded)

The current review is [Phase 9H security review — 2026-11-04](phase-9h-security-review.md). This
section preserves the previous exact-image scan and its risk analysis for reference; its image
findings and exception dates are not current acceptance evidence. The November review refreshed
Trivy, scanned current observability candidates, replaced the affected Collector distribution,
reviewed the expired records against the new reports and vulnerability status, and recorded the
resulting short-lived exact-image acceptances.

Fresh Trivy 0.75.0 scans used the refreshed vulnerability database and the exact images selected in
`compose.yaml`. All selected images have zero Critical findings. API and Web retain their analyzed
Debian package findings under exact-image exceptions that expire on 2026-11-01. The refreshed
observability images remove the expired Go standard-library findings from the previous review.

| Component               | Selected image                                                                                                                                                                     | Fresh findings        | Review                                                                                                 |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------ |
| TimescaleDB             | `vehicle-platform-timescaledb:local`                                                                                                                                               | 0 High / 0 Critical   | Fresh hardened local image; helpers use the pinned patched Go toolchain.                               |
| API                     | `vehicle-platform-api:local`                                                                                                                                                       | 44 High / 0 Critical  | Existing exact package/image exceptions, all expiring 2026-11-01.                                      |
| Web                     | `vehicle-platform-web:local`                                                                                                                                                       | 43 High / 0 Critical  | Existing exact package/image exceptions, all expiring 2026-11-01.                                      |
| Kafka                   | `vehicle-platform-kafka:local`                                                                                                                                                     | 0 High / 0 Critical   | Fresh image scan after the Brotli and Kafka library fixes.                                             |
| OpenTelemetry Collector | [`0.164.0`](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.164.0) at `sha256:340c9ca6a36617084c6661bdc4f0fe92b7cda5a805d61673ec8db375fddc522b` | 1 High / 1 unique ID  | `CVE-2026-116587` in `go-jose` 4.1.5; the configured pipeline has no JWT/JWK authentication extension. |
| Prometheus              | [`v3.15.1`](https://github.com/prometheus/prometheus/releases/tag/v3.15.1) at `sha256:fa3302279710be2f21a8301ec17a8b4f2301fd829bd113839b3b6b02b6f191a2`                            | 0 High / 0 Critical   | Fresh scan; the previous Go findings are absent.                                                       |
| Tempo                   | [`3.0.5`](https://github.com/grafana/tempo/releases/tag/v3.0.5) at `sha256:54bfbf8713813b5eb56e0ddf580553f48f9d55d7d8b15159159c91ecfdb5b949`                                       | 1 High / 1 unique ID  | `CVE-2026-116587` in `go-jose` 4.1.4; local storage, no OIDC/JWT/JWK authentication.                   |
| Grafana                 | [`12.4.14`](https://github.com/grafana/grafana/releases/tag/v12.4.14) Alpine at `sha256:ae509d9ae8c1021ca32ec370a9ca975d40165eda9fccd1e1102d317ff8787cd7`                          | 3 High / 3 unique IDs | `CVE-2026-116587`, `CVE-2026-21728`, and `CVE-2026-28377` in embedded Go modules.                      |

There are 92 High package occurrences across all selected images and zero Critical findings. The 87
API/Web occurrences remain the previously analyzed Debian package findings; the five observability
occurrences are listed above. Kafka's upstream `snappy-java` 1.1.10.7 was replaced with the fixed
1.1.10.9 artifact after the fresh CI scan found CVE-2026-108106 and CVE-2026-93451; the artifact is
SHA-256 pinned in the Dockerfile. The active Grafana and Tempo service ports bind to `127.0.0.1`.
Grafana uses anonymous Viewer access with no configured OIDC/JWT provider. Collector and Tempo
configuration expose no JWK parsing path; Tempo stores blocks locally and has no S3 SSE-C key. These
controls narrow the relevant attack paths and do not remove any binary-level finding.

The image/CVE/package exceptions are explicitly recorded in
`container-risk-acceptance.yaml`, reviewed on 2026-10-30, and expire on 2026-11-02 for the three
remaining observability CVEs. The API/Web exceptions expire on 2026-11-01. The Go-JOSE advisory
fixes the JWK denial of service in version 4.1.6 or later ([vendor advisory](https://github.com/go-jose/go-jose/security/advisories/GHSA-mgcc-cww5-fp2q)). The Tempo query and S3 key issues are documented in the [Tempo changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md). Replace each affected vendor image when a compatible build includes the fixes, then rescan and remove the exception. Unlisted High and any Critical findings remain blocking.

Grafana 13.3.0-ubuntu was also scanned as a newer candidate and had 39 High occurrences, so it was not selected. The patched Tempo 3.0.5 runtime has no High finding for the embedded Tempo query or S3-key advisories reported inside Grafana; Tempo uses local storage in this repository. A scanner match in a bundled module is retained as a visible, expiring residual risk rather than described as remediated.

Tempo 3.0.5 keeps the existing Tempo 3 configuration migration: it removes the legacy top-level
`compactor` block ([migration guide](https://grafana.com/docs/tempo/latest/set-up-for-tracing/setup-tempo/migrate-to-3/)). The local monolithic configuration keeps the seven-day block-retention setting under
`backend_worker.compaction`, matching the [Tempo 3 local configuration](https://grafana.com/docs/tempo/latest/set-up-for-tracing/setup-tempo/deploy/locally/linux/).
The canonical Docker and full-stack workflow remains the final commit-tied acceptance evidence.

## Historical review — 2026-10-17 (superseded)

The earlier image review selected Tempo 3.0.4, Grafana 12.4.13, Collector 0.162.0 and Prometheus
3.15.0. Its findings and candidate comparison are retained in the Git history; the current review
above uses the refreshed 2026-10-30 Trivy database and supersedes its counts and expiry dates.

## Historical disposition — 2026-10-01 (superseded)

**Blocking; no exception is accepted for an unbuilt image.** The prior inspected API and Web
runtime images each reported 44 High occurrences and no Critical occurrences. Grouping the
machine-readable Trivy output produced eight unique CVEs; the 44 count was package occurrences,
not 44 vulnerabilities. Docker is not installed in the current closure environment, so the final
Dockerfiles could not be rebuilt or rescanned and the prior result cannot be promoted to current
acceptance evidence.

Both application images use Debian 13 (Trixie) slim runtime bases. The prior package versions below
match the Debian Trixie versions reported by the Debian Security Tracker. All packages were present
in the final runtime layers rather than only in a builder. They are OS/base-image packages, not
Python or Node production dependencies. The locked production dependency audits were rerun and
reported no known vulnerabilities.

## Unique finding inventory

| CVE                                                                          | Source / binary package(s)                                                                                    | Installed        | Upstream fixed version                                                          | Images / occurrences | Runtime exposure and disposition                                                                                                                                                                                                              |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ---------------- | ------------------------------------------------------------------------------- | -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [CVE-2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720) | ncurses / libncursesw6, libtinfo6, ncurses-base, ncurses-bin                                                  | 6.5+20250216-2   | Debian unstable 6.6+20260608-2; no Trixie DSA                                   | API, Web / 4 each    | Flaw is in the `infocmp` CLI. The services do not invoke it and run without shell-driven input. Keep base patched; replace with a fixed stable Trixie package when published.                                                                 |
| [CVE-2026-16742](https://security-tracker.debian.org/tracker/CVE-2026-16742) | systemd / libsystemd0, libudev1                                                                               | 257.13-1~deb13u1 | upstream 258.10/261.2; Debian unstable 262-1; no Trixie DSA                     | API, Web / 2 each    | Exploitation requires a local logged-in `systemd-homed` user. Containers do not run systemd/homed, have one non-root service user, drop all capabilities and are read-only. Refresh when Trixie publishes a fix.                              |
| [CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369) | acl / libacl1                                                                                                 | 2.3.2-2          | upstream/Debian unstable 2.4.0; planned for a Trixie point release              | API, Web / 1 each    | Requires a privileged caller using pathname ACL APIs on attacker-controlled paths. The applications neither call ACL APIs nor run privileged; read-only filesystems further constrain writes. Refresh at the next fixed Trixie point release. |
| [CVE-2026-76642](https://security-tracker.debian.org/tracker/CVE-2026-76642) | util-linux / bsdutils, libblkid1, liblastlog2-2, libmount1, libsmartcols1, libuuid1, login, mount, util-linux | 2.41.5-0+deb13u1 | Debian unstable 2.42.3-1; no Trixie DSA                                         | API, Web / 9 each    | Requires privileged mount helpers and post-mount hooks. Runtime is non-root, drops every capability, has no host mount authority and does not invoke `mount`. Refresh when fixed in stable.                                                   |
| [CVE-2026-78408](https://security-tracker.debian.org/tracker/CVE-2026-78408) | util-linux / same nine binaries/libraries                                                                     | 2.41.5-0+deb13u1 | Debian unstable 2.42.4-1; no Trixie DSA                                         | API, Web / 9 each    | Requires a privileged operator invoking `nsenter --join-cgroup` against an attacker-controlled target. `nsenter` is not an application code path and the container has neither privilege nor capabilities. Refresh when fixed in stable.      |
| [CVE-2026-78409](https://security-tracker.debian.org/tracker/CVE-2026-78409) | util-linux / same nine binaries/libraries                                                                     | 2.41.5-0+deb13u1 | Debian unstable 2.42.3-1; no Trixie DSA                                         | API, Web / 9 each    | Requires an fstab-authorized unprivileged mount and Linux 6.15+ detached-tree path. The runtime does not invoke mounts, supply attacker-controlled fstab entries or retain mount capabilities. Refresh when fixed in stable.                  |
| [CVE-2026-78410](https://security-tracker.debian.org/tracker/CVE-2026-78410) | util-linux / same nine binaries/libraries                                                                     | 2.41.5-0+deb13u1 | Debian unstable 2.42.3-1; no Trixie DSA                                         | API, Web / 9 each    | Requires SUID mount, a configured fstab bind mount and attacker control of its source path. None is exposed by the application; all capabilities are dropped. Refresh when fixed in stable.                                                   |
| [CVE-2026-9538](https://security-tracker.debian.org/tracker/CVE-2026-9538)   | perl / perl-base                                                                                              | 5.40.1-6+deb13u1 | upstream Archive::Tar 3.10; Debian unstable perl 5.42.3-1; Trixie fix postponed | API, Web / 1 each    | Requires processing an attacker-crafted tar through Perl `Archive::Tar`. Neither service executes Perl or accepts archives. Do not add archive processing; refresh after Debian resolves upstream regression concerns.                        |

The occurrence arithmetic is `4 + 2 + 1 + (4 × 9) + 1 = 44` per image. Debian classifies each
stable-suite issue as minor, no-DSA, postponed, or planned for a point release. That differs from
Trivy's High classification but does not erase the scanner result.

## Narrow residual-risk records

Each row above is a finding-specific exposure analysis and remediation tracker. The security owner
is the repository maintainer. Mandatory review is **2026-11-01**, on any Trixie base digest refresh,
or when Debian publishes a fixed stable package, whichever occurs first. Current mitigations for
all eight findings are non-root UID/GID 10001, read-only filesystem, `no-new-privileges`, all Linux
capabilities dropped, no interactive users, and no vehicle-control or archive-upload surface.

These records are **not accepted exceptions in this run**: acceptance requires rebuilding and
rescanning the final runtime images, confirming installed versions and zero Critical findings, and
then reviewer approval. No `.trivyignore`, `--ignore-unfixed`, severity downgrade, excluded runtime
package, or ignored scanner exit code is used.

## Archived scan records

The dated reports below preserve earlier scanner evidence and rationale. Their image selections,
counts, and dispositions are historical; the current inventory and expiry dates are in the
2026-11-04 review at the top of this document.

### Third-party infrastructure scan — pre-hardening (superseded)

An earlier `make security` run reached the remotely retrievable
`timescale/timescaledb:2.30.2-pg17` image even though no local Docker CLI is installed. It found
one High Alpine package issue with a published fix (`libexpat` CVE-2026-93990, 2.8.4-r0 to
2.8.5-r0), plus bundled Go-binary findings: `gosu` contained 21 High and one Critical,
`timescaledb-parallel-copy` contained 29 High and two Critical, and `timescaledb-tune` contained
16 High. Examples of fixed Critical findings are CVE-2025-68121 in Go stdlib within `gosu`
(installed Go 1.24.6; fixed 1.24.13/1.25.7) and CVE-2026-33815 in pgx within
`timescaledb-parallel-copy` (installed 5.7.2; fixed 5.9.0).

Canonical GitHub Actions run
[`36945217453`](https://github.com/Brunobosso98/Vehicle-Intelligence-Platform/actions/runs/36945217453)
failed its image-security stage and final enforcement on this policy violation. A fresh scan of the
exact `2.30.2-pg17` digest found 70 High/Critical occurrences across 39 unique CVEs, including three
Critical findings: CVE-2025-68121 in `gosu` and CVE-2026-33815/CVE-2026-33816 in
`timescaledb-parallel-copy`. Each has a published fixed dependency/runtime version. Docker Hub
currently maps `latest-pg17` to the same digest, so no newer compatible official tag is available.

This upstream image therefore fails the Phase 0 zero-Critical deliverable policy. The repository
does not own those binaries, but must update to a safe supported Timescale release/tag before
closure. The scan driver now continues across every declared image, writes each machine-readable
report, accumulates failures, and exits non-zero at the end. This preserves fail-closed policy while
preventing one vulnerable infrastructure image from hiding the scan status of later images.

The Dockerfiles use multi-stage builds. The API runtime copies only its virtual environment,
Alembic configuration and migrations; uv is builder-only. The Web runtime copies Next standalone
output and static assets and explicitly removes npm/npx; pnpm remains builder-only. Neither recipe
installs compilers or git in the runtime. Python's standard library supplies the API health check,
and Node's built-in `fetch` supplies the Web health check, so curl/wget are unnecessary.

Prior runtime execution confirmed UID 10001. Compose declares read-only roots, `/tmp` tmpfs,
all capabilities dropped and `no-new-privileges`. Those controls and runtime contents require a
fresh image inspection before current acceptance. The database scan **FAILED**. Third-party findings
remain advisory-tracking responsibilities rather than first-party code ownership, but complete scan
evidence is still a Phase 0 prerequisite. The next canonical run will exercise the non-fail-fast scan
driver and retain per-image evidence for API, Web, Collector, Prometheus, Tempo, and Grafana even
when the database image continues to violate policy.

### Canonical rerun 36952758342 — historical

The hardened database runtime now scans with **0 Critical and 0 High** findings. Prometheus 3.15.0
also scans with **0 Critical and 0 High**. API/Web retain only the eight previously analyzed Debian
Trixie High CVEs and are evaluated through exact image/CVE/package acceptance records that expire
2026-11-01; any unlisted High or any Critical remains blocking.

Tempo 2.10.8, the latest patch in the existing 2.10 line, scans with 0 Critical and 12 High findings.
Grafana 12.4.12, the latest 12.4 patch, scans with 0 Critical and 2 High findings. Those exact
third-party findings are recorded with a shorter 2026-10-15 expiry because remediation requires a
vendor refresh or an explicitly tested Tempo 3/Grafana 13 migration. The observability profile binds
its administrative endpoints to loopback and is not a production deployment.

The available major-version candidates were also scanned before accepting that residual risk.
Tempo 3.0.3 retained the same 12 High findings, while Grafana 13.2.2 increased the result to 104 High
occurrences across 33 unique advisories. Neither candidate is a security remediation, and adopting
either would add major-version compatibility risk without reducing the relevant findings. The
working 2.10.8 and 12.4.12 releases therefore remain selected, with every exception scoped to its
exact immutable image digest. Collector 0.161.0 and Prometheus 3.15.0 were likewise digest-pinned;
both produced zero Critical and zero High findings in the canonical scan.

At that earlier scan, OpenTelemetry Collector 0.162.0 had no published container manifest, so the
repository retained 0.161.0. The 0.162.0 manifest is now published. The 2026-10-09 refresh moves
to its exact multi-platform digest and checks it under the same fail-closed policy.

### 2026-10-09 Go advisory refresh — historical

The same database refresh found four High occurrences in the first-party hardened TimescaleDB
image: the two Go advisories below appeared in each of `gosu` and `timescaledb-tune`, which had
been compiled with Go 1.26.6. The helper builder now uses the pinned official Go 1.26.9 image
digest. A fresh build confirmed both helpers and PostgreSQL start, and a scan of the rebuilt
runtime image reports **zero High and zero Critical** findings. No database-image exception was
added.

The refreshed Trivy database reported two newly published Go standard-library High findings in
the pinned observability images. The exact image scans found 2 Collector, 4 Prometheus, 2 new
Tempo and 6 new Grafana occurrences, with zero new Critical findings. The extra Prometheus and
Grafana occurrences are repeated embedded binaries, not additional CVEs. The full image scans
still enforce every pre-existing finding through `container-risk-acceptance.yaml`.

The [Go advisory for CVE-2026-78667](https://pkg.go.dev/vuln/GO-2026-6609) describes CPU
exhaustion in `net/http` file-serving functions when parsing a Range header with many small ranges.
The [Go advisory for CVE-2026-97031](https://pkg.go.dev/vuln/GO-2026-6607) describes memory
exhaustion from malformed TLS ECH outer-extension references. Both were published on 2026-10-08
and are fixed in Go 1.26.9 or 1.27.2. Collector 0.162.0 contains Go 1.26.8, Prometheus 3.15.0
contains 1.27.1, Tempo 2.10.8 contains 1.26.5, and Grafana 12.4.12 contains 1.26.6 in the
scanned binaries. These are the latest compatible published image releases currently selected;
the Go fixes had not yet reached them at this scan.

The four images are enabled only by the local observability Compose profile, which publishes
their HTTP ports to `127.0.0.1`. This limits the Range-header denial-of-service path to local
callers. The profile configures no TLS/ECH listener, so the ECH server path is not exposed. Exact
image/CVE/package exceptions expire on 2026-10-15. The repository maintainer must refresh each
digest when a vendor image built with a fixed Go version is available; no Critical finding is
accepted.

### 2026-10-10 Kafka dependency refresh — historical

The Phase 7B Security run for commit `147b0332fcd712328ba757d97d12d61195514392` found one
unaccepted High finding in `vehicle-platform-kafka:local`: `CVE-2026-106451` in the bundled
`at.yawk.lz4:lz4-java` 1.11.2 JAR. The exact Trivy report is retained in the Phase 0 full-validation
artifact for that SHA. Kafka 4.2.2 brought in 1.11.2; the vulnerability record marks versions before
1.11.4 affected. This first-party image fix replaces the bundled JAR with 1.11.4 during its build.

The replacement is downloaded from Maven Central and checked against SHA-256
`58c8e0b813960d2a248e050c353baea73139b48a2ffc55382d42c69707e17325` before installation. The
superseded `lz4-java-*.jar` is removed from `/opt/kafka/libs`; no risk exception or scanner exclusion
is added. The rebuilt Kafka image must pass the same full Trivy image policy and Kafka integration
checks before the repair is considered validated.

### 2026-10-10 Go HTTP/2 advisory refresh — historical

The refreshed Trivy database also reports [`CVE-2026-78669` (Go advisory GO-2026-6611)](https://pkg.go.dev/vuln/GO-2026-6611)
in the four pinned observability images: in `golang.org/x/net` and Go's `stdlib`. It affects HTTP/2
flow-control handling and is fixed in `golang.org/x/net` 0.60.0 and Go 1.26.9/1.27.2. The exact-image scans show installed
versions from `x/net` 0.56.0–0.59.0 and Go 1.26.5–1.27.1. The records cover only those four immutable
digests and those two package identities; they expire on 2026-10-15. The existing narrow acceptance
is temporary because no current stable vendor image in the repository is built with the fixed
versions. The official schedules list Collector 0.163.0 for 2026-10-12 and Prometheus 3.16 for
2026-10-21; Tempo 3.1.0 and Grafana 13.2.2 candidates were also scanned and still contain the
affected standard library and `x/net` versions.

The impact is constrained by the supported local profile. All published observability ports bind to
`127.0.0.1`; Collector accepts OTLP/HTTP on 4318, Tempo accepts OTLP/HTTP on 4318 and serves HTTP on
3200, Prometheus scrapes only fixed internal HTTP targets, and Grafana serves HTTP on 3000. The
checked-in configuration enables no TLS or HTTP/2 listener. This reduces the relevant exposure to
local callers and the isolated Compose network; it does not make the scanner finding disappear.
Each pinned image remains scheduled for replacement and a fresh full scan before the short expiry.

### 2026-10-19 Alpine expat refresh — historical

A refreshed Trivy 0.75.0 database identified `CVE-2026-77214` in `libexpat` 2.8.5-r0 in the
cached local TimescaleDB and Kafka images. Alpine 3.23 and 3.24 publish the fixed `libexpat`
2.9.0-r0 package. Both image build recipes now install that exact package version after their
Alpine upgrade step. The rebuilt TimescaleDB and Kafka images both scan with zero High/Critical
findings. The immutable upstream TimescaleDB scan remains retained separately and does not
represent the hardened local runtime.

Trivy's default Java database mirror returned an image-pull credential error in this environment.
The security script now selects the official GHCR Java database repository explicitly, matching the
GHCR source already used for Trivy's vulnerability database. The full local `make security` gate
passed with this source on 2026-10-19.
