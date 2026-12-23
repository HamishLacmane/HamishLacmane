# PROJECT_LOG — HamishLacmane

**Append-only.** Add new entries at the bottom; never edit or delete past lines (if something turns out wrong, add a new line saying so). Record key changes, decisions, gotchas, and things Hamish asked for. Format: `- YYYY-MM-DD — [change|request|decision|bug|todo] text`.

`CLAUDE.md` explains how the site works; this file records *what happened and when*.

_Entries up to 2026-10-10 were backfilled from memory notes and CLAUDE.md history — dates are the ones recorded there._

## Log

- 2026-08-19 — [decision] Portfolio lives under the personal `HamishLacmane` GitHub account, not the old `hlacmane` org. Hamish was explicit: do not pull from the old repo.
- 2026-08-19 — [request] First build: big centred name, LinkedIn + GitHub icons, "Personal Projects" list (Hub, Star, Guide, Cards placeholder), Squash Level link. Colour scheme left undecided (neutral greys).
- 2026-08-19 — [request] Third Wheel FM added, then moved to the end and labelled "(deprecated)". "HL" monogram favicon confirmed.
- 2026-08-20 — [change] SEO pass (meta, OG/Twitter, canonical, robots.txt, sitemap.xml).
- 2026-08-21 — [change] Domains connected and verified: hamishlacmane.com (site) with .co.uk, hlacmane.com and hlacmane.co.uk redirecting to it.
- 2026-08-19 — [todo] Open: a "holographic card" element — raised as an idea, never specced; ask for details before building.
- 2026-10-10 — [request] Hamish asked for an append-only PROJECT_LOG.md per repo. Created this file.
- 2026-11-19 — [change] AGENTS.md: added the 'Pre-push visual check' standing rule (all pages at phone/tablet/laptop/desktop sizes before any push) + CLAUDE.md pointer. Not committed.
- 2026-11-21 — [change] AGENTS.md (pre-push visual check rule) + CLAUDE.md pointer added; PROJECT_LOG.md committed for the first time. Pushing on feature/agents-md-prepush-check.
- 2026-12-20 — [request] Hamish: a free pipeline in every repo. Added GitHub Actions site checks (data, links, log, and every page at the 7 pre-push sizes), see AGENTS.md "Pipeline". GitHub rather than GitLab because the repos are on GitHub, where it is free, and GitLab needs a paid plan to run pipelines for GitHub repos.
- 2026-12-23 — [decision] Hamish: remove GitHub Actions entirely, because his GitHub usage page shows amounts against these repos. Removed the site checks (workflow, scripts, and the Pipeline section in AGENTS.md). Do not add pipelines again unless he asks. The pre-push visual check stays manual.
