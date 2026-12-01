# Static Site Builder

The *Now Spinning* static-site generator: `build_site.py` renders one
vinyl-aesthetic page per published edition plus a front page and an Explore
index, and `qa.py` is its QA gate (exit 0 = safe to deploy).

This directory is maintained in this repository as part of the Prog & Jazz
Discovery pipeline rebuild. `examples/` holds real edition data
(`edition.json` + `tracks.json` per date) so the generator can be exercised
without the live workspace. The published site is
[music.hively.dev](https://music.hively.dev).
