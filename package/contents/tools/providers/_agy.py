# SPDX-FileCopyrightText: 2026 SLASHLogin
# SPDX-License-Identifier: GPL-3.0-or-later
"""Antigravity quota from the agy CLI's own usage report.

`agy -p /usage` prints the quota summary Antigravity's Model Quota view shows.
It answers from the login agy already holds, so no token is read here, and
print mode sends no model prompt.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Mapping

from ._sdk import Context, dig, error, num, ok, unauthenticated, unknown, window

USAGE_ARGS = ("-p", "/usage", "--output-format", "json")
REPORT_TIMEOUT_SECONDS = 20
AUTH_DETAIL = "Sign in with agy to read usage"
API_KEY_DETAIL = "Antigravity API key sessions have no account quota"
# Period labels in the widget's convention: the popup capitalises them, and the
# panel treats a label ending in "7d" as a weekly window.
PERIODS = {"5h": "5h", "weekly": "7d"}
FAMILIES = {"gemini models": "Gemini", "claude and gpt models": "Claude/GPT"}


def program(ctx: Context) -> str | None:
    """The agy CLI on PATH, or in the installer's default location."""
    found = ctx.which("agy")
    if found:
        return found
    fallback = ctx.path("~/.local/bin/agy")
    return str(fallback) if fallback.is_file() and os.access(fallback, os.X_OK) else None


def auth_error(text: Any) -> str | None:
    """The sign-in detail when agy asks for a login or runs on an API key."""
    if not isinstance(text, str):
        return None
    lowered = text.lower()
    if any(marker in lowered for marker in (
        "authentication required",
        "waiting for authentication",
        "authentication failed",
        "not authenticated",
        "not logged in",
    )):
        return AUTH_DETAIL
    if "api key" in lowered or "gemini_api_key" in lowered:
        return API_KEY_DETAIL
    return None


def kill_session(process: subprocess.Popen[Any]) -> None:
    """SIGKILL whatever is still running in the process group of a report."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except OSError:
        pass


def wait(process: subprocess.Popen[Any], stderr_file: Any, timeout: float) -> str | None:
    """Wait for agy; the reason to give up on it, or None once it exited.

    A signed-out agy blocks for a minute on its OAuth callback, so its sign-in
    prompt ends the wait early.
    """
    deadline = time.monotonic() + timeout
    while process.poll() is None:
        stderr_file.seek(0)
        detail = auth_error(stderr_file.read())
        if detail is not None:
            return detail
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return f"Antigravity usage report timed out after {timeout:g}s"
        time.sleep(min(0.05, remaining))
    return None


def usage_report(
    executable: str, environment: Mapping[str, str], timeout: float = REPORT_TIMEOUT_SECONDS
) -> tuple[dict[str, Any] | None, str | None]:
    """Run agy's usage report and return it, or the reason it is missing.

    This does not go through Context.run: agy starts a language server of its
    own, which would hold that runner's pipes open and outlive every refresh.
    """
    with tempfile.TemporaryDirectory(prefix="limit-widget-agy-") as launchers:
        # agy's sign-in can ask for a browser, and it would open one on every
        # refresh. Failing launchers placed first on PATH keep that silent.
        for name in ("open", "xdg-open"):
            launcher = Path(launchers) / name
            launcher.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            launcher.chmod(0o700)
        env = dict(environment)
        env["AGY_CLI_DISABLE_AUTO_UPDATE"] = "true"
        env["BROWSER"] = "/bin/false"
        env["PATH"] = launchers + os.pathsep + environment.get("PATH", os.defpath)
        with (
            tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as output,
            tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as stderr_output,
        ):
            try:
                process = subprocess.Popen(
                    [executable, *USAGE_ARGS],
                    stdin=subprocess.DEVNULL,
                    stdout=output,
                    stderr=stderr_output,
                    cwd=launchers,
                    env=env,
                    # Its own process group lets kill_session reach the
                    # language server.
                    start_new_session=True,
                )
            except OSError as failure:
                return None, f"Antigravity CLI could not be started: {failure.strerror or failure} ({executable})"
            try:
                gave_up = wait(process, stderr_output, timeout)
            finally:
                kill_session(process)
                process.wait()
            if gave_up is not None:
                return None, gave_up
            output.seek(0)
            stdout = output.read()
            stderr_output.seek(0)
            stderr_text = stderr_output.read()
    try:
        report = json.loads(stdout)
    except ValueError:
        if process.returncode == 0:
            return None, "Antigravity returned invalid usage JSON"
        report = None
    if process.returncode != 0 or dig(report, "status") != "SUCCESS":
        detail = auth_error(stderr_text) or auth_error(dig(report, "error"))
        return None, detail or "Antigravity usage report failed"
    return report, None


def windows(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Quota buckets of a usage report as percent windows.

    A bucket's remaining_fraction runs 0 to 1 and its window is "weekly" or
    "5h". The 5-hour allowance does not apply while the weekly cap is spent,
    so a disabled bucket is left out rather than shown as a 5h window. agy
    1.5.14 marks it "disabled": true with a full fraction; older versions sent
    it with no reset time and nothing left.
    """
    groups = dig(report, "command", "data", "groups")
    ranked: list[tuple[bool, dict[str, Any]]] = []
    for group in groups if isinstance(groups, list) else []:
        buckets = dig(group, "buckets")
        raw_name = dig(group, "name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        family = FAMILIES.get(name.lower(), name)
        for bucket in buckets if isinstance(buckets, list) else []:
            fraction = num(dig(bucket, "remaining_fraction"))
            if fraction is None:
                continue
            reset_at = bucket.get("reset_time")
            if not isinstance(reset_at, str) or not reset_at.strip():
                reset_at = None
            if bucket.get("disabled") is True or (reset_at is None and fraction <= 0):
                continue
            kind = bucket.get("window") if isinstance(bucket.get("window"), str) else ""
            period = PERIODS.get(kind, kind)
            label = " ".join(part for part in (family, period) if part) or "Antigravity"
            item = window(
                str(bucket.get("id") or label),
                label,
                used_percent=round((1 - min(1.0, fraction)) * 100, 6),
                reset_at=reset_at,
            )
            if item:
                ranked.append((period != "5h", item))
    # The panel reads the first window as the session value and the rest as
    # weekly ones, so 5h windows lead and the rest keep their order.
    return [item for _, item in sorted(ranked, key=lambda pair: pair[0])]


def fetch(ctx: Context) -> dict[str, Any] | None:
    """Antigravity's allowances as agy reports them; None without agy."""
    executable = program(ctx)
    if executable is None:
        return None
    report, problem = usage_report(executable, ctx.env)
    if report is None:
        detail = problem or "Antigravity usage report failed"
        return unauthenticated(detail) if detail in (AUTH_DETAIL, API_KEY_DETAIL) else error(detail)
    found = windows(report)
    return ok(found, detail="Antigravity quota") if found else unknown("Antigravity returned no quota buckets")
