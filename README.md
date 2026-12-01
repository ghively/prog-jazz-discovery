# Prog & Jazz Discovery

A weekly music-discovery pipeline that publishes a **Spotify playlist of ~38 tracks
from newer and lesser-known progressive rock, jazz-fusion, and fringe artists**,
plus a long-form written edition — the *Now Spinning* site at
**[music.hively.dev](https://music.hively.dev)**.

It is a self-running, editorially driven replacement for a lapsed music-magazine
subscription: the public web already publishes everything the magazine curated
(weekly track columns, release roundups, best-of lists); this pipeline wires those
sources into a repeatable system with memory, enforced diversity, and a written
record of *why* every track was picked.

**Deliberately not personalized.** No listening history, no engagement signals,
no related-artists-as-preference. The system exists to subvert algorithmic
lock-in, not recreate it. Selection is editorial, governed by an explicit rubric
([`docs/quality/RUBRIC.md`](docs/quality/RUBRIC.md)) and the owner's stated
preferences — never inferred ones.

## Status

**Rebuilding (December 2026).** Thirteen editions were published August–October
2026 (386 tracks, 58 artists); they remain live as the archive at
[music.hively.dev](https://music.hively.dev). The pipeline then went through two
runtime eras that failed in instructive ways (below), was cancelled, and is now
being rebuilt in this repository. A trial edition of the rebuild comes first;
**no weekly schedule is armed** until the trial runs clean and the owner says go.

## The pipeline — stages 0–8

Each stage reads a file, writes a file, and can be re-run alone. No stage lives
inside another stage's conversation, and a failed stage fails loudly and early.

| Stage | What happens | Who |
| ----- | ------------ | --- |
| 0. Preflight | Deterministic readiness checks (Spotify reachable, repo reachable, this week's scene resolved, state snapshotted) before the run window opens | Script |
| 1. Harvest + explore | Feed-first harvest from the standing source list, then the agent follows leads outward — label and artist pages, Bandcamp, ProgArchives, reviews, scene context | Agent |
| 2. Research + judge + curate | Shortlisted tracks get evidence dossiers; the agent judges them against the rubric, ranks them comparatively inside their lane, and survives a skeptic pass | Agent, inside deterministic fences |
| 3. Verify | Every curated track resolved to a catalog-verified Spotify URI; verification never overwrites the curated draft | Script + Spotify |
| 4. Publish | Playlist published atomically — state updates only after the live track count matches what was sent | Script |
| 5. Write the edition | Blurbs, tags, scene deep-dive, editor's note — every claim traceable to a dossier | Agent |
| 6. Build + QA | The static site renders the full archive; the QA gate must exit 0 before anything deploys | Script |
| 7. Deploy | Deploy with delete semantics, then a live HTTP check of the new edition | Script |
| 8. Handoff | A receipt (playlist, counts, scene, QA result, anything skipped or failed) that a human can check in a minute | Agent |

## The agent-engineering story

The design constraint is the interesting part: **an LLM agent does the open-ended
work — exploring sources, researching artists, judging tracks — while
deterministic code owns everything that must not be improvised**: Spotify API
mechanics, caps and quotas, repeat protection, atomic publish, QA gates. The
agent's judgment is not a black box; it leaves artifacts in this repo — candidate
ledgers, evidence dossiers, rubric tiers, keep/reject decision records,
sequencing rationale.

This shape was learned from failure, twice:

- **Era 1 (a general-purpose agent runtime, Aug–Oct 2026):** roughly half the
  editions needed rescue. A Spotify 429 at publish time meant a ~12-hour
  back-off; one edition failed outright. What worked — deterministic mechanics,
  editorial-only LLM — was kept.
- **Era 2 (a dedicated agent framework, Nov 2026):** zero clean runs in a month.
  The scheduler only fired while a client was connected, a verify step
  overwrote the curated draft it was supposed to check, a circuit breaker
  tripped on normal lint-and-fix iteration, and the runtime never came back
  after a host reboot. The pipeline was cancelled on 2026-11-25.

The rebuild's rules come straight from that post-mortem: stages are separate and
file-coupled; verification is spread into harvest instead of batched at publish;
drafts are snapshotted before anything can touch them; there is no circuit
breaker; a preflight stage runs *before* the window; and no single conversation
carries a whole run.

## Quality system

The goal is keeper rate, not track count. The full pack lives in
[`docs/quality/`](docs/quality/):

- **[RUBRIC.md](docs/quality/RUBRIC.md)** — the judgment criteria (scene
  fidelity, discovery value, musical substance, freshness, sequence utility,
  source credibility), split into hard gates enforced by code and soft scores
  the agent must defend.
- **[DOSSIER-TEMPLATE.md](docs/quality/DOSSIER-TEMPLATE.md)** — the evidence
  dossier every shortlisted candidate needs. No dossier, no pick.
- **[SKEPTIC-PASS.md](docs/quality/SKEPTIC-PASS.md)** — an adversarial pass that
  argues against every pick, with vetoes the curator must answer in writing.
- **[CALIBRATION.md](docs/quality/CALIBRATION.md)** — the 13 published editions
  as a regression set, labelled by the owner (keeper / fine / cut); rubric
  changes are backtested against it before they ship.
- **[SOURCE-SCORECARD.md](docs/quality/SOURCE-SCORECARD.md)** — per-source
  yield tracking, so every source has to keep earning its place.

## How selection works

~38 tracks across six lanes with enforced slot quotas — the weights *are* the
quotas:

| Lane | Slots | What lives here |
| ---- | ----- | --------------- |
| core-prog | 12 | Symphonic, prog-metal, avant — the magazine's heart |
| jazz-fusion | 9 | Fusion, jazztronica, Canterbury-adjacent |
| fringe | 9 | Psych, post-rock, kraut-descended, experimental — *adjacent* to prog/jazz, not inside either box |
| scene | 4 | The week's featured scene from a 16-scene rotating wheel; each scene carries a **mode** (lineage / living / moment / microgenre) that shapes the harvest and the edition's deep-dive |
| archive | 2 | Pre-2015 obscure bands you likely missed |
| wildcard | 2 | The editor's two most exciting finds of the week, from any source |

Cross-cutting rules, enforced by `scripts/pipeline.py` rather than merely
written down: tracks never repeat; no artist repeats within 8 weeks; max 4
tracks per fine tag; per-source caps so no single feed can dominate (the Week-1
postmortem found one pool had quietly supplied ~70% of a playlist); an obscurity
gate that skips artists above 500k monthly listeners; at least 60% of picks
from the current or previous year. Full rationale in
[`DESIGN.md`](DESIGN.md).

## Repository map

| Path | What it is |
| ---- | ---------- |
| `SKILL.md` | The agent-facing procedure for the weekly run |
| `scripts/pipeline.py` | All Spotify mechanics: scene rotation, batched verification, rule enforcement, atomic publish, self-test |
| `scripts/test_pipeline.py` | Test suite for the pipeline mechanics |
| `site/build_site.py` + `site/qa.py` | The *Now Spinning* static-site generator and its QA gate |
| `site/examples/` | Real edition data so the generator can be exercised without the live workspace |
| `templates/state.json` | Clean starting state (scene wheel with modes + angles, exclusion list) |
| `DESIGN.md` | The why: Week-1 postmortem, lane rationale, decisions and their reasons |
| `docs/quality/` | The judgment layer: rubric, dossier, skeptic pass, calibration, scorecard |
| `docs/AUDIT-2026-09-02.md`, `docs/POLISH-REPORT-2026-09-02.md` | Sanitized snapshots of the 2026-09-02 site audit and remediation — the engineering record |

## Attribution

Designed by **Gene Hively** — the system design, rubric, scene wheel, and
editorial standards are his, as are all product decisions. Built and operated
with an AI agent (**Arthur**, Muse) under his direction: the agent writes code
and runs the weekly exploration, research, and curation, and Gene reviews and
merges all changes. Spotify credentials and deployment live with the operator
and never enter this repository.

## License

MIT — do whatever, attribution appreciated.
