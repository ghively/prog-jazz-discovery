# Source Scorecard

Every source has to keep earning its place. Each run records per-source yield;
the scorecard is reviewed when sources are added, demoted, or rotated out.

## Per-run record

One row per source per edition, committed with the edition's working files:

| Field | Meaning |
| ----- | ------- |
| `edition` | Edition date |
| `source` | Source key from the fixed source-key registry (one key per source — no aliases) |
| `candidates` | Candidates this source contributed to the harvest pool |
| `shortlisted` | Candidates that received a dossier |
| `final` | Candidates that made the published playlist |
| `keepers` | Of those, tracks later labelled **keeper** by the owner (see CALIBRATION.md) |
| `notes` | Anything notable: thin week, paywall change, feed breakage, unusual hit |

## Reading the scorecard

- **Yield is a funnel, not a single ratio.** A source with many candidates and
  no finalists is noise; a source with two candidates and two keepers is gold.
- **Keeper yield is the number that matters**, and it lags by one feedback
  round — an edition's sources aren't fully scored until its tracks are
  labelled.
- Historical baseline: two sources (the PRJ and TOTW feeds) supplied roughly
  a third of cited tracks in the 2026 run. That
  weight is a starting observation, not an entitlement — the scorecard makes
  every source re-earn it.

## Demotion and rotation

- A source with persistently low shortlist yield across several editions is
  demoted (less exploration depth) or rotated out at the owner's decision.
- A high-yield source earns deeper exploration next run — follow its links,
  labelmates, and artist graph further (stage 1's label-led and artist-led
  lanes start there).
- New sources enter on probation: their first editions' rows are watched
  before they earn caps comparable to established sources.
- Source changes are pull requests, like everything else — the scorecard rows
  are the evidence attached.
