#!/usr/bin/env python3
"""QA gate for the Now Spinning site build. Exit 0 = safe to deploy.
Checks the bugs found during the 2026-09-02 build sessions, plus the
deterministic consistency gates added 2026-09-05 (spec items 2):
data/site/playlist consistency, duplicate track/artist detection, source
attribution presence, and cross-edition repeat refusal."""
import re, sys, json, os
from pathlib import Path

DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def norm(s):
    return "".join(c for c in str(s).casefold() if c.isalnum())

def run_qa(base):
    """base = site dir (contains out/, data/). Returns list of failure msgs."""
    OUT = base / "out"
    DATA = base / "data"
    failures = []
    def fail(msg): failures.append(msg)
    def good(msg): print(f"ok:   {msg}")

    if not OUT.exists():
        return ["out/ missing — site not built"]
    editions = [d for d in OUT.iterdir()
                if d.is_dir() and DATE_DIR_RE.fullmatch(d.name)]
    if not editions: fail("no edition pages built")
    for d in editions:
        raw = (d / "index.html").read_text(encoding="utf-8")
        sleeves = len(re.findall(r'class="sleeve[\" ]', raw))
        modals = raw.count('class="modal-back"')
        ids = set(re.findall(r'id="modal-([0-9A-Za-z]+)"', raw))
        if sleeves == modals == len(ids) and sleeves > 0:
            good(f"{d.name}: {sleeves} sleeves == modals == unique ids")
        else:
            fail(f"{d.name}: sleeves={sleeves} modals={modals} uniq={len(ids)} mismatch")
        if "<style>" in raw and "</style>" in raw: good(f"{d.name}: style tags present")
        else: fail(f"{d.name}: missing <style> wrapper (CSS-as-text bug)")
        # 2026-09-29 lesson (Week 8): agent hand-wrote tracks.json without
        # album_art, so 79 <img> rendered with src="". Artwork is required.
        empty_src = raw.count('src=""')
        if empty_src == 0: good(f"{d.name}: no empty image src attributes")
        else: fail(f"{d.name}: {empty_src} empty img src (missing album_art — "
                   f"re-fetch tracks.json from Spotify API)")
        ed_path = DATA / d.name / "edition.json"
        tk_path = DATA / d.name / "tracks.json"
        if not ed_path.exists() or not tk_path.exists():
            fail(f"{d.name}: edition.json/tracks.json missing under data/")
            continue
        ed = json.loads(ed_path.read_text(encoding="utf-8"))
        tk = json.loads(tk_path.read_text(encoding="utf-8"))
        # 2026-09-29: album_art required per track (Week 8 regression guard)
        no_art = [t["uri"] for t in tk["tracks"] if not str(t.get("album_art", "")).strip()]
        if not no_art: good(f"{d.name}: all {len(tk['tracks'])} tracks have album_art")
        else: fail(f"{d.name}: {len(no_art)} tracks missing album_art (fetch from Spotify API)")
        inlist = {t["uri"] for t in tk["tracks"]}
        if set(ed.get("blurbs", {})) == inlist: good(f"{d.name}: blurbs cover all tracks")
        else: fail(f"{d.name}: blurbs missing {sorted(inlist - set(ed.get('blurbs',{})))[:3]}")
        if set(ed.get("tags", {})) == inlist: good(f"{d.name}: genre tags cover all tracks")
        else: fail(f"{d.name}: tags missing {sorted(inlist - set(ed.get('tags',{})))[:3]}")
        if ed.get("theme", {}).get("paras"): good(f"{d.name}: theme essay present")
        else: fail(f"{d.name}: theme essay missing")
        # D-4 (2026-09-02): every track must carry a non-empty lane from edition.json
        lanes = ed.get("lanes") or {}
        empty_lane = [t["uri"] for t in tk["tracks"] if not str(lanes.get(t["uri"], "")).strip()]
        if not empty_lane: good(f"{d.name}: all {len(tk['tracks'])} tracks have a lane")
        else: fail(f"{d.name}: {len(empty_lane)} tracks missing lane (D-4 regression)")
        # scene_mode required when the edition features a scene (v3 scene modes)
        if ed.get("scene") and ed.get("scene_mode"):
            good(f"{d.name}: scene_mode '{ed['scene_mode']}' recorded")
        elif ed.get("scene") and not ed.get("scene_mode"):
            fail(f"{d.name}: scene present but scene_mode missing")
        if ed.get("scene_mode") == "living":
            now = ed.get("theme", {}).get("deep", {}).get("now") or {}
            if all(now.get(k) for k in ("bands", "labels", "cities")):
                good(f"{d.name}: living deep.now has bands, labels, cities")
            else:
                fail(f"{d.name}: living deep.now missing bands, labels, or cities")
            if 'class="scene-notes"' in raw and 'class="scene-panel"' not in raw and 'class="tree"' not in raw:
                good(f"{d.name}: living editorial notes rendered without panels or lineage trees")
            else:
                fail(f"{d.name}: living scene is missing editorial notes or rendered panels/lineage trees")
            for key in ("bands", "labels", "cities"):
                missing = [item["name"] for item in now.get(key, []) if item["name"] not in raw]
                if missing:
                    fail(f"{d.name}: living {key} missing from HTML: {missing[:3]}")
                else:
                    good(f"{d.name}: living {key} rendered")
        mode = ed.get("scene_mode")
        deep = ed.get("theme", {}).get("deep", {})
        mode_requirements = {
            "lineage": ("trees", 'class="tree"'),
            "living": ("now", 'class="scene-notes"'),
            "moment": ("timeline", 'class="moment-timeline"'),
            "microgenre": ("sound_markers", 'class="microgenre-essay"'),
        }
        if mode in mode_requirements:
            field, marker = mode_requirements[mode]
            if deep.get(field) and marker in raw:
                good(f"{d.name}: {mode} has its editorial renderer and required deep data")
            else:
                fail(f"{d.name}: {mode} missing required deep data '{field}' or renderer '{marker}'")

        # ---- 2026-09-05: playlist/site/data consistency ----
        uri_ids = {u.rsplit(":", 1)[-1] for u in inlist}
        tids = set(re.findall(r'data-tid="([0-9A-Za-z]+)"', raw))
        if ids == uri_ids and tids == uri_ids:
            good(f"{d.name}: built page track set == tracks.json ({len(uri_ids)} tracks)")
        else:
            fail(f"{d.name}: built page/tracks.json mismatch: only-in-html={sorted(ids - uri_ids)[:3]} "
                 f"only-in-data={sorted(uri_ids - ids)[:3]}")
        if ed.get("playlist_url") and ed["playlist_url"] not in raw:
            fail(f"{d.name}: playlist URL missing from built page")
        elif ed.get("playlist_url"):
            good(f"{d.name}: playlist URL present on built page")
        if ed.get("playlist_id") and ed.get("playlist_url") and ed["playlist_id"] not in ed["playlist_url"]:
            fail(f"{d.name}: edition playlist_id not contained in playlist_url")

        # ---- 2026-09-05: duplicate track/artist within edition ----
        seen_u, seen_a = {}, {}
        for t in tk["tracks"]:
            u = t["uri"]
            a = (t.get("artists") or [t.get("artist") or ""])[0]
            if u in seen_u: fail(f"{d.name}: duplicate track {u} (rows {seen_u[u]}, positions differ)")
            else: seen_u[u] = True
            na = norm(a)
            if na in seen_a: fail(f"{d.name}: duplicate artist '{a}' within edition")
            else: seen_a[na] = True
        if len(seen_u) == len(tk["tracks"]) and len(seen_a) == len(tk["tracks"]):
            good(f"{d.name}: no duplicate tracks/artists within edition")

        # ---- 2026-09-05: source attribution presence ----
        bad_src = []
        for t in tk["tracks"]:
            b = ed.get("blurbs", {}).get(t["uri"]) or {}
            src = b.get("src") or ""
            if not src or src not in (ed.get("sources") or {}):
                bad_src.append(t["uri"])
        if not bad_src: good(f"{d.name}: every track's blurb cites a known source")
        else: fail(f"{d.name}: {len(bad_src)} tracks missing source attribution "
                   f"(blurbs.src not in edition.sources): {bad_src[:3]}")

    # ---- 2026-09-05: cross-edition repeat refusal (data archive) ----
    by_uri = {}
    for d in sorted(DATA.iterdir()) if DATA.exists() else []:
        if not d.is_dir() or not DATE_DIR_RE.fullmatch(d.name):
            continue
        tp = d / "tracks.json"
        if not tp.exists():
            continue
        for t in json.loads(tp.read_text(encoding="utf-8"))["tracks"]:
            by_uri.setdefault(t["uri"], []).append(d.name)
    repeats = {u: ds for u, ds in by_uri.items() if len(set(ds)) > 1}
    if repeats:
        fail(f"cross-edition track repeats (no track may ever repeat): "
             f"{ {u: ds for u, ds in list(repeats.items())[:3]} }")
    elif by_uri:
        good(f"archive: {len(by_uri)} unique tracks, no cross-edition repeats")

    front_p = OUT / "index.html"
    if not front_p.exists():
        fail("front page missing")
    else:
        front = front_p.read_text(encoding="utf-8")
        i_mast_end = front.find("</header>")
        i_stats = front.find('class="stats-row"')
        i_nav = front.find("<nav")
        i_hero = front.find('class="hero"')
        if i_mast_end < i_stats < i_nav < i_hero:
            good("front: stats bar under tagline (masthead < stats < nav < hero)")
        else:
            fail(f"front: stats bar misplaced (mast={i_mast_end} stats={i_stats} nav={i_nav} hero={i_hero})")
        # duplicate outlet display names in the source line
        src_line = re.search(r'Sourced from the week.{0,2000}?</div>', front, re.S)
        if src_line:
            outlets = re.findall(r'rel="noopener">([^<]+)</a>', src_line.group(0))
            if len(outlets) == len(set(outlets)): good(f"front: source line deduped ({len(outlets)} outlets)")
            else: fail(f"front: duplicate outlets in source line: {[o for o in outlets if outlets.count(o)>1]}")
        # 2026-09-29: archive thumbnails read playlist images — editions fetched
        # before Spotify generated the cover shipped empty src (editions 4 & 7).
        empty_front = front.count('src=""')
        if empty_front == 0: good("front: no empty image src (archive thumbnails)")
        else: fail(f"front: {empty_front} empty img src (refetch playlist images into tracks.json)")
    if (OUT / "explore" / "index.html").exists(): good("explore page built")
    else: fail("explore page missing")
    return failures

def main():
    base = Path(__file__).resolve().parent
    if "PD_SITE_DIR" in os.environ:
        base = Path(os.environ["PD_SITE_DIR"]).resolve()
    elif "PD_HOME" in os.environ:
        base = Path(os.environ["PD_HOME"]).resolve() / "site"

    failures = run_qa(base)
    sys.exit(1 if failures else 0)

if __name__ == "__main__":
    main()
