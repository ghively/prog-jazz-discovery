# Judgment Rubric

How tracks are judged in stage 2 (research + judge + curate). The rubric is
versioned in this repo and changes only by pull request, backtested against the
calibration set (see [CALIBRATION.md](CALIBRATION.md)).

Two kinds of rules:

- **Hard gates** are deterministic. Code and lint enforce them; the agent
  cannot argue around them.
- **Soft scores** are judgment. The agent must be able to defend every pick
  against them, in the decision record, under the skeptic pass
  (see [SKEPTIC-PASS.md](SKEPTIC-PASS.md)).

## Hard gates

| Gate | Rule |
| ---- | ---- |
| Lane quotas | core-prog 12 / jazz-fusion 9 / fringe 9 / scene 4 / archive 2 / wildcard 2 (~38 tracks, 34 floor) |
| Per-source caps | `SOURCE_CAPS` in `scripts/pipeline.py` is the single source of truth; publish refuses on violation |
| Per-tag cap | Max 4 tracks per fine tag |
| Freshness | ≥60% of picks from the current or previous year (archive lane and lineage-mode scenes excepted by design) |
| Repeats | A track never repeats; no artist within 8 weeks of a previous edition |
| Obscurity ceiling | Skip artists above 500k monthly listeners; artists on the exclusion list never appear |
| Verification | Every pick must resolve to a catalog-verified Spotify URI before publish |
| Dossier | No pick without a completed dossier ([DOSSIER-TEMPLATE.md](DOSSIER-TEMPLATE.md)) |
| Scene | The week's scene and mode come from the wheel (`week_counter mod 16`); only the owner adds scenes to the wheel |

## Soft scores

Each shortlisted candidate is assessed on six criteria. Scores are not summed
into a single number — candidates are **ranked comparatively inside their
lane** and tiered **S / A / B / C**. Absolute scores drift week to week;
comparisons force real choices and expose the weakest third of a shortlist.

| Criterion | High end | Low end |
| --------- | -------- | ------- |
| **Scene fidelity** | The track *is* this week's scene/mode, or a lane's clear exemplar | Genre-adjacent at best; fits only because the lane needed filling |
| **Discovery value** | The obscurity sweet spot: not canonical-obvious, not so obscure there is no context to write about | A staple every roundup already covered — or an unknown with no verifiable story |
| **Musical substance** | Composition, playing, or production with something concrete to point at | Competent genre exercise; nothing specific to say about it |
| **Freshness** | New release, or an overlooked record the moment genuinely re-opens | Recent only because the release date says so; no reason it belongs *now* |
| **Sequence utility** | A clear role — opener, centerpiece, breather, closer — and transitions that work | A good track with no slot; sequencing around it costs more than it adds |
| **Source credibility** | Covered by sources with a track record, ideally more than one independent source | A single enthusiastic post and nothing else (see risk flags in the dossier) |

## Decision record

Every edition's curation produces a decision record: candidates considered,
tier per candidate, picks, rejects, and the reason for each reject. The skeptic
pass appends its objections and the curator's answers. The record is committed
with the edition's data — the judgment trail is part of the product.

## Editorial bar (stage 5)

Every published blurb must contain one concrete musical detail, one
scene/context link, and one reason the track is here *now* — all traceable to
the dossier. Generic praise is a defect, checked in review alongside the
existing verbatim-quote enforcement.
