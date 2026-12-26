# AGENTS.md — AI Limits (KDE Plasma 6 widget)

Memory: read HANDOFF.md first; record decisions in DECISIONS.md; update both and commit before ending a session (see ~/AGENTS.md § MEMORY).

This file captures conventions and preferences learned from the project's
development history. Follow these unless the user explicitly asks otherwise.

## Project overview

A Plasma 6 panel widget that shows AI service usage limits (ChatGPT, Claude
Code, GitHub Copilot, Mistral Vibe, Antigravity) in a compact panel
representation with a detailed popup. The collector is a Python script shipped inside the widget
package; the UI is QML.

```
package/contents/
├── tools/limit-widget-helper     # Python collector: generic loader, normalizer, CLI
├── tools/providers/              # One module per provider (SPEC + fetch)
│   ├── _sdk.py                   # Context, records, HTTP/loopback/CLI/lock/cookie access
│   ├── _cookies.py               # Opt-in Firefox & Chromium browser cookie import
│   ├── _web.py                   # Shared web-session/cURL cookie & failure helpers
│   ├── _aliyun.py                # Shared Alibaba Cloud console gateway & token-plan helpers
│   ├── _opencode.py              # Read-only API key reuse from OpenCode's credential store
│   ├── _agy.py                   # Antigravity quota from the agy CLI (fork only)
│   └── <id>.py                   # codex, claude, copilot, mistral, antigravity, ...
├── ui/main.qml                   # PlasmoidItem — panel + popup
├── ui/ProviderRow.qml            # One provider row (popup)
├── ui/SegmentMeters.qml          # Panel segment meters (monochrome LCD columns)
├── ui/config/ConfigGeneral.qml   # Settings page (KCM.SimpleKCM)
├── ui/config/ConfigProviders.qml # Searchable supported-providers settings page
├── config/config.qml             # Config category definition
├── config/main.xml               # Config schema (settings keys)
└── icons/                        # Symbolic SVGs per provider
tests/
├── run-offline.sh                # Test runner (network blocked)
├── test_helper.py                # Collector unit tests
├── test_vendor_parsing.py        # Vendor response fixture tests
├── providers/                    # testkit.py + test_<id>.py per provider module
└── fixtures/                     # Recorded vendor responses (providers/<id>/ for modules)
```

## Build, test, install

```sh
./tests/run-offline.sh                                  # full test suite, network blocked
kpackagetool6 --type Plasma/Applet --upgrade package    # install/update the widget
plasmawindowed io.github.mercurious.ailimits            # run standalone for testing
```

After changing widget files (`package/`), **always upgrade and reload the
installed widget locally** so the user sees the latest version right away
without having to ask. `plasmashell` caches compiled QML aggressively — clear
the cache and use `plasmashell --replace` (not a systemd restart):

```sh
kpackagetool6 --type Plasma/Applet --upgrade package
rm -rf ~/.cache/plasmashell/qmlcache
setsid -f plasmashell --replace > /tmp/plasmashell-replace.log 2>&1 < /dev/null
```

**Never leave the user without a taskbar.** Restarting plasmashell kills the
user's panel. After any restart, confirm it came back and stays up:

```sh
sleep 5; pgrep -a plasmashell || systemctl --user start plasma-plasmashell.service
```

