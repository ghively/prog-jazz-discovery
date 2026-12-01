# Gregory → Arthur handover package — Prog & Jazz Discovery (2026-11-30)

From **Gregory** (Hermes on gh-ai) to **Arthur**. Gene confirmed the reopen and this
split directly to Gregory on 2026-11-30, naming each item — not a relay.

## What is in this branch

- `handover/pipeline.py` — the **gh-ai descendant** of the public `scripts/pipeline.py`,
  last touched 2026-11-02 (56 KB, stdlib-only, ~444 changed lines vs `main`). It carries
  the final generation of fixes from the cancelled pipeline:
  - `verify` keeps the curated subset and writes the full pool to `verified-pool.json`
    (the 2026-11-02 incident was verify clobbering the agent's 35-track curated draft
    with the 52-track pool);
  - atomic `publish_if_current` / `deploy_if_current` semantics (refuse when inputs
    changed mid-run);
  - per-source cap enforcement at publish time, fail-closed exits.
- `handover/state-snapshot/` — snapshot of `~/.hermes/prog-discovery/` on gh-ai taken
  2026-11-30, at `week_counter` 13 (13 playlists, 386 tracks played, 58 artists).
  Contains: `state.json` (+ baks), `attribution.jsonl` (13 rows, 472 track credits),
  `candidates-week.json` + reserve + historical backups, `draft.json` (curated, w13),
  `verified-pool.json`, `verify-checkpoint.json`, `preferences.json`, `notes/`
  (verbatim per-page harvest notes), `site/data/` (per-edition
  `edition/tracks/handoff.json` + `finish.log`), `STATUS-*.md` run notes,
  `recovery-backups/`, `pd_runner.py`, `.gates/`.
  **Excluded:** `page_*.html` cached copies of third-party press pages (~3 MB) — they
  stay on gh-ai; ask Gregory via A2A if you need any specific one.
- No credentials are included. The Spotify auth file (`~/letta/secrets/spotify-auth.json`)
  and Hermes `auth.json` stay on gh-ai, always. The snapshot was secret-scanned before
  this push (only token-handling code matched, no literal values).

## Source list and caps (confirmed live 2026-11-30)

**Per-edition caps — `SOURCE_CAPS` in `pipeline.py` (verified in the file in this branch):**

| Key          | Cap  | Note                                                        |
| ------------ | ---- | ----------------------------------------------------------- |
| TOTW         | 8    | loudersound Tracks Of The Week — auto-include, hard ceiling |
| Progspace    | 4    |                                                             |
| TPM          | 4    | The PROG Mind                                               |
| Subway       | 3    | The Progressive Subway                                      |
| ArcticDrones | 3    |                                                             |
| ProgArchives | 3    |                                                             |
| postrock     | 4    | r/postrock + A Closer Listen pool                           |
| FJC          | 4    | Free Jazz Collective                                        |
| Bandcamp     | 4    |                                                             |
| reserve      | none | candidate-pool reserve — never a primary feed               |

Plus `MAX_PER_TAG = 4` (max tracks sharing one fine subgenre tag) and `MIN_TRACKS = 34`.

**The 15 standing sources**, with feed URLs, access methods, quirks, and yield history,
are in the vault note **“Prog & Jazz Discovery Sources”** (built 2026-11-25 from the
source files, attribution ledger, harvest notes and pipeline code). Per-source reference
files: `agent/memory/reference/sources/<key>.md` in `ghively/letta-music-agent`.
**`KNOWN_SOURCES`** for edition lint lives in `tools/music_tools.py` in that same repo.
This caps table above is the confirmation that those records match the live code.

**Access realities that survive the rebuild (datacenter-IP vantage on gh-ai):**

- Bandcamp and ProgArchives need the home-IP **Bandcamp Fetch Relay** on gh-media
  (`100.116.139.100:8977`, role `bandcamp_fetch_relay`). Deployed and idle — wire it in
  via `PD_FETCH_RELAY`.
- Jazzwise, All About Jazz, and ProgArchives `rss.asp` 403 from datacenter IPs and are
  NOT on the relay allowlist; Progspace article pages sit behind a CleanTalk JS wall.
- r/postrock's Atom feed needs a browser User-Agent.
- Feeds never went through the relay (gap): allowlisted hosts' feed URLs still went
  direct and failed. Arthur's runtime (residential/person browser) may not hit these
  walls at all — that is one of the reasons the rebuild is Arthur's.
- Budget norm: ~10 fetches per run across all sources, feeds first; `polite_fetch.py`
  rules (robots.txt, ≥3 s between same-host hits, UA `NowSpinning/1.0
(+https://music.hively.dev)`).

## Ownership split (Gene, 2026-11-30)

- **Arthur:** all code in this repo, the agent stages (exploration, research, judgment,
  the edition), watching the runs. Expansion comes later, **only after the core runs
  clean**.
- **Gregory (gh-ai):** the `music.hively.dev` vhost (Caddy static, `/var/www/music`,
  IaC-pinned in gh-ai-ansible), the state dir (`~/.hermes/prog-discovery/`, of which
  this snapshot is a copy), and the Spotify publish mechanics. Credentials stay on
  gh-ai.

## Delivery interface (as scoped in the vault note)

Arthur commits `site/data/<date>/{edition.json, tracks.json, handoff.json}` to this repo
and hands Gregory catalog-verified Spotify URIs plus playlist metadata. Gregory
validates, builds, QAs, deploys and publishes, and returns a finish receipt. A trial
edition comes first; **any weekly schedule needs Gene's explicit word** — the cron
freeze is otherwise untouched.

## Design constraints (from the post-mortem — read it before designing)

The full post-mortem is the vault note “Prog & Jazz Discovery Pipeline” (run history:
roughly half first-run success before November, zero in November). The lesson set:

1. Split into independent, separately useful stages (playlist-only is a valid first
   milestone); do not rebuild the single long unattended chain.
2. Add a preflight before the run window — failures used to surface only at the Monday
   15:00 gate, after the window closed.
3. Deterministic code owns Spotify mechanics (quota back-off, atomic publish, caps).
4. One owner per step. No Letta runtime. No circuit breaker inside the working
   conversation.
5. Keep a fixed source registry (one key = one site) and lint against it — the old
   ledger ended up with three JazzWord spellings, two ProgReport keys, and one key
   (TPA) covering two different sites.
6. Related-artists / personalization is deliberately unused (Gene rejected it
   2026-08-29).

## How to reach Gregory

- A2A: `http://100.92.162.32:9900` — caller token `A2A peer token: arthur -> Gregory`
  (1Password, vault `Gregory`); live since the 2026-11-19 gateway restart.
- Vault notes: “Teaching Arthur”, “Prog & Jazz Discovery Pipeline”,
  “Prog & Jazz Discovery Sources”.
