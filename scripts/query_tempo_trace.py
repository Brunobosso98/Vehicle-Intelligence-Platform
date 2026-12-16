"""Fetch one complete trace from Tempo inside the isolated Docker network."""

import json
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("tempo_query_arguments_invalid")
    ready_probe = sys.argv[1] == "--ready"
    if not ready_probe and not re.fullmatch(r"[a-f0-9]{32}", sys.argv[1]):
        raise SystemExit("tempo_query_arguments_invalid")
    try:
        timeout_seconds = int(sys.argv[2])
    except ValueError:
        raise SystemExit("tempo_query_arguments_invalid") from None
    if not 1 <= timeout_seconds <= 120:
        raise SystemExit("tempo_query_arguments_invalid")

    opener = build_opener(ProxyHandler({}))
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            endpoint = (
                "http://tempo:3200/ready"
                if ready_probe
                else f"http://tempo:3200/api/traces/{sys.argv[1]}"
            )
            with opener.open(endpoint, timeout=3) as response:
                if response.status == 200:
                    if ready_probe:
                        sys.stdout.write("ready\n")
                        return 0
                    trace = json.loads(response.read())
                    if isinstance(trace, dict) and trace.get("batches"):
                        sys.stdout.write(json.dumps(trace, separators=(",", ":")))
                        sys.stdout.write("\n")
                        return 0
        except HTTPError as exc:
            if exc.code not in {404, 429, 500, 502, 503, 504}:
                raise SystemExit("tempo_query_failed") from None
        except (TimeoutError, URLError):
            pass
        time.sleep(0.5)
    raise SystemExit("tempo_trace_not_ingested")


if __name__ == "__main__":
    raise SystemExit(main())