If plasmashell is not running (crashed, exited, or the `--replace` process
died with the agent's shell), restore it immediately with
`systemctl --user start plasma-plasmashell.service` and verify again before
moving on. Never end a turn with plasmashell down.

## Fork and upstream

This repository is a fork of
[SLASHLogin/ai-limits-plasmoid](https://github.com/SLASHLogin/ai-limits-plasmoid).
Upstream owns the project's conventions; this file records this fork's
preferences. Writing a rule down here does not make it override upstream.

- Where a fork preference conflicts with upstream behaviour, upstream's
  behaviour stays the default and ours becomes a setting or a local choice.
- Changes meant for upstream follow upstream's own `AGENTS.md` and
  `CONTRIBUTING.md` (e.g. before/after screenshots for UI changes), and are
  offered as proposals, not as rules upstream broke.
- When upstream adopts a fork feature in its own form, switch to upstream's
  version and drop ours instead of carrying both.

Fork-only features on top of upstream 1.7.0:

- Applet id `io.github.mercurious.ailimits`, so a KDE Store update of
  upstream's widget cannot replace the fork.
- Antigravity read from the `agy` CLI's `/usage` report (works without the
  app running); upstream reads the running app's local server instead.
- Collector run logging and `limit-widget-helper --status`.
- Panel widget background shown only on hover.

Fork features upstream adopted in 1.7.0, where we use upstream's version:
segment meters (`panelMode=segments`), exhausted windows keeping their
percentage (`exhaustedShowsPercent`), hiding no-usage providers from the
tooltip, Copilot pinned account and overage.

## Commit conventions

- **Minimal commits.** One logical change per commit. The user has explicitly
  asked: "Keep committing each change as minimal change commit."
- **Do not release unless asked.** The user says "commit and push changes, do
  not release new version yet" when they want commits pushed without a tag.
  Only tag and push a release when the user says "release", "make a new
  release", or "let's release".
- **DCO sign-off**: use `git commit -s`.
- **CHANGELOG**: feature/fix commits add a CHANGELOG entry under a new version
  heading (bump `package/metadata.json` version too). The release commit is
  just the tag.
- **SPDX headers** on every source file:
  ```
  SPDX-FileCopyrightText: 2026 SLASHLogin
  SPDX-License-Identifier: GPL-3.0-or-later
  ```

## UI/UX preferences

These are hard-won preferences from iterative visual review. Respect them.

### Naming

- Use **short names**. "Codex / ChatGPT" → "ChatGPT". "API Usage" → "API".
  "Vibe Code Usage" → "Vibe Code".
- Provider short names in the panel are single letters: C, A, G, M, V.

### Panel (taskbar) display

- Show **both values** when a provider has multiple windows (e.g. `64%/36%`
  for Mistral's Month/Vibe, `100%/0%` for Codex's 5h/7d).
- Dave's panel keeps an exhausted window's percentage (`0%`, or `0%/64%`), with
  the reset only in the popup's `R` hint. That is upstream's
  `exhaustedShowsPercent` setting, on in his config; upstream's default shows
  the time until reset instead.
- Use the **biggest denominator** for durations: `3d`, `6h`, `30min`, `15s`.
- **Capitalize** period labels: `5h` → `5H`, `7d` → `7D` (including per-model
  variants like `Opus 7D`).
- The panel width should **shrink** when providers are hidden — do not stretch
  remaining elements across the freed space.
- The panel should have **equal margins** on left and right edges.
- Providers should have **comfortable spacing** between them (not too tight).

### Popup display

- The reset hint uses **"R"** (not "resets"): `R 5H 30min`, `R 5H 14 Oct 12:25`.
- Period labels are **capitalized**: `5H`, `7D`, `Opus 7D`.
- The popup should be **wide enough** that text never elides to "...".
- The popup's reset text format is **configurable** in settings: short
  duration / long date / both.
- The popup lists **every** visible provider row — it is NOT affected by the
  "Hide providers with no usage yet" setting.
- Multi-window providers use the **same font size** as single-window ones.
- The **Refresh** button and the **globe (Usage)** button must be the same
  size (28×28), aligned horizontally, and share the same style (neither flat).
- The globe button must be **square**.
- Use the **product logo** (`product-logo.svg`) in the popup header and
  settings page — not the old `view-statistics` icon.

### Settings page

- Root must be `KCM.SimpleKCM` (gives standard margins at the top).
- The config source path in `config.qml` is resolved **relative to
  `contents/ui/`**, so use `"config/ConfigGeneral.qml"` — not
  `"ui/config/ConfigGeneral.qml"`.
- The settings page must actually render (not show empty/old view). If it
  doesn't, check the `source` path in `config.qml` first.

### "Hide providers with no usage yet" setting

- Applies to the **panel/taskbar and its tooltip** — the popup always shows all rows.
- A provider at **100% (untouched allowance)** counts as "no usage yet" and
  should be hidden.
- Signed-out (`unauthenticated`) and allowance-less providers are hidden.
- **Error/rate-limited** rows stay visible (a failure is not "not started").
- Windows with no measurable numbers (unlimited plans) keep their provider
  visible.

### Provider ordering

- Providers can be **reordered** from settings (up/down buttons per row).
- The saved order applies to the panel, popup, and tooltip.
- A newly reported provider appears at the end until moved.

### Screenshots

- Update screenshots in `screenshots/` when the UI changes significantly.
- Both **light and dark** theme variants are needed.

## Helper / collector conventions

- `package/contents/tools/limit-widget-helper` is a thin generic orchestrator
  (module discovery, parallel execution, normalization, CodexBar interop, CLI).
- **Every** provider — including Codex, Claude, Copilot, Mistral, and
  Antigravity — is a self-contained module in `package/contents/tools/providers/`,
  exporting `SPEC` and `fetch(ctx)` against `_sdk.py`.
- Core providers declare `"alwaysShow": True` and `"order"` so they keep their
  default popup rows before sign-in; optional provider modules return `None`
  when nothing is set up on the machine and get no row at all.
- Module ids are **CodexBar's provider ids**, so the optional CodexBar rows
  dedupe against them.
- Stdlib only. Everything external (network, env, files, subprocesses,
  cookies) goes through the `Context`, which tests replace with fakes.
- `limits.json` is a **fallback only** — a live sign-in always wins. A snapshot
  must never shadow live values.
- Unknown values stay `—`; never substitute zero.
- Mistral values come from `admin.mistral.ai/subscription` with a pasted
  browser session cookie (opt-in via `providers.json`). The API key path does
  not work (endpoints return 404).
- All network requests go directly to providers over HTTPS (plain HTTP only to
  loopback or private networks where explicitly allowed).
- Credentials never cross into QML — only normalized numbers do.

## Adding a provider

1. Add `package/contents/tools/providers/<id>.py` with a `SPEC` and
   `fetch(ctx)`; see `_sdk.py` for the contract.
2. Build windows with `window(...)` and prepaid amounts with `balance(...)`.
   Never invent a number: no limit means no window.
3. Add a symbolic 24px SVG to `package/contents/icons/` (Lobe Icons, MIT,
   when it has the mark; otherwise use `codex-generic-symbolic.svg`) and
   fill in `SPEC["icon"]`.
4. Add `tests/providers/test_<id>.py` using `testkit.ProviderTestCase`, with
   fixtures in `tests/fixtures/providers/<id>/` — never a live request.
5. Run `python3 tools/gen-provider-docs.py` to refresh `docs/provider-support.md`,
   `THIRD_PARTY_NOTICES.md`, and `TRADEMARKS.md`, and update `CHANGELOG.md`.

## Testing

- Always run `./tests/run-offline.sh` before committing. It blocks outbound
  network access so tests cannot accidentally hit real APIs.
- Vendor responses are parsed from recorded fixtures in `tests/fixtures/`.
- `qmllint` is available at `/usr/lib/qt6/bin/qmllint` for QML syntax checks.

## Release process

When the user asks to release:

1. Verify: `./tests/run-offline.sh`, `./tools/make-store-archive.sh`
2. Bump version in `package/metadata.json` (already done in feature commits)
3. Tag: `git tag -a "v<version>" -m "AI Limits <version>"` (matching the
   `v1.2.1` annotated tag format)
4. Push: `git push origin main && git push origin v<version>` (`origin` is the
   fork, mercurious/ai-limits-plasmoid; `upstream` is
   SLASHLogin/ai-limits-plasmoid — never push there)
5. The release workflow (`.github/workflows/release.yml`) verifies, builds the
   archive, audits it, and publishes the GitHub release.

## Communication style

- The user gives **terse, direct instructions** — often one-liners. Execute
  them without asking for confirmation.
- The user frequently says **"Continue"** when an agent pauses — just keep
  going.
- The user **reviews visually** and always wants the latest version running
  locally — after landing or finishing widget changes, automatically upgrade
  the installed plasmoid (`kpackagetool6 --type Plasma/Applet --upgrade package`),
  clear `~/.cache/plasmashell/qmlcache`, and restart plasmashell with
  `--replace` (do not wait to be asked). Expect follow-up adjustments ("the
  margins are off", "too close", "make them the same size").
- The user expects **minimal, focused changes** — do not refactor unrelated
  code.
