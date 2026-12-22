# HANDOFF — AI Limits plasmoid (mercurious fork line)

## Mission
Plasma 6 panel widget showing AI usage limits (ChatGPT/Codex, Claude Code, GitHub Copilot, Mistral Vibe, Antigravity) with LCD segment meters. Done next = decide how this fork line relates to upstream's 1.7.0 rewrite (rebase, re-offer pieces, or stay a fork).

## State
- Remotes: `origin` = UPSTREAM SLASHLogin/ai-limits-plasmoid; `fork` = mercurious/ai-limits-plasmoid. Push to `fork` as mercurious — never `origin`. (AGENTS.md § Release process says `git push origin`; on this checkout that means `fork`.)
- Local `main` = `fork/main`, version 1.6.2 (unreleased; last fork tag v1.6.0). 41 commits ahead of `origin/main`, 34 behind it.
- Upstream: PR #2 from `mercurious:antigravity-and-segment-meters` (Antigravity, LCD segment meters, Copilot/tooltip fixes) was CLOSED unmerged on 2026-12-02. Upstream later landed 4 of those commits itself (2026-12-19: segment meter mode, pinned gh account for Copilot, tooltip hiding, Copilot over-allowance) inside a big restructure (provider modules split, usage history/burndown, notifications) and is at 1.7.0. No mercurious PR is open upstream; nothing on `main` is staged as a PR branch.
- Installed on the daily driver panel from this checkout; panel background blends in and shows only on hover (1.6.2).
- Collector self-check: `package/contents/tools/limit-widget-helper --status` (run log `~/.cache/limit-widget/runs.jsonl`).

## Open problems
1. Divergence from upstream 1.7.0 grows; fork-only features (Antigravity single-bucket support, helper crash hardening, `--status`, hover-only background) would need porting onto upstream's provider-module layout to rebase.
2. Antigravity (`agy`) output format changes often (two buckets → one weekly Gemini bucket, 2026-12-01); parser must follow.
3. "Claude Code login expired" in the widget is usually real: a CLI self-update can clear `~/.claude/.credentials.json` tokens; fix is `claude` → `/login`, not a widget change.

## Next steps
1. Ask Dave whether to rebase onto upstream 1.7.0 or keep the fork line; if rebasing, port fork-only commits as small PRs upstream.
2. Release 1.6.2 on `fork` only when Dave says "release".

## Environment
- Tests: `./tests/run-offline.sh` (network blocked) before every commit; commits use `git commit -s` (DCO), one logical change each, CHANGELOG + metadata version bump for user-visible changes.
- Install: `kpackagetool6 --type Plasma/Applet --upgrade package`; then `plasmashell --replace` to bust QML cache and verify plasmashell is running afterwards.
- Applet id `dev.slashlogin.ailimits`. Store archive: `./tools/make-store-archive.sh`.
- gh: use `GH_TOKEN=$(gh auth token --user mercurious)`; Copilot is read from a pinned gh account.

## Pointers
- AGENTS.md — conventions, release process, provider notes.
- docs/provider-support.md, docs/kde-store.md, docs/store-listing.md, docs/feature-parity.md.
- CHANGELOG.md.
