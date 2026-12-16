# ADR 0053: Isolate the observability ingest backend

- Status: Accepted
- Date: 2026-12-12
- Decision owners: Vehicle Intelligence Platform maintainers
- Supplements: [ADR 0052](0052-phase11-holdout-and-red-team-gates.md)

## Context

The selected Tempo 3.1.2 image contains two HIGH findings in its OTLP configuration
modules. Tempo accepts OTLP HTTP on port 4318, and the Docker Compose default network
previously made that receiver reachable by every service in the stack. The Grafana
image also carries two HIGH findings in its embedded Tempo module. Trivy's remote
candidate scan found that the official Grafana Ubuntu variant can update its vulnerable
libc packages during image build, while retaining those two embedded-module findings.
The canonical stack declared a loopback Tempo query port, but the internal-only network did
not make that endpoint available to host-side acceptance scripts.

## Decision

- Place Tempo on a dedicated internal `observability_backend` network. Only the
  OpenTelemetry Collector, Grafana and a disposable validation probe also join that
  network. Do not publish Tempo's OTLP receiver or query API to the host. Host-side
  validators query traces through the probe, which has no published ports and runs only
  for the duration of one query.
- Keep the Collector on the default network to receive application telemetry and on
  `observability_backend` to forward traces to Tempo. Grafana stays on the default
  network for Prometheus and joins the backend to query Tempo.
- Build Grafana from a digest-pinned official Ubuntu variant, apply available Ubuntu
  security updates, and fail the build unless the scanned libc fix is installed.
  Include this custom image in `make containers` so the security workflow scans the
  same local image that Compose runs.
- Keep the two Tempo and two Grafana module findings as exact, short-lived HIGH-risk
  exceptions. They are not described as remediated, and the exception expiry requires
  another review.

## Alternatives considered

- Keep every observability service on the default network: rejected because it leaves
  the vulnerable OTLP receiver reachable from unrelated application containers.
- Suppress the two Tempo/Grafana findings: rejected because each remains a HIGH image
  finding and must stay visible to the policy gate.
- Use the Grafana Alpine image: rejected because the scanned candidate retained more
  HIGH OS-package findings than the Ubuntu variant.

## Consequences and risks

The Docker-backed Compose integration and final custom-image scan are required to
validate this network and image configuration; they cannot be proven by YAML parsing
or remote base-image scans. The remaining embedded-module findings are temporarily
accepted for the loopback development observability stack only. Review and replace the
images before the recorded exception expiry.

Host-side trace queries use an ephemeral, backend-only container because the isolated
internal network does not provide the configured Tempo query port to host processes.
