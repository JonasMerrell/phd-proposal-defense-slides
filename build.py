#!/usr/bin/env python3
"""
Stitches main.html + intro-conclusion.html + objective1.html +
objective2.html + objective3.html into a single presentable deck at
dist/Certification-by-Analysis-light.html.

Usage:
    python3 build.py                # full deck: intro/conclusion + all three objectives
    python3 build.py --only 2       # ONLY Objective 2's slides
    python3 build.py --only 1 3     # ONLY Objectives 1 and 3's slides
    python3 build.py --only 0       # ONLY intro-conclusion.html, no objective slides
    python3 build.py --only 0 2     # intro-conclusion.html + Objective 2's slides only

--only takes one or more of 0/1/2/3 and is for quickly previewing/iterating
on a subset of the deck: 1/2/3 select that objective's slides, and 0 selects
intro-conclusion.html (title, outline, motivation, approach, impacts,
summary, timeline, thank-you). Whichever of 0/1/2/3 you don't name is left
out entirely -- so `--only 0` is just the intro/conclusion slides with no
objectives, and `--only 2` is just Objective 2's slides with no
intro-conclusion.html at all. A partial build never touches
dist/Certification-by-Analysis-light.html -- it writes to a separate
dist/Certification-by-Analysis-light.only<N[-N...]>.html so it can't be
mistaken for (or accidentally clobber) the full deck.

main.html is pure global formatting/infrastructure -- fonts, the CSS design
system, reveal.js + KaTeX libraries, the toc-bar/deck-editor runtime scripts
-- and holds no slide content itself. It has a single placeholder marking
where all the slides go:

    <!-- INCLUDE: intro-conclusion.html -->

On a full build, intro-conclusion.html (the non-objective slides) is spliced
in there first; it in turn holds three placeholders, in their proper place
between "approach" and "impacts", that then get the objective files spliced
into them:

    <!-- INCLUDE: objective1.html -->
    <!-- INCLUDE: objective2.html -->
    <!-- INCLUDE: objective3.html -->

On a --only build, main.html's single placeholder is filled directly with
just whichever of intro-conclusion.html / objective1.html / objective2.html /
objective3.html were selected, concatenated in deck order (0, 1, 2, 3).

All five content files (intro-conclusion + the three objectives) can be
edited independently -- in parallel, by hand or by separate agents --
without touching shared formatting in main.html. Run this script after
editing any of them to regenerate the deck you actually present from.

figs/ and Defect_uncertainty_study.html live at the top of this project
(this is now the canonical copy -- add new images/demos here, not in
../Defense-slides/). This script makes sure dist/ has its own copy of both,
since that's where the built HTML actually needs them to resolve its plain
"figs/whatever.png"-style relative paths. Symlinks aren't usable here (this
project sits on a network mount that doesn't support them) -- and neither is
Python's shutil.copytree/copy2 (it tries to copy file metadata afterwards,
which the mount also rejects) -- so this shells out to plain `cp -r`, which
works fine on this mount. Done once and left alone on later builds (only the
HTML is rebuilt every time).
"""
import argparse
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
DIST = HERE / "dist"

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument(
    "--only", type=int, nargs="+", choices=(0, 1, 2, 3), metavar="N",
    help="build ONLY these part(s): 0=intro-conclusion.html, 1/2/3=that objective; default is the full deck",
)
args = parser.parse_args()

full_build = not args.only
included = [0, 1, 2, 3] if full_build else sorted(set(args.only))

DIST.mkdir(exist_ok=True)

main_text = (HERE / "main.html").read_text()
ic_placeholder = "<!-- INCLUDE: intro-conclusion.html -->"
if ic_placeholder not in main_text:
    raise SystemExit(f"main.html is missing the {ic_placeholder!r} marker")

if full_build:
    # Pass 1: splice the non-objective slides (with the objective placeholders
    # still embedded inside them) into main.html.
    main_text = main_text.replace(ic_placeholder, (HERE / "intro-conclusion.html").read_text().rstrip("\n"), 1)

    # Pass 2: splice each objective's slides into the placeholders now present
    # in the combined text.
    for n in (1, 2, 3):
        placeholder = f"<!-- INCLUDE: objective{n}.html -->"
        if placeholder not in main_text:
            raise SystemExit(f"intro-conclusion.html is missing the {placeholder!r} marker")
        fragment = (HERE / f"objective{n}.html").read_text()
        main_text = main_text.replace(placeholder, fragment.rstrip("\n"), 1)
else:
    # Any other --only combination: concatenate the selected part(s) in deck
    # order (0 first if present, then 1/2/3), skipping the rest entirely.
    parts = []
    if 0 in included:
        ic_text = (HERE / "intro-conclusion.html").read_text()
        for n in (1, 2, 3):
            placeholder = f"<!-- INCLUDE: objective{n}.html -->"
            if n in included:
                parts_marker = (HERE / f"objective{n}.html").read_text().rstrip("\n")
                ic_text = ic_text.replace(placeholder, parts_marker, 1)
            else:
                ic_text = ic_text.replace(placeholder, "", 1)
        parts.append(ic_text.rstrip("\n"))
    else:
        for n in (1, 2, 3):
            if n in included:
                parts.append((HERE / f"objective{n}.html").read_text().rstrip("\n"))
    main_text = main_text.replace(ic_placeholder, "\n\n".join(parts), 1)

if full_build:
    out_name = "Certification-by-Analysis-light.html"
else:
    out_name = "Certification-by-Analysis-light.only" + "-".join(str(n) for n in included) + ".html"

out_path = DIST / out_name
out_path.write_text(main_text)
if full_build:
    label = "full deck"
else:
    parts_label = ["intro-conclusion" if n == 0 else f"objective {n}" for n in included]
    label = " + ".join(parts_label) + " ONLY"
print(f"Built {out_path} ({label}, {len(main_text.splitlines())} lines)")

dist_figs = DIST / "figs"
if not dist_figs.exists():
    print("Copying figs/ into dist/ (first build, ~300MB, may take a moment)...")
    dist_figs.mkdir(parents=True, exist_ok=True)
# "cp -u" only copies sources that are newer than their dist counterpart, so this
# stays cheap on rebuilds while still picking up edits to figures and demo pages.
# (The old "if not exists" guard copied figs/ on the FIRST build only, so any later
# edit to e.g. figs/interactive_K.html silently never reached dist/.)
subprocess.run(["cp", "-ru", f"{HERE / 'figs'}/.", f"{dist_figs}/"], check=True)

dist_demo = DIST / "Defect_uncertainty_study.html"
subprocess.run(["cp", "-u", str(HERE / "Defect_uncertainty_study.html"), str(dist_demo)], check=True)

print(f"dist/ has: {out_path.name}, figs/, Defect_uncertainty_study.html")
