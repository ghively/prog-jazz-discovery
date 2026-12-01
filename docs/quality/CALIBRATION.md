# Calibration

How the pipeline's judgment stays honest over time: a labelled regression set,
an explicit feedback loop, and backtesting before any judgment change ships.

## The regression set

The **13 editions published August–October 2026** (386 tracks) are the
calibration set. They are real runs with real outcomes — picks that landed,
picks that were merely tolerated, and picks that, in hindsight, should have
been cut.

## Labels

The owner labels tracks from published editions:

| Label | Meaning |
| ----- | ------- |
| **keeper** | This is what the pipeline is for |
| **fine** | Acceptable; no regret, no excitement |
| **cut** | Should not have shipped |

Rules for labels:

- Labels are **explicit only** — given by the owner, in the handoff thread or
  on the site, in about a minute per edition.
- Labels are **never inferred** from listening history, skips, saves, or any
  other engagement signal. That is the pipeline's founding rule, not a
  technicality.
- Labels land in this repo as the calibration record: edition date, artist,
  track, label, and an optional one-line note.

## Backtesting

Before any change to the rubric, the curation prompts, or the skeptic pass
ships:

1. Run the changed judgment against the labelled set: would it have kept the
   **cut** tracks out? Would it have kept the **keepers** in?
2. Report the result in the pull request — keepers lost and cuts admitted,
   counted, not vibes.
3. A change that regresses the set does not ship without the owner's explicit
   decision to accept the regression.

This is CI for taste: judgment changes are code changes, and the labelled past
is the test suite.

## Growing the set

Every new edition joins the regression set once the owner labels it. Unlabelled
editions still ship; they just don't calibrate anything until labelled. Over
time the labelled set — not anyone's memory of what worked — is what the
rubric answers to.
