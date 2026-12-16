"""Keep Phase 11 test egress fenced without disconnecting GitHub Actions."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FENCE_HELPER = ROOT / "scripts/lib/phase11-egress-fence.sh"


def test_phase11_fence_preserves_only_established_runner_egress(tmp_path: Path) -> None:
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    command_log = tmp_path / "firewall-commands.txt"
    for executable in ("iptables", "ip6tables"):
        stub = fake_bin / executable
        stub.write_text(
            '#!/usr/bin/env bash\nprintf "%s %s\\n" "${0##*/}" "$*" >> "$FIREWALL_TEST_LOG"\n',
            encoding="utf-8",
        )
        stub.chmod(0o755)

    environment = os.environ.copy()
    environment["PATH"] = f"{fake_bin}:{environment['PATH']}"
    environment["FIREWALL_TEST_LOG"] = str(command_log)
    # The shell text is fixed; PATH resolves only the firewall stubs created above.
    subprocess.run(  # noqa: S603 - fixed shell command and controlled temporary fixtures.
        [
            "/usr/bin/bash",
            "-c",
            "set -euo pipefail; "
            'source "$1"; '
            'iptables -N "$2"; '
            'phase11_add_ipv4_egress_fence_rules "$2" "$3"; '
            'ip6tables -N "$2"; '
            'phase11_add_ipv6_egress_fence_rules "$2"',
            "phase11-egress-test",
            str(FENCE_HELPER),
            "P11TEST",
            "172.20.0.5",
        ],
        check=True,
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )

    commands = command_log.read_text(encoding="utf-8").splitlines()
    assert commands == [
        "iptables -N P11TEST",
        "iptables -A P11TEST -o lo -j ACCEPT",
        "iptables -A P11TEST -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
        "iptables -A P11TEST -p tcp -d 172.20.0.5/32 --dport 5432 -j ACCEPT",
        "iptables -A P11TEST -j REJECT",
        "iptables -I OUTPUT 1 -j P11TEST",
        "ip6tables -N P11TEST",
        "ip6tables -A P11TEST -o lo -j ACCEPT",
        "ip6tables -A P11TEST -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
        "ip6tables -A P11TEST -j REJECT",
        "ip6tables -I OUTPUT 1 -j P11TEST",
    ]
