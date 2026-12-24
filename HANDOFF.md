# HANDOFF — AI Limits plasmoid (mercurious fork line)

## Mission
Plasma 6 panel widget showing AI usage limits (ChatGPT/Codex, Claude Code, GitHub Copilot, Mistral Vibe, Antigravity) with LCD segment meters. The fork follows upstream and carries only what upstream lacks.

## State
- Remotes: `origin` = UPSTREAM SLASHLogin/ai-limits-plasmoid; `fork` = mercurious/ai-limits-plasmoid. Push to `fork` as mercurious — never `origin`.
- Branch `fork-1.7` = upstream 1.7.0 + fork ports, version 1.7.1 (unreleased). It contains the old fork `main` (1.6.2) as a merge parent, so `main` fast-forwards to it. Pushing `main` waits for Dave's OK.
- Fork-only code: `_agy.py` (Antigravity quota from the `agy` CLI, desktop app as fallback), run log and `--status`, hover-only panel background, applet id `io.github.mercurious.ailimits`.
- Installed on the daily driver panel from this branch; upstream's `dev.slashlogin.ailimits` is uninstalled. Panel settings: `panelMode=segments`, `exhaustedShowsPercent=true`, `hiddenProviders=mistral,gemini`.
- Collector self-check: `package/contents/tools/limit-widget-helper --status` (run log `~/.cache/limit-widget/runs.jsonl`).

## Open problems
1. The new Gemini row reads "Credential lacks permission to read usage" on this machine; it is hidden in settings.
2. Antigravity (`agy`) output format changes often (two buckets → one weekly Gemini bucket, 2026-12-01); `_agy.py` must follow.
3. "Claude Code login expired" in the widget is usually real: a CLI self-update can clear `~/.claude/.credentials.json` tokens; fix is `claude` → `/login`, not a widget change.

## Next steps
1. On Dave's OK, fast-forward `main` to `fork-1.7`, push it to `fork`, and delete the branch.
2. Release 1.7.1 on `fork` only when Dave says "release".
3. Later upstream versions: `git fetch origin && git merge origin/main`; expect conflicts only in the fork-only pieces above, version numbers, and docs.

## Environment
- Tests: `./tests/run-offline.sh` (network blocked) before every commit; commits use `git commit -s` (DCO), one logical change each, CHANGELOG + metadata version bump for user-visible changes. After changing a provider `SPEC`, run `python3 tools/gen-provider-docs.py`.
- Install: `kpackagetool6 --type Plasma/Applet --upgrade package`; then restart plasmashell to bust the QML cache and verify it is running afterwards (AGENTS.md).
- Store archive: `./tools/make-store-archive.sh`.
- gh: use `GH_TOKEN=$(gh auth token --user mercurious)`; Copilot is read from a pinned gh account.

## Pointers
- AGENTS.md — conventions, release process, provider notes.
- docs/provider-support.md, docs/reference.md, docs/kde-store.md, docs/feature-parity.md.
- CHANGELOG.md.
