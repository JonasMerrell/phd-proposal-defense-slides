#!/usr/bin/env python3
"""Export the interactive K_I-vs-phi tool from fig_gen.ipynb to a self-contained
HTML file with no Python/Jupyter dependency at view time.

The RBF interpolation of the FE (FRANC3D) data over (a/c, a/t, c/b) is evaluated
once here on a fixed grid and baked into the page as a JSON lookup table; the
browser does trilinear interpolation against that table instead of rebuilding
the RBF interpolator or loading the ~640k-row source CSV. The analytic model
factors (fw, M, g) are pure algebraic functions of the a/c, a/t, c/b ratios (no
elliptic integral involved), so they are re-derived directly in JS. The one
piece that does need an elliptic integral -- K_EE, normalized by sqrt(a)*sigma
-- turns out to depend on a/c and phi only (not a/t, c/b, or absolute scale;
verified numerically against bingo_eqns.K_EE before relying on it here), so its
lookup table is a cheap 2D (a/c, phi) grid rather than a 3D one.

Usage: python3 export_html.py [output.html]
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.interpolate import RBFInterpolator

from bingo_eqns import K_EE

FDIR = "/run/user/1000/kio-fuse-QQEpPM/smb/u1155988%40users.coe.utah.edu@chunk.mech.utah.edu/mprime/Students/JonasMerrell/Jonas/bingo_paper/bingo/plotting"
OUT_HTML = sys.argv[1] if len(sys.argv) > 1 else "interactive_K.html"

# Grid resolution for the exported lookup tables.
N_AC, N_AT, N_CB, N_PHI = 14, 14, 14, 60
AC_RANGE = (1.0, 2.0)
AT_RANGE = (0.001, 0.8)
CB_RANGE = (0.001, 0.4)
ROUND_DP = 5


def build_tables():
    train = pd.read_csv(f'{FDIR}/csvs/new_F3D_data_TRAIN_with_failed.csv')
    df3 = train[np.isin(train['ID'], [0, 3])].copy()
    df3['y'] = df3['KI'] / (np.sqrt(df3['a']) * df3['sigma'])

    slider_cols = ['a/c', 'a/t', 'c/b']
    phi_grid = np.linspace(0, np.pi, N_PHI)

    # One KI(phi) curve per unique (a/c, a/t, c/b) design point, resampled onto
    # phi_grid, same construction as the notebook's RBF interpolator.
    combo_points, combo_curves = [], []
    for (ac, at, cb), sub in df3.groupby(slider_cols):
        sub = sub.sort_values('phi')
        combo_points.append((ac, at, cb))
        combo_curves.append(np.interp(phi_grid, sub['phi'].values, sub['y'].values))
    combo_points = np.array(combo_points)
    combo_curves = np.array(combo_curves)

    # Known asymptotic limit: a/c=1, a/t -> 0, c/b -> 0 approaches 1.13, flat in phi.
    combo_points = np.vstack([combo_points, [[1.0, 0.0, 0.0]]])
    combo_curves = np.vstack([combo_curves, np.full((1, N_PHI), 1.13)])

    rbf = RBFInterpolator(combo_points, combo_curves, kernel='thin_plate_spline', degree=1)

    ac_grid = np.linspace(*AC_RANGE, N_AC)
    at_grid = np.linspace(*AT_RANGE, N_AT)
    cb_grid = np.linspace(*CB_RANGE, N_CB)

    query = np.array([[ac, at, cb] for ac in ac_grid for at in at_grid for cb in cb_grid])
    y_interp = rbf(query).reshape(N_AC, N_AT, N_CB, N_PHI)

    # Kee_norm = K_EE(a,c,phi,sigma) / (sqrt(a)*sigma): sigma cancels, and this
    # turns out to depend only on a/c and phi (verified against bingo_eqns.K_EE
    # by evaluating at several unrelated absolute scales of a -- identical to
    # float precision), so a is arbitrary here (fixed at 1) and c/b never enters.
    kee_norm = np.zeros((N_AC, N_PHI))
    for i, ac in enumerate(ac_grid):
        a_arr = np.ones(N_PHI)
        c_arr = np.full(N_PHI, 1.0 / ac)
        sigma_arr = np.ones(N_PHI)
        kee_norm[i, :] = K_EE(a_arr, c_arr, phi_grid, sigma_arr)

    return {
        'ac_grid': [round(v, 6) for v in ac_grid.tolist()],
        'at_grid': [round(v, 6) for v in at_grid.tolist()],
        'cb_grid': [round(v, 6) for v in cb_grid.tolist()],
        'phi_grid': [round(v, 6) for v in phi_grid.tolist()],
        'y_interp': np.round(y_interp, ROUND_DP).tolist(),
        'kee_norm': np.round(kee_norm, ROUND_DP).tolist(),
    }


HTML_TEMPLATE = r"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>K_I vs phi -- semi-elliptical surface crack</title>
<style>
  :root {
    --bg: #ffffff; --fg: #1a1a1a; --muted: #6b7280; --border: #d1d5db;
    --fw-color: #4C72B0; --m-color: #DD8452; --g-color: #55A868; --off-color: #d3d3d3;
    --data-color: #1a1a1a; --model-color: #c0392b;
  }
  @media (prefers-color-scheme: dark) {
    :root { --bg: #1e1e1e; --fg: #e5e5e5; --muted: #9ca3af; --border: #4b5563; }
  }
  * { box-sizing: border-box; }
  body {
    background: var(--bg); color: var(--fg); font-family: -apple-system, Segoe UI, sans-serif;
    margin: 0; padding: 24px; display: flex; flex-direction: column; align-items: center; gap: 16px;
  }
  h1 { font-size: 1.1rem; font-weight: 600; margin: 0; }
  .controls { display: flex; flex-direction: column; gap: 10px; width: 100%; max-width: 900px; }
  .slider-row { display: grid; grid-template-columns: 90px 1fr 70px; align-items: center; gap: 10px; }
  .slider-row label { font-family: monospace; font-size: 0.95rem; }
  .slider-row output { font-family: monospace; font-size: 0.9rem; text-align: right; color: var(--muted); }
  input[type=range] { width: 100%; }
  .toggles { display: flex; gap: 10px; }
  .toggle-btn {
    border: 1px solid var(--border); border-radius: 6px; padding: 6px 16px; font-family: monospace;
    font-size: 0.95rem; cursor: pointer; background: var(--off-color); color: #1a1a1a; transition: background 0.15s;
  }
  .toggle-btn[data-on="true"][data-factor="fw"] { background: var(--fw-color); color: white; }
  .toggle-btn[data-on="true"][data-factor="m"]  { background: var(--m-color); color: white; }
  .toggle-btn[data-on="true"][data-factor="g"]  { background: var(--g-color); color: white; }
  .panels { display: flex; flex-wrap: nowrap; gap: 16px; justify-content: center; width: 100%; max-width: 1040px; }
  .panel { border: 1px solid var(--border); border-radius: 8px; padding: 8px; background: var(--bg); }
  .panel-title { text-align: center; font-family: monospace; font-size: 0.95rem; margin-bottom: 4px; min-height: 1.3em; }
  svg { display: block; }
  .legend { display: flex; gap: 16px; justify-content: center; font-family: monospace; font-size: 0.85rem; margin-top: 4px; }
  .legend-item { display: flex; align-items: center; gap: 6px; }
  .legend-swatch { width: 16px; height: 3px; display: inline-block; }
</style>
</head>
<body>

<h1>K<sub>I</sub> vs &#966; &mdash; semi-elliptical surface crack</h1>

<div class="controls">
  <div class="slider-row">
    <label for="s-ac">a/c</label>
    <input type="range" id="s-ac">
    <output id="o-ac"></output>
  </div>
  <div class="slider-row">
    <label for="s-at">a/t</label>
    <input type="range" id="s-at">
    <output id="o-at"></output>
  </div>
  <div class="slider-row">
    <label for="s-cb">c/b</label>
    <input type="range" id="s-cb">
    <output id="o-cb"></output>
  </div>
  <div class="toggles">
    <button class="toggle-btn" data-factor="fw" data-on="false">fw</button>
    <button class="toggle-btn" data-factor="m"  data-on="false">m</button>
    <button class="toggle-btn" data-factor="g"  data-on="false">g</button>
  </div>
</div>

<div class="panels">
  <div class="panel">
    <div class="panel-title" id="plot-title"></div>
    <svg id="plot-svg" width="480" height="340" viewBox="0 0 480 340"></svg>
    <div class="legend">
      <div class="legend-item"><span class="legend-swatch" style="background:var(--data-color)"></span>FRANC3D</div>
      <div class="legend-item"><span class="legend-swatch" style="background:var(--model-color)"></span>model</div>
    </div>
  </div>
  <div class="panel">
    <div class="panel-title">crack schematic</div>
    <svg id="schem-svg" width="480" height="260" viewBox="0 0 480 260"></svg>
  </div>
</div>

<script id="data-json" type="application/json">__DATA_JSON__</script>
<script>
const DATA = JSON.parse(document.getElementById('data-json').textContent);
const { ac_grid, at_grid, cb_grid, phi_grid, y_interp, kee_norm } = DATA;
const N_PHI = phi_grid.length;

// ---- generic 1D "which bracket + fractional weight" helper ----
function bracket(grid, v) {
  const n = grid.length;
  if (v <= grid[0]) return [0, 0, 0];
  if (v >= grid[n - 1]) return [n - 2, n - 1, 1];
  let lo = 0, hi = n - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (grid[mid] <= v) lo = mid; else hi = mid;
  }
  const t = (v - grid[lo]) / (grid[hi] - grid[lo]);
  return [lo, hi, t];
}

// Trilinear interpolation of the (N_AC, N_AT, N_CB, N_PHI) y_interp table,
// returning a length-N_PHI curve at the query point.
function lookupYInterp(ac, at, cb) {
  const [i0, i1, ti] = bracket(ac_grid, ac);
  const [j0, j1, tj] = bracket(at_grid, at);
  const [k0, k1, tk] = bracket(cb_grid, cb);
  const w = [
    [i0, j0, k0, (1 - ti) * (1 - tj) * (1 - tk)],
    [i1, j0, k0, ti * (1 - tj) * (1 - tk)],
    [i0, j1, k0, (1 - ti) * tj * (1 - tk)],
    [i1, j1, k0, ti * tj * (1 - tk)],
    [i0, j0, k1, (1 - ti) * (1 - tj) * tk],
    [i1, j0, k1, ti * (1 - tj) * tk],
    [i0, j1, k1, (1 - ti) * tj * tk],
    [i1, j1, k1, ti * tj * tk],
  ];
  const out = new Array(N_PHI).fill(0);
  for (const [i, j, k, weight] of w) {
    if (weight === 0) continue;
    const curve = y_interp[i][j][k];
    for (let p = 0; p < N_PHI; p++) out[p] += weight * curve[p];
  }
  return out;
}

// Bilinear interpolation of the (N_AC, N_PHI) kee_norm table.
function lookupKeeNorm(ac) {
  const [i0, i1, ti] = bracket(ac_grid, ac);
  const c0 = kee_norm[i0], c1 = kee_norm[i1];
  const out = new Array(N_PHI);
  for (let p = 0; p < N_PHI; p++) out[p] = (1 - ti) * c0[p] + ti * c1[p];
  return out;
}

// Analytic shape-correction factors (bingo_eqns.get_bingo, equation 2223),
// re-derived purely in terms of the a/c, a/t, c/b ratios -- verified to match
// the Python implementation exactly regardless of absolute a/c/t/b scale.
function fwFactor(ac, at, cb) {
  return Math.pow(at + Math.cos(at), 0.25) / Math.sqrt(Math.cos(cb));
}
function mFactor(ac, at, cb) {
  const D = 3.079476 * ac * at + 1.026492 * ac + Math.sqrt(at) - 1.026492 * at;
  return 1 - (ac - 1) * Math.pow(at, 1.5) / D;
}
function gFactor(ac, at, cb, phi) {
  const A = 0.656 - 1.367 * Math.sin(0.324 * (ac * at * at - ac * cb * at) - at + 1.76);
  const out = new Array(phi.length);
  for (let p = 0; p < phi.length; p++) {
    const B = Math.sin(phi[p]) + 6.1;
    out[p] = 1 + (0.785 * A * B + 4.02) / (A * B) * (Math.sin(phi[p]) - 1);
  }
  return out;
}

// ---- minimal SVG line-chart helper (axes fixed, y-range fixed) ----
const factorTex = { fw: 'f_w', m: 'M', g: 'g' };

function computeYLim() {
  let lo = Infinity, hi = -Infinity;
  const flatMin = (arr) => { for (const v of arr) { if (v < lo) lo = v; if (v > hi) hi = v; } };
  for (const plane of y_interp) for (const row of plane) for (const curve of row) flatMin(curve);
  // also account for every combination of analytic factors across the grid corners
  for (let i = 0; i < ac_grid.length; i++) {
    const kee = kee_norm[i];
    for (let j = 0; j < at_grid.length; j++) {
      for (let k = 0; k < cb_grid.length; k++) {
        const fw = fwFactor(ac_grid[i], at_grid[j], cb_grid[k]);
        const m = mFactor(ac_grid[i], at_grid[j], cb_grid[k]);
        const g = gFactor(ac_grid[i], at_grid[j], cb_grid[k], phi_grid);
        for (const useFw of [false, true]) for (const useM of [false, true]) for (const useG of [false, true]) {
          for (let p = 0; p < N_PHI; p++) {
            let v = kee[p];
            if (useFw) v *= fw;
            if (useM) v *= m;
            if (useG) v *= g[p];
            if (v < lo) lo = v; if (v > hi) hi = v;
          }
        }
      }
    }
  }
  const pad = 0.05 * (hi - lo);
  return [lo - pad, hi + pad];
}
const YLIM = computeYLim();

function svgPath(xs, ys, xScale, yScale) {
  return xs.map((x, i) => `${i === 0 ? 'M' : 'L'}${xScale(x).toFixed(2)},${yScale(ys[i]).toFixed(2)}`).join(' ');
}

const plotSvg = document.getElementById('plot-svg');
const plotW = 480, plotH = 340, margin = { l: 58, r: 16, t: 12, b: 46 };
const plotInnerW = plotW - margin.l - margin.r, plotInnerH = plotH - margin.t - margin.b;
function xScalePlot(phi) { return margin.l + (phi / Math.PI) * plotInnerW; }
function yScalePlot(y) { return margin.t + (1 - (y - YLIM[0]) / (YLIM[1] - YLIM[0])) * plotInnerH; }

function ns(tag) { return document.createElementNS('http://www.w3.org/2000/svg', tag); }

// Lightweight "math mode": italic base symbol + upright subscript, e.g. K_I -> K｟italic｠ with
// a small upright "I" subscript. mathHTML() builds this as HTML (for the plain-text title div),
// appendMathTspans() builds the equivalent as SVG <tspan> children (for axis labels).
function mathHTML(symbol) {
  const [base, sub] = symbol.split('_');
  let html = `<i>${base}</i>`;
  if (sub !== undefined) html += `<sub>${sub}</sub>`;
  return html;
}
function appendMathTspans(textEl, symbol) {
  const [base, sub] = symbol.split('_');
  const baseT = ns('tspan');
  baseT.textContent = base;
  textEl.appendChild(baseT);
  if (sub !== undefined) {
    const subT = ns('tspan');
    subT.textContent = sub;
    subT.setAttribute('baseline-shift', 'sub');
    subT.setAttribute('font-size', '70%');
    subT.setAttribute('font-style', 'normal');
    textEl.appendChild(subT);
  }
}

function drawAxes(svg, xScale, yScale, innerW, innerH, mL, mT) {
  const xAxis = ns('line');
  xAxis.setAttribute('x1', mL); xAxis.setAttribute('x2', mL + innerW);
  xAxis.setAttribute('y1', mT + innerH); xAxis.setAttribute('y2', mT + innerH);
  xAxis.setAttribute('stroke', 'currentColor'); xAxis.setAttribute('stroke-opacity', '0.4');
  svg.appendChild(xAxis);
  const yAxis = ns('line');
  yAxis.setAttribute('x1', mL); yAxis.setAttribute('x2', mL);
  yAxis.setAttribute('y1', mT); yAxis.setAttribute('y2', mT + innerH);
  yAxis.setAttribute('stroke', 'currentColor'); yAxis.setAttribute('stroke-opacity', '0.4');
  svg.appendChild(yAxis);

  const xTicks = [
    [0, '0'], [Math.PI / 4, '\u03C0/4'], [Math.PI / 2, '\u03C0/2'],
    [3 * Math.PI / 4, '3\u03C0/4'], [Math.PI, '\u03C0'],
  ];
  for (const [val, label] of xTicks) {
    const x = xScale(val);
    const tick = ns('line');
    tick.setAttribute('x1', x); tick.setAttribute('x2', x);
    tick.setAttribute('y1', mT + innerH); tick.setAttribute('y2', mT + innerH + 5);
    tick.setAttribute('stroke', 'currentColor'); tick.setAttribute('stroke-opacity', '0.4');
    svg.appendChild(tick);
    const text = ns('text');
    text.setAttribute('x', x); text.setAttribute('y', mT + innerH + 18);
    text.setAttribute('text-anchor', 'middle'); text.setAttribute('font-size', '11'); text.setAttribute('fill', 'currentColor');
    text.textContent = label;
    svg.appendChild(text);
  }

  const N_Y_TICKS = 5;
  for (let i = 0; i < N_Y_TICKS; i++) {
    const val = YLIM[0] + (YLIM[1] - YLIM[0]) * i / (N_Y_TICKS - 1);
    const y = yScale(val);
    const tick = ns('line');
    tick.setAttribute('x1', mL - 5); tick.setAttribute('x2', mL);
    tick.setAttribute('y1', y); tick.setAttribute('y2', y);
    tick.setAttribute('stroke', 'currentColor'); tick.setAttribute('stroke-opacity', '0.4');
    svg.appendChild(tick);
    const text = ns('text');
    text.setAttribute('x', mL - 8); text.setAttribute('y', y + 4);
    text.setAttribute('text-anchor', 'end'); text.setAttribute('font-size', '11'); text.setAttribute('fill', 'currentColor');
    text.textContent = val.toFixed(2);
    svg.appendChild(text);
  }

  const xlabel = ns('text');
  xlabel.setAttribute('x', mL + innerW / 2); xlabel.setAttribute('y', mT + innerH + 34);
  xlabel.setAttribute('text-anchor', 'middle'); xlabel.setAttribute('font-size', '13'); xlabel.setAttribute('fill', 'currentColor');
  xlabel.setAttribute('font-style', 'italic');
  xlabel.textContent = '\u03C6';
  svg.appendChild(xlabel);

  const ylabel = ns('text');
  ylabel.setAttribute('x', 14); ylabel.setAttribute('y', mT + innerH / 2);
  ylabel.setAttribute('text-anchor', 'middle'); ylabel.setAttribute('font-size', '13'); ylabel.setAttribute('fill', 'currentColor');
  ylabel.setAttribute('font-style', 'italic');
  ylabel.setAttribute('transform', `rotate(-90 14 ${mT + innerH / 2})`);
  appendMathTspans(ylabel, 'K_I');
  svg.appendChild(ylabel);
}

function redrawPlot() {
  const ac = parseFloat(sAc.value), at = parseFloat(sAt.value), cb = cbValue();
  const dataCurve = lookupYInterp(ac, at, cb);
  const kee = lookupKeeNorm(ac);
  const fw = fwFactor(ac, at, cb), m = mFactor(ac, at, cb), g = gFactor(ac, at, cb, phi_grid);
  const on = { fw: toggles.fw, m: toggles.m, g: toggles.g };
  const modelCurve = phi_grid.map((_, p) => {
    let v = kee[p];
    if (on.fw) v *= fw;
    if (on.m) v *= m;
    if (on.g) v *= g[p];
    return v;
  });

  while (plotSvg.firstChild) plotSvg.removeChild(plotSvg.firstChild);
  drawAxes(plotSvg, xScalePlot, yScalePlot, plotInnerW, plotInnerH, margin.l, margin.t);

  const dataPath = ns('path');
  dataPath.setAttribute('d', svgPath(phi_grid, dataCurve, xScalePlot, yScalePlot));
  dataPath.setAttribute('fill', 'none'); dataPath.setAttribute('stroke', 'var(--data-color)'); dataPath.setAttribute('stroke-width', '2');
  plotSvg.appendChild(dataPath);

  const modelPath = ns('path');
  modelPath.setAttribute('d', svgPath(phi_grid, modelCurve, xScalePlot, yScalePlot));
  modelPath.setAttribute('fill', 'none'); modelPath.setAttribute('stroke', 'var(--model-color)'); modelPath.setAttribute('stroke-width', '2');
  plotSvg.appendChild(modelPath);

  const included = ['fw', 'm', 'g'].filter((f) => on[f]);
  const rhsParts = ['K_EE', ...included.map((f) => factorTex[f])];
  document.getElementById('plot-title').innerHTML =
    mathHTML('K_I') + ' = ' + rhsParts.map(mathHTML).join(' \u00d7 ');
}

// ---- crack schematic (c held fixed at 1, mirrors the notebook's _draw_crack_schematic) ----
const schemSvg = document.getElementById('schem-svg');
const schemW = 480, schemH = 260;

function redrawSchematic() {
  const ac = parseFloat(sAc.value), at = parseFloat(sAt.value), cb = cbValue();
  const c = 1.0, a = ac * c, t = a / at, b = c / cb;
  const ref = Math.max(a, c);
  const cap = Math.max(3 * ref, 1.0);
  const halfWidth = Math.min(b, cap);
  const depth = Math.min(t, cap);
  const widthTruncated = b > halfWidth;
  const depthTruncated = t > depth;

  while (schemSvg.firstChild) schemSvg.removeChild(schemSvg.firstChild);

  const padFrac = 1.15;
  const xExtent = halfWidth * padFrac;
  const yExtent = depth * 1.3;
  const scale = Math.min((schemW - 20) / (2 * xExtent), (schemH - 30) / (yExtent + depth * 0.35));
  const cx = schemW / 2, cy = 40;
  const X = (x) => cx + x * scale;
  const Y = (y) => cy - y * scale; // y is negative going into the plate; flip so "down" on screen = into plate

  function line(x1, y1, x2, y2, dashed) {
    const el = ns('line');
    el.setAttribute('x1', X(x1)); el.setAttribute('y1', Y(y1));
    el.setAttribute('x2', X(x2)); el.setAttribute('y2', Y(y2));
    el.setAttribute('stroke', 'currentColor'); el.setAttribute('stroke-width', '1.5');
    if (dashed) el.setAttribute('stroke-dasharray', '6,4');
    schemSvg.appendChild(el);
  }

  const left = -halfWidth, right = halfWidth, top = 0, bottom = -depth;
  line(left, top, right, top, false);                       // free surface: always solid
  line(left, bottom, right, bottom, depthTruncated);         // back face
  line(left, top, left, bottom, widthTruncated);             // left edge
  line(right, top, right, bottom, widthTruncated);           // right edge

  const gOn = toggles.g;
  const nTheta = 60;
  const crackPts = [];
  for (let i = 0; i <= nTheta; i++) {
    const theta = Math.PI * i / nTheta;
    crackPts.push([c * Math.cos(theta), -a * Math.sin(theta)]);
  }
  const fillPath = ns('path');
  fillPath.setAttribute('d', 'M' + crackPts.map(([x, y]) => `${X(x).toFixed(2)},${Y(y).toFixed(2)}`).join(' L') + ' Z');
  fillPath.setAttribute('fill', 'crimson'); fillPath.setAttribute('fill-opacity', '0.25'); fillPath.setAttribute('stroke', 'none');
  schemSvg.appendChild(fillPath);

  const crackPath = ns('path');
  crackPath.setAttribute('d', 'M' + crackPts.map(([x, y]) => `${X(x).toFixed(2)},${Y(y).toFixed(2)}`).join(' L'));
  crackPath.setAttribute('fill', 'none'); crackPath.setAttribute('stroke', 'crimson');
  crackPath.setAttribute('stroke-width', gOn ? '3.5' : '2');
  schemSvg.appendChild(crackPath);

  const mouth = ns('line');
  mouth.setAttribute('x1', X(-c)); mouth.setAttribute('y1', Y(0));
  mouth.setAttribute('x2', X(c)); mouth.setAttribute('y2', Y(0));
  mouth.setAttribute('stroke', 'crimson'); mouth.setAttribute('stroke-width', '2');
  schemSvg.appendChild(mouth);

  if (!gOn) {
    const dot = ns('circle');
    dot.setAttribute('cx', X(0)); dot.setAttribute('cy', Y(-a)); dot.setAttribute('r', '4');
    dot.setAttribute('fill', 'crimson');
    schemSvg.appendChild(dot);
  }
}

function redrawAll() { redrawPlot(); redrawSchematic(); }

// ---- wire up controls ----
// c/b only ever takes these four values (a fixed set of design points we care about),
// rather than dragging continuously across the RBF interpolation grid like a/c and a/t.
const CB_STEPS = [0.001, 0.2, 0.3, 0.4];

const sliderCfg = {
  ac: { el: 's-ac', out: 'o-ac', grid: ac_grid },
  at: { el: 's-at', out: 'o-at', grid: at_grid },
};
function setupSlider(key) {
  const cfg = sliderCfg[key];
  const input = document.getElementById(cfg.el);
  const out = document.getElementById(cfg.out);
  const grid = cfg.grid;
  input.min = grid[0]; input.max = grid[grid.length - 1];
  input.step = (grid[grid.length - 1] - grid[0]) / 200;
  input.value = grid[0];
  out.textContent = Number(input.value).toFixed(3);
  input.addEventListener('input', () => {
    out.textContent = parseFloat(input.value).toFixed(3);
    redrawAll();
  });
  return input;
}
function setupCbSlider() {
  const input = document.getElementById('s-cb');
  const out = document.getElementById('o-cb');
  input.min = 0; input.max = CB_STEPS.length - 1; input.step = 1;
  input.value = 0;
  out.textContent = CB_STEPS[0].toFixed(3);
  input.addEventListener('input', () => {
    out.textContent = CB_STEPS[parseInt(input.value, 10)].toFixed(3);
    redrawAll();
  });
  return input;
}
const sAc = setupSlider('ac'), sAt = setupSlider('at'), sCb = setupCbSlider();
function cbValue() { return CB_STEPS[parseInt(sCb.value, 10)]; }

const toggles = { fw: false, m: false, g: false };
document.querySelectorAll('.toggle-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const f = btn.dataset.factor;
    toggles[f] = !toggles[f];
    btn.dataset.on = String(toggles[f]);
    redrawAll();
  });
});

redrawAll();
</script>
</body>
</html>
"""


def main():
    tables = build_tables()
    data_json = json.dumps(tables, separators=(',', ':'))
    html = HTML_TEMPLATE.replace('__DATA_JSON__', data_json)
    with open(OUT_HTML, 'w') as f:
        f.write(html)
    size_mb = len(html) / 1e6
    print(f'wrote {OUT_HTML} ({size_mb:.2f} MB)')


if __name__ == '__main__':
    main()
