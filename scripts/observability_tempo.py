"""Query Tempo through a disposable probe on its isolated backend network."""

import asyncio
import json
import re


async def _run_probe(arguments: tuple[str, ...], timeout_seconds: int) -> bytes:
    if not 1 <= timeout_seconds <= 120:
        raise ValueError("tempo_query_arguments_invalid")
    command = (
        "docker",
        "compose",
        "-f",
        "compose.yaml",
        "-f",
        "infra/docker/observability/compose.yaml",
        "--profile",
        "observability-query",
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "tempo-query",
        *arguments,
    )
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        async with asyncio.timeout(timeout_seconds + 30):
            output, _errors = await process.communicate()
    except TimeoutError:
        process.kill()
        await process.wait()
        raise TimeoutError("tempo_query_container_timeout") from None
    if process.returncode != 0:
        raise RuntimeError("tempo_query_container_failed")
    return output


async def query_tempo_trace(trace_id: str, *, timeout_seconds: int = 60) -> dict:
    if not re.fullmatch(r"[a-f0-9]{32}", trace_id):
        raise ValueError("tempo_query_arguments_invalid")
    output = await _run_probe((trace_id, str(timeout_seconds)), timeout_seconds)
    try:
        trace = json.loads(output)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("tempo_query_output_invalid") from None
    if not isinstance(trace, dict) or not isinstance(trace.get("batches"), list):
        raise TypeError("tempo_query_output_invalid")
    return trace


async def check_tempo_ready(*, timeout_seconds: int = 60) -> None:
    output = await _run_probe(("--ready", str(timeout_seconds)), timeout_seconds)
    if output.strip() != b"ready":
        raise RuntimeError("tempo_readiness_output_invalid")
