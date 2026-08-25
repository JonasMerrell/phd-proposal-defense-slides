# Modular defense deck

This is a 5-file split of `Defense-slides/Certification-by-Analysis-light.html`
so main.html stays pure formatting and every group of slides — the
intro/conclusion matter and each objective — can be edited independently
(by hand, or by separate agents working in parallel) without stepping on
each other or on shared formatting.

## The files

- **main.html** — pure global formatting/infrastructure: fonts, the full CSS
  design system, reveal.js + KaTeX libraries, the toc-bar/deck-editor
  runtime scripts. No slide content at all. One placeholder marks where
  everything else goes:

  ```html
  <!-- INCLUDE: intro-conclusion.html -->
  ```

- **intro-conclusion.html** — the non-objective slides (title, outline,
  motivation, approach, broader impacts, summary, timeline, thank-you),
  with three placeholder comments marking where each objective's slides
  get spliced in, in their proper place between "approach" and "impacts":

  ```html
  <!-- INCLUDE: objective1.html -->
  <!-- INCLUDE: objective2.html -->
  <!-- INCLUDE: objective3.html -->
  ```

- **objective1.html / objective2.html / objective3.html** — just that
  objective's `<section>` slides, nothing else. Edit these freely; they
  don't need to know about each other or about main.html's internals.

- **build.py** — stitches all five files into one presentable deck (in two
  passes: intro-conclusion.html into main.html, then the objective files
  into the placeholders that arrive with it).

- **dist/Certification-by-Analysis-light.html** — the built output. **This
  is the file you actually open/present from.** It's regenerated every time
  you run the build, so don't hand-edit it.

## Workflow

1. Edit `main.html` for global/shared changes (colors, fonts, libraries),
   `intro-conclusion.html` for the non-objective slides, or
   `objective1.html` / `objective2.html` / `objective3.html` for that
   objective's slide content.
2. Run:
   ```
   python3 build.py
   ```
3. Open `dist/Certification-by-Analysis-light.html` in a browser to present
   or preview.

`build.py --only <N...>` builds ONLY the named part(s) — `1`/`2`/`3` select
that objective, and `0` selects intro-conclusion.html itself. Whichever of
`0`/`1`/`2`/`3` you don't name is left out entirely:

- `--only 2` — just Objective 2's slides, no intro-conclusion.html at all
  (no title, outline, motivation, approach, impacts, summary, timeline, or
  thank-you).
- `--only 0` — just intro-conclusion.html's slides, no objectives.
- `--only 0 2` — intro-conclusion.html + Objective 2, skipping 1 and 3.

This is for fast, isolated preview/iteration on a subset of the deck. It
writes to a separate `dist/Certification-by-Analysis-light.only<N[-N...]>.html`
so it can never be confused with, or accidentally clobber, the full deck.

Each objective file can gain or lose slides freely — the table-of-contents
progress bar figures out section boundaries at runtime from a `data-sec`
attribute on each `<section>` (1=Motivation, 2=Approach, 3=Objective 1,
4=Objective 2, 5=Objective 3, 6=Summary), instead of a hardcoded slide-index
array. That array was a recurring source of bugs in the old single-file deck
(the toc-bar would silently go blank whenever a slide got added/removed
without also hand-updating the index list) — this design removes that
failure mode entirely. New `<section>` elements in an objective file just
need `data-sec="N"` set to the matching number; everything else (slide
numbering, "done"/"current" highlighting) follows automatically.

## Images and the interactive demos

`figs/` (~300MB) and `Defect_uncertainty_study.html` (~6MB) live at the top
of this project — this is now the canonical copy, independent of
`../Defense-slides/figs/`. Source files reference them with plain
`figs/whatever.png`-style paths. `build.py` makes sure `dist/` has its own
copy of both (via `cp -r`, since this mount supports neither symlinks nor
Python's `shutil.copytree`/`copy2` — both try operations the mount
rejects); that copy only happens once and is left alone on later builds, so
rebuilding the HTML stays fast. If you add a new image, drop it in this
project's `figs/` folder and reference it the normal way
(`figs/newimage.png`) from whichever objective file uses it — then delete
`dist/figs/` (or just the one changed file) so the next build picks up the
new copy.

## The in-browser deck-editor

`dist/Certification-by-Analysis-light.html` still has the same click-to-edit
deck-editor as the original single-file deck (drag/resize images, edit text
inline, hit the save button). That save button downloads a full merged
snapshot (`deck-edited-<timestamp>.html`) — it has no way to write back into
the 5 source files automatically. If you use it:

1. The download lands in your browser's downloads folder (or wherever you
   save it) — move it into this folder if you want to reconcile it.
2. Diff it against `dist/Certification-by-Analysis-light.html` to see what
   actually changed.
3. Manually port those changes into `main.html` / `intro-conclusion.html` /
   the relevant `objective*.html`.
4. Re-run `python3 build.py` and delete the downloaded snapshot.

For anything beyond a quick visual nudge, editing the source `.html` files
directly and rebuilding is the more reliable path — it's what this project
is set up for.

## What's not preserved from the parallel objective2/objective3 drafts

Both source drafts (`Certification-by-Analysis-light-obj2.html` and
`-obj3.html` in `../Defense-slides/`) were full standalone copies of the
whole deck at some earlier point, each with their own copy of the shared
CSS/JS. Only the actual objective-specific slide markup was pulled out of
them into `objective2.html`/`objective3.html`; their copies of the shared
stylesheet/scripts were discarded in favor of this project's `main.html`,
which carries all of this session's accumulated global formatting work
(font-size pass, logo/toc-bar fixes, etc.). Two small pieces of
objective-specific CSS/JS that only obj3's draft needed (the "Swap plot"
button on the local-vs-global plasticity slide) were folded into
`main.html` so that slide keeps working.

Inline slide-title font sizes in the objective2/3 drafts were normalized to
match this deck's current two-tier scale (46px / 41px) rather than whatever
smaller sizes the original drafts used.
