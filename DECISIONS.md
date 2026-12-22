# DECISIONS — AI Limits plasmoid (fork line)

- 2026-11-22 — Read Antigravity quota from the `agy` CLI usage report — no other supported source (AGENTS.md Antigravity conventions)
- 2026-11-22 — Panel segment meter option (monochrome LCD columns) — compact always-visible readout
- 2026-11-22 — Show remaining usage in the panel instead of an exhausted-window reset — more useful at a glance
- 2026-11-22 — Read Copilot from a pinned gh account, not gh's active account — the active account may be a different identity
- 2026-12-01 — Track Antigravity as a single weekly Gemini bucket — agy now offers one bucket on Dave's account
- 2026-12-02 — Offer fork work upstream as one cross-fork PR (#2) — PR was closed unmerged; upstream later took 4 commits itself (2026-12-19)
- 2026-12-05 — A crashing provider becomes an error row and `agy` output is decoded leniently — one provider must not take down the helper
- 2026-12-05 — Collector logs each run and `--status` reports it — verify the widget without screenshots or long-running watchers
- 2026-12-06 — Commit and push without tagging unless told to "release" — Dave's standing instruction (AGENTS.md § Commit conventions)
- 2026-12-14 — After restarting plasmashell, verify it is running — restarts left the panel dead
- 2026-12-16 — Panel widget background only on hover — blend into the taskbar
- 2026-12-16 — Merge feature branches into `fork` main and delete them locally and on `fork` — keep one fork line
