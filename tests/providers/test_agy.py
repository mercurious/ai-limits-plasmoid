#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 SLASHLogin
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for reading Antigravity quota through the agy CLI.

A stand-in agy prints a canned report and records how it was run, so the whole
run is exercised without the real CLI or any account.
"""

from __future__ import annotations

import json
import os
import shlex
import tempfile
import time
import unittest
from pathlib import Path

from testkit import ProviderTestCase, fixture, load

agy = load("_agy")
USAGE = "antigravity/agy-usage.json"
SINGLE = "antigravity/agy-usage-single-bucket.json"


def running(pid):
    """Whether a process is alive; it may vanish while being looked at."""
    try:
        return Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split()[2] != "Z"
    except (FileNotFoundError, ProcessLookupError):
        return False


def labels(report):
    return [item["label"] for item in agy.windows(report)]


class AgyWindowsTest(unittest.TestCase):
    def test_buckets_become_percent_windows(self):
        items = {item["label"]: item for item in agy.windows(fixture(USAGE))}
        # The fixture's disabled 5h bucket is absent rather than exhausted.
        self.assertEqual(list(items), ["Gemini 7d", "Claude/GPT 7d"])
        self.assertAlmostEqual(items["Gemini 7d"]["used_percentage"], 25.0)
        self.assertEqual(items["Gemini 7d"]["resetAt"], "2026-11-29T16:28:57+00:00")
        self.assertAlmostEqual(items["Claude/GPT 7d"]["used_percentage"], 60.0)

    def test_bucket_flagged_disabled_is_skipped_even_when_full(self):
        report = fixture(USAGE)
        report["command"]["data"]["groups"][1]["buckets"][1].update(disabled=True, remaining_fraction=1)
        self.assertEqual(labels(report), ["Gemini 7d", "Claude/GPT 7d"])

    def test_active_five_hour_window_leads_the_weekly_ones(self):
        report = fixture(USAGE)
        report["command"]["data"]["groups"][1]["buckets"][1].update(
            remaining_fraction=0.6, reset_time="2026-11-22T16:00:00Z")
        self.assertEqual(labels(report), ["Claude/GPT 5h", "Gemini 7d", "Claude/GPT 7d"])

    def test_spent_single_bucket_stays_visible_at_zero(self):
        report = fixture(SINGLE)
        report["command"]["data"]["groups"][0]["buckets"][0]["remaining_fraction"] = 0
        items = agy.windows(report)
        self.assertEqual([item["label"] for item in items], ["Gemini 7d"])
        self.assertEqual(items[0]["used_percentage"], 100.0)


class AgyFetchTest(ProviderTestCase):
    provider = "antigravity"

    def setUp(self):
        super().setUp()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def agy_context(self, stdout, *, returncode=0, body=":", **kwargs):
        """A context whose ~/.local/bin/agy runs `body`, then prints stdout."""
        report = self.root / "report.txt"
        report.write_text(stdout if isinstance(stdout, str) else json.dumps(stdout), encoding="utf-8")
        script = f"#!/bin/sh\n{body}\ncat {shlex.quote(str(report))}\nexit {returncode}\n"
        files = {".local/bin/agy": script, **kwargs.pop("files", {})}
        ctx = self.context(files=files, env={"PATH": os.environ["PATH"]}, **kwargs)
        ctx.path("~/.local/bin/agy").chmod(0o755)
        return ctx

    def test_agy_quota_reaches_the_applet(self):
        row = self.normalized(self.agy_context(fixture(SINGLE)))
        self.assertEqual(row["state"], "ok")
        self.assertEqual([(w["label"], w["remaining"]) for w in row["windows"]], [("Gemini 7d", 100.0)])
        self.assertEqual(self.transport.requests, [])

    def test_runs_print_mode_without_updates_or_a_browser(self):
        calls = self.root / "calls.txt"
        ctx = self.agy_context(fixture(SINGLE), body=(
            f'echo "$@" "$AGY_CLI_DISABLE_AUTO_UPDATE" "$BROWSER" "$(command -v xdg-open)" > {shlex.quote(str(calls))}'))
        self.assertEqual(self.fetch(ctx)["state"], "ok")
        self.assertRegex(calls.read_text(encoding="utf-8"),
                         r"^-p /usage --output-format json true /bin/false \S*limit-widget-agy-\S*/xdg-open\n$")

    def test_signed_out_agy_is_abandoned_at_its_prompt(self):
        ctx = self.agy_context("", body="echo 'Waiting for authentication (timeout 60s)...' >&2\nsleep 30")
        started = time.monotonic()
        record = self.fetch(ctx)
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual((record["state"], record["detail"]), ("unauthenticated", agy.AUTH_DETAIL))

    def test_api_key_session_is_unauthenticated(self):
        ctx = self.agy_context("", returncode=2, body="echo '/usage is not available with a GEMINI_API_KEY' >&2")
        record = self.fetch(ctx)
        self.assertEqual((record["state"], record["detail"]), ("unauthenticated", agy.API_KEY_DETAIL))

    def test_failures_are_errors_not_zeros(self):
        for stdout, returncode, detail in (
            (fixture(SINGLE), 1, "Antigravity usage report failed"),
            ({"status": "FAILURE"}, 0, "Antigravity usage report failed"),
            ("not json", 0, "Antigravity returned invalid usage JSON"),
        ):
            with self.subTest(detail=detail, returncode=returncode):
                record = self.fetch(self.agy_context(stdout, returncode=returncode))
                self.assertEqual(record, {"state": "error", "detail": detail})

    def test_hung_report_times_out_and_leaves_no_children(self):
        child = self.root / "child.pid"
        ctx = self.agy_context("", body=f"sleep 30 &\necho $! > {shlex.quote(str(child))}\nwait")
        report, detail = agy.usage_report(agy.program(ctx), ctx.env, timeout=1)
        self.assertIsNone(report)
        self.assertEqual(detail, "Antigravity usage report timed out after 1s")
        pid = child.read_text(encoding="utf-8").strip()
        deadline = time.monotonic() + 2
        while running(pid) and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertFalse(running(pid))

    def test_running_app_answers_when_agy_cannot(self):
        rpc = "/exa.language_server_pb.LanguageServerService/GetUserStatus"
        ctx = self.agy_context(
            "", returncode=1,
            files={".gemini/antigravity/daemon/hub.json": {"pid": 1001, "httpsPort": 4443, "csrfToken": "t"}},
            alive_pids={1001},
            process_cmdlines={1001: b"language_server\x00"},
            routes={f"POST https://127.0.0.1:4443{rpc}": fixture("antigravity/user-status.json")},
        )
        self.assertEqual(self.fetch(ctx)["state"], "ok")


if __name__ == "__main__":
    unittest.main()
