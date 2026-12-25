"""Builds a self-contained NASA JPL-style interactive Asteroid Tracker dashboard."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

BG_DARK = "#05070d"
PANEL_BG = "#0a0f1c"
PANEL_ALT = "#0d1424"
BORDER = "#1a253d"
TEXT_MAIN = "#e8eef7"
TEXT_MUTED = "#7f92b0"
COLOR_SAFE = "#4db8ff"
COLOR_AMBER = "#f59e0b"
COLOR_HAZARD = "#ff4d6a"
COLOR_RANGE = "#334d75"

PHA_DISTANCE_LD = 19.5  # ~0.05 AU (7,480,000 km)
PHA_DIAMETER_M = 140.0  # NASA PHA minimum size threshold


def build_dashboard(
    df: pd.DataFrame,
    metrics: dict[str, Any],
    output_path: Path,
) -> Path:
    """Render a self-contained mission-control interactive HTML dashboard."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    scatter_fig = _make_risk_scatter(df)
    largest_fig = _make_largest_range_chart(df)
    closest_fig = _make_closest_bar(df)
    timeline_fig = _make_daily_timeline(df)
    velocity_fig = _make_velocity_hist(df)

    plot_cfg = {
        "responsive": True,
        "displaylogo": False,
        "displayModeBar": "hover",
        "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
    }

    scatter_html = pio.to_html(
        scatter_fig,
        full_html=False,
        include_plotlyjs=True,
        config=plot_cfg,
    )
    largest_html = pio.to_html(
        largest_fig, full_html=False, include_plotlyjs=False, config=plot_cfg
    )
    closest_html = pio.to_html(
        closest_fig, full_html=False, include_plotlyjs=False, config=plot_cfg
    )
    timeline_html = pio.to_html(
        timeline_fig, full_html=False, include_plotlyjs=False, config=plot_cfg
    )
    velocity_html = pio.to_html(
        velocity_fig, full_html=False, include_plotlyjs=False, config=plot_cfg
    )

    records_json = json.dumps(df.to_dict(orient="records")).replace("</", "<\\/")
    date_start = metrics["date_range"]["start"] or "N/A"
    date_end = metrics["date_range"]["end"] or "N/A"
    source_badge = (
        "LIVE &bull; NASA NeoWs FEED"
        if metrics["data_source"] == "live_api"
        else "CACHED SNAPSHOT &bull; NASA NeoWs"
    )
    source_dot_class = "dot-live" if metrics["data_source"] == "live_api" else "dot-cache"

    closest = metrics.get("closest_approach") or {}
    largest = metrics.get("largest_asteroid") or {}
    fastest = metrics.get("fastest_asteroid") or {}

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NASA CNEOS-Style Asteroid Tracker</title>
  <style>
    :root {{
      --bg: {BG_DARK};
      --panel: {PANEL_BG};
      --panel-alt: {PANEL_ALT};
      --border: {BORDER};
      --text: {TEXT_MAIN};
      --muted: {TEXT_MUTED};
      --safe: {COLOR_SAFE};
      --amber: {COLOR_AMBER};
      --hazard: {COLOR_HAZARD};
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 20px 24px 36px;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background:
        radial-gradient(circle at 20% 0%, rgba(28, 63, 118, 0.18), transparent 45%),
        radial-gradient(circle at 85% 15%, rgba(160, 42, 68, 0.10), transparent 38%),
        var(--bg);
      color: var(--text);
      line-height: 1.45;
      min-height: 100vh;
    }}
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-variant-numeric: tabular-nums;
    }}
    .container {{ max-width: 1400px; margin: 0 auto; }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 18px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--border);
    }}
    .title-block h1 {{
      margin: 0;
      font-size: 1.45rem;
      font-weight: 600;
      letter-spacing: 0.01em;
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .nasa-tag {{
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.14em;
      padding: 3px 7px;
      border-radius: 4px;
      background: #0b3d91;
      color: #fff;
      text-transform: uppercase;
    }}
    .subtitle {{
      color: var(--muted);
      font-size: 0.84rem;
      margin-top: 4px;
    }}
    .status-pill {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 0.72rem;
      font-weight: 600;
      letter-spacing: 0.08em;
      background: var(--panel);
      border: 1px solid var(--border);
      color: var(--text);
    }}
    .dot-live, .dot-cache {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
    }}
    .dot-live {{ background: #22c55e; box-shadow: 0 0 8px #22c55e; }}
    .dot-cache {{ background: var(--amber); box-shadow: 0 0 8px var(--amber); }}

    .kpis {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .panel {{
      background: linear-gradient(180deg, rgba(13, 20, 36, 0.92), rgba(8, 12, 22, 0.96));
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
    }}
    .kpi {{
      padding: 14px 16px;
      position: relative;
      overflow: hidden;
    }}
    .kpi::before {{
      content: "";
      position: absolute;
      left: 0;
      top: 0;
      bottom: 0;
      width: 3px;
      background: var(--safe);
      opacity: 0.65;
    }}
    .kpi.kpi-haz::before {{ background: var(--hazard); opacity: 0.9; }}
    .kpi.kpi-amber::before {{ background: var(--amber); opacity: 0.8; }}
    .kpi-label {{
      font-size: 0.69rem;
      text-transform: uppercase;
      letter-spacing: 0.09em;
      color: var(--muted);
      margin-bottom: 6px;
    }}
    .kpi-value {{
      font-size: 1.55rem;
      font-weight: 700;
      letter-spacing: -0.02em;
      margin-bottom: 3px;
    }}
    .kpi-value.hazard {{ color: var(--hazard); }}
    .kpi-value.safe {{ color: var(--safe); }}
    .kpi-sub {{ font-size: 0.78rem; color: var(--muted); }}

    /* Hero Orbital Radar + Inspector */
    .hero-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.85fr) minmax(300px, 1fr);
      gap: 14px;
      margin-bottom: 14px;
    }}
    .panel-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .panel-title {{
      font-size: 0.88rem;
      font-weight: 600;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      color: #d6e2f2;
    }}
    .panel-note {{
      font-size: 0.76rem;
      color: var(--muted);
      margin-top: 2px;
    }}
    .radar-controls {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }}
    .btn {{
      background: #0f1729;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 5px 10px;
      font-size: 0.75rem;
      font-weight: 500;
      cursor: pointer;
    }}
    .btn:hover {{ border-color: #344a75; background: #14203a; }}
    .btn.active {{
      border-color: rgba(77, 184, 255, 0.55);
      background: rgba(77, 184, 255, 0.14);
      color: #9be0ff;
    }}
    .radar-wrap {{
      position: relative;
      width: 100%;
      height: 460px;
      border-radius: 8px;
      border: 1px solid #141d31;
      background: radial-gradient(circle at center, #091224 0%, #04060b 75%);
      overflow: hidden;
    }}
    #orbit-canvas {{
      width: 100%;
      height: 100%;
      display: block;
      cursor: crosshair;
    }}
    .radar-legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      margin-top: 10px;
      font-size: 0.74rem;
      color: var(--muted);
    }}
    .legend-item {{ display: inline-flex; align-items: center; gap: 6px; }}
    .swatch {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
    .swatch-line {{ width: 14px; height: 0; border-top: 1.5px dashed var(--hazard); display: inline-block; }}
    .tooltip {{
      position: absolute;
      pointer-events: none;
      display: none;
      min-width: 190px;
      padding: 9px 11px;
      border-radius: 7px;
      background: rgba(7, 11, 20, 0.96);
      border: 1px solid #2b3c61;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55);
      font-size: 0.76rem;
      z-index: 5;
    }}
    .tooltip strong {{ display: block; margin-bottom: 3px; font-size: 0.82rem; }}

    /* Inspector Sidebar */
    .inspector {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .inspector-name {{
      font-size: 1.25rem;
      font-weight: 700;
      margin: 0 0 2px;
    }}
    .inspector-meta {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }}
    .stat-box {{
      background: #070b14;
      border: 1px solid #162036;
      border-radius: 7px;
      padding: 9px 10px;
    }}
    .stat-box .lbl {{
      font-size: 0.67rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--muted);
      margin-bottom: 2px;
    }}
    .stat-box .val {{ font-size: 0.92rem; font-weight: 600; }}
    .scale-bar-box {{
      background: #070b14;
      border: 1px solid #162036;
      border-radius: 7px;
      padding: 10px 12px;
    }}
    .scale-track {{
      position: relative;
      height: 8px;
      border-radius: 999px;
      background: #141f35;
      margin: 10px 0 6px;
      overflow: hidden;
    }}
    .scale-fill {{
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, var(--safe), #2563eb);
    }}
    .scale-fill.haz {{ background: linear-gradient(90deg, var(--amber), var(--hazard)); }}
    .comp-text {{ font-size: 0.78rem; color: #c5d3e8; }}
    .jpl-btn {{
      display: inline-flex;
      justify-content: center;
      align-items: center;
      gap: 6px;
      margin-top: auto;
      padding: 9px 12px;
      border-radius: 7px;
      background: rgba(77, 184, 255, 0.12);
      border: 1px solid rgba(77, 184, 255, 0.35);
      color: #8fd6ff;
      font-size: 0.82rem;
      font-weight: 600;
      text-decoration: none;
    }}
    .jpl-btn:hover {{ background: rgba(77, 184, 255, 0.22); }}

    .grid-2 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(520px, 1fr));
      gap: 14px;
      margin-bottom: 14px;
    }}
    .full-width {{ margin-bottom: 14px; }}
    .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      margin-bottom: 12px;
    }}
    input[type="text"], select {{
      background: #070b14;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 7px 11px;
      font-size: 0.84rem;
    }}
    label.toggle {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 0.82rem;
      color: var(--muted);
      cursor: pointer;
    }}
    .table-wrap {{
      overflow-x: auto;
      max-height: 440px;
      border-radius: 8px;
      border: 1px solid var(--border);
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
    th, td {{
      padding: 9px 12px;
      text-align: left;
      border-bottom: 1px solid #141e33;
      white-space: nowrap;
    }}
    th {{
      position: sticky;
      top: 0;
      background: #0e1628;
      color: var(--muted);
      font-size: 0.72rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      font-weight: 600;
    }}
    tbody tr {{ cursor: pointer; }}
    tbody tr:hover td {{ background: rgba(77, 184, 255, 0.06); }}
    tbody tr.selected td {{ background: rgba(77, 184, 255, 0.12); }}
    .pill {{
      display: inline-block;
      padding: 2px 7px;
      border-radius: 4px;
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.05em;
    }}
    .pill-yes {{
      background: rgba(255, 77, 106, 0.16);
      color: var(--hazard);
      border: 1px solid rgba(255, 77, 106, 0.35);
    }}
    .pill-no {{
      background: rgba(77, 184, 255, 0.12);
      color: var(--safe);
      border: 1px solid rgba(77, 184, 255, 0.25);
    }}
    a.tbl-link {{ color: var(--safe); text-decoration: none; }}
    a.tbl-link:hover {{ text-decoration: underline; }}

    @media (max-width: 980px) {{
      .hero-grid {{ grid-template-columns: 1fr; }}
      .grid-2 {{ grid-template-columns: 1fr; }}
      .radar-wrap {{ height: 360px; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="title-block">
        <h1><span class="nasa-tag">NASA</span> Near-Earth Object Close-Approach Tracker</h1>
        <div class="subtitle mono">WINDOW {escape(str(date_start))} &rarr; {escape(str(date_end))} UTC &nbsp;|&nbsp; SOURCE: api.nasa.gov/neo/rest/v1/feed</div>
      </div>
      <div class="status-pill mono"><span class="{source_dot_class}"></span>{source_badge}</div>
    </header>

    <section class="kpis">
      <div class="panel kpi">
        <div class="kpi-label">Objects Tracked</div>
        <div class="kpi-value safe mono">{metrics["total_asteroids"]}</div>
        <div class="kpi-sub mono">Median size: {metrics.get("median_diameter_m", 0):,.1f} m</div>
      </div>
      <div class="panel kpi kpi-haz">
        <div class="kpi-label">Potentially Hazardous</div>
        <div class="kpi-value hazard mono">{metrics["hazardous_count"]}</div>
        <div class="kpi-sub mono">{metrics["hazardous_ratio_pct"]}% (&le;19.5 LD &amp; &ge;140 m)</div>
      </div>
      <div class="panel kpi kpi-haz">
        <div class="kpi-label">Closest Approach</div>
        <div class="kpi-value mono">{closest.get("miss_distance_lunar", 0):.2f} LD</div>
        <div class="kpi-sub mono">{escape(str(closest.get("name", "N/A")))} &bull; {closest.get("miss_distance_km", 0):,.0f} km</div>
      </div>
      <div class="panel kpi kpi-amber">
        <div class="kpi-label">Largest Estimated</div>
        <div class="kpi-value mono">{largest.get("avg_diameter_m", 0):,.0f} m</div>
        <div class="kpi-sub mono">{escape(str(largest.get("name", "N/A")))} (max {largest.get("max_diameter_m", 0):,.0f} m)</div>
      </div>
      <div class="panel kpi">
        <div class="kpi-label">Peak Relative Speed</div>
        <div class="kpi-value mono">{fastest.get("relative_velocity_km_s", 0):.2f} km/s</div>
        <div class="kpi-sub mono">{escape(str(fastest.get("name", "N/A")))} &bull; {fastest.get("relative_velocity_km_h", 0):,.0f} km/h</div>
      </div>
    </section>

    <section class="hero-grid">
      <div class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">Earth-Centered Proximity Radar</div>
            <div class="panel-note">Angular position spread for clarity &bull; radial distance reflects actual NASA miss distance (LD). Click any object to inspect.</div>
          </div>
          <div class="radar-controls">
            <button class="btn active" id="btn-scale-log">Log Scale</button>
            <button class="btn" id="btn-scale-lin">Linear</button>
            <button class="btn active" id="btn-play">Pause</button>
          </div>
        </div>
        <div class="radar-wrap">
          <canvas id="orbit-canvas"></canvas>
          <div class="tooltip" id="radar-tooltip"></div>
        </div>
        <div class="radar-legend mono">
          <span class="legend-item"><span class="swatch" style="background:#38bdf8;box-shadow:0 0 6px #38bdf8"></span>Earth / Non-Hazardous</span>
          <span class="legend-item"><span class="swatch" style="background:#ff4d6a;box-shadow:0 0 6px #ff4d6a"></span>Potentially Hazardous</span>
          <span class="legend-item"><span class="swatch" style="background:#cbd5e1"></span>Moon Orbit (1.0 LD)</span>
          <span class="legend-item"><span class="swatch-line"></span>PHA Zone (19.5 LD / 0.05 AU)</span>
        </div>
      </div>

      <aside class="panel inspector">
        <div class="panel-head" style="margin-bottom:4px">
          <div class="panel-title">Object Telemetry</div>
          <span class="pill pill-yes" id="insp-badge">PHA</span>
        </div>
        <div>
          <h2 class="inspector-name mono" id="insp-name">—</h2>
          <div class="panel-note mono" id="insp-date">Close approach: —</div>
        </div>
        <div class="inspector-meta">
          <div class="stat-box">
            <div class="lbl">Miss Distance</div>
            <div class="val mono" id="insp-ld">—</div>
            <div class="panel-note mono" id="insp-km">—</div>
          </div>
          <div class="stat-box">
            <div class="lbl">Relative Speed</div>
            <div class="val mono" id="insp-vel">—</div>
            <div class="panel-note mono" id="insp-velh">—</div>
          </div>
          <div class="stat-box">
            <div class="lbl">Est. Diameter</div>
            <div class="val mono" id="insp-diam">—</div>
            <div class="panel-note mono" id="insp-diam-range">—</div>
          </div>
          <div class="stat-box">
            <div class="lbl">Abs. Magnitude H</div>
            <div class="val mono" id="insp-mag">—</div>
            <div class="panel-note mono" id="insp-sentry">—</div>
          </div>
        </div>
        <div class="scale-bar-box">
          <div class="lbl" style="font-size:0.67rem;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted)">Diameter Uncertainty Range (relative to 2.7 km)</div>
          <div class="scale-track"><div class="scale-fill" id="insp-bar" style="width:20%"></div></div>
          <div class="comp-text" id="insp-comp">—</div>
        </div>
        <a class="jpl-btn" id="insp-jpl" href="#" target="_blank" rel="noopener">Open in NASA JPL Small-Body Database &rarr;</a>
      </aside>
    </section>

    <div class="panel full-width">
      {scatter_html}
    </div>

    <div class="grid-2">
      <div class="panel">{largest_html}</div>
      <div class="panel">{closest_html}</div>
    </div>

    <div class="grid-2">
      <div class="panel">{timeline_html}</div>
      <div class="panel">{velocity_html}</div>
    </div>

    <section class="panel">
      <div class="controls">
        <strong class="panel-title">Tracked Objects Catalog (<span id="row-count" class="mono">{len(df)}</span>)</strong>
        <input type="text" id="search-input" placeholder="Filter by designation..." />
        <select id="sort-select">
          <option value="miss_distance_km:asc">Sort: Closest First</option>
          <option value="estimated_diameter_avg_m:desc">Sort: Largest First</option>
          <option value="relative_velocity_km_s:desc">Sort: Fastest First</option>
          <option value="close_approach_date:asc">Sort: Approach Date</option>
        </select>
        <label class="toggle">
          <input type="checkbox" id="hazard-only" /> Potentially hazardous only
        </label>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Designation</th>
              <th>Approach Date</th>
              <th>Est. Diameter (m)</th>
              <th>Miss Dist (LD)</th>
              <th>Miss Dist (km)</th>
              <th>Speed (km/s)</th>
              <th>Status</th>
              <th>JPL</th>
            </tr>
          </thead>
          <tbody id="neo-tbody"></tbody>
        </table>
      </div>
    </section>
  </div>

  <script>
    const NEO_DATA = {records_json};
    const PHA_LD = {PHA_DISTANCE_LD};

    // --- Inspector helper ---
    function sizeComparison(avgM) {{
      if (avgM < 15) return "Comparable to a city bus (~12 m).";
      if (avgM < 40) return "Comparable to a Boeing 737 (~30 m).";
      if (avgM < 110) return "Comparable to a football pitch (~100 m).";
      if (avgM < 320) return "Comparable to the Eiffel Tower (~300 m).";
      if (avgM < 900) return "Larger than the Burj Khalifa (~828 m).";
      return "Mountain-scale object (> 1 km across).";
    }}

    let selectedId = null;
    function selectNeo(neo) {{
      if (!neo) return;
      selectedId = neo.id + "|" + neo.close_approach_date;
      document.getElementById("insp-name").textContent = neo.name;
      document.getElementById("insp-date").textContent = "Approach: " + (neo.close_approach_date_full || neo.close_approach_date) + " UTC";
      document.getElementById("insp-ld").textContent = Number(neo.miss_distance_lunar).toFixed(2) + " LD";
      document.getElementById("insp-km").textContent = Number(neo.miss_distance_km).toLocaleString(undefined, {{maximumFractionDigits: 0}}) + " km";
      document.getElementById("insp-vel").textContent = Number(neo.relative_velocity_km_s).toFixed(2) + " km/s";
      document.getElementById("insp-velh").textContent = Number(neo.relative_velocity_km_h).toLocaleString(undefined, {{maximumFractionDigits: 0}}) + " km/h";
      document.getElementById("insp-diam").textContent = Number(neo.estimated_diameter_avg_m).toLocaleString(undefined, {{maximumFractionDigits: 1}}) + " m";
      document.getElementById("insp-diam-range").textContent = Number(neo.estimated_diameter_min_m).toFixed(0) + "–" + Number(neo.estimated_diameter_max_m).toFixed(0) + " m";
      document.getElementById("insp-mag").textContent = neo.absolute_magnitude_h != null ? Number(neo.absolute_magnitude_h).toFixed(2) : "N/A";
      document.getElementById("insp-sentry").textContent = neo.is_sentry_object ? "Sentry listed" : "Not Sentry listed";

      const badge = document.getElementById("insp-badge");
      badge.textContent = neo.is_potentially_hazardous ? "HAZARDOUS (PHA)" : "NOMINAL";
      badge.className = "pill " + (neo.is_potentially_hazardous ? "pill-yes" : "pill-no");

      const bar = document.getElementById("insp-bar");
      const pct = Math.max(4, Math.min(100, (Number(neo.estimated_diameter_max_m) / 2700) * 100));
      bar.style.width = pct.toFixed(1) + "%";
      bar.className = "scale-fill" + (neo.is_potentially_hazardous ? " haz" : "");
      document.getElementById("insp-comp").textContent = sizeComparison(Number(neo.estimated_diameter_avg_m));

      const link = document.getElementById("insp-jpl");
      link.href = neo.nasa_jpl_url || "https://cneos.jpl.nasa.gov/";
      renderTableHighlight();
    }}

    // --- Interactive Earth-Centered Radar Canvas ---
    const canvas = document.getElementById("orbit-canvas");
    const ctx = canvas.getContext("2d");
    const tooltip = document.getElementById("radar-tooltip");

    let useLogScale = true;
    let isPlaying = true;
    let simTime = 0;
    let hoveredNeo = null;
    const maxLD = Math.max(200, ...NEO_DATA.map(d => Number(d.miss_distance_lunar) || 0));

    // Deterministic starfield + asteroid angular spread (golden angle)
    const stars = Array.from({{length: 130}}, (_, i) => ({{
      x: ((i * 9301 + 49297) % 233280) / 233280,
      y: ((i * 4231 + 17291) % 233280) / 233280,
      r: (i % 3 === 0) ? 1.2 : 0.65,
      a: 0.18 + ((i * 37) % 100) / 220,
    }}));

    const neoNodes = NEO_DATA
      .slice()
      .sort((a, b) => Number(a.miss_distance_lunar) - Number(b.miss_distance_lunar))
      .map((neo, idx) => {{
        const baseAngle = idx * 2.399963 + 0.4; // golden angle for even spacing
        const diam = Number(neo.estimated_diameter_avg_m) || 50;
        const speed = Number(neo.relative_velocity_km_s) || 10;
        return {{
          neo,
          baseAngle,
          ld: Number(neo.miss_distance_lunar) || 10,
          radiusPx: Math.max(3.6, Math.min(11.5, Math.sqrt(diam) * 0.24)),
          angularVel: (0.04 + speed * 0.008) / Math.max(1.8, Math.sqrt(Number(neo.miss_distance_lunar) || 10)),
          sx: 0,
          sy: 0,
        }};
      }});

    function distToPx(ld, maxR) {{
      if (useLogScale) {{
        return (Math.log10(1 + ld) / Math.log10(1 + maxLD)) * maxR;
      }}
      return (ld / maxLD) * maxR;
    }}

    function resizeCanvas() {{
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }}

    function drawRadar() {{
      const w = canvas.getBoundingClientRect().width;
      const h = canvas.getBoundingClientRect().height;
      const cx = w / 2;
      const cy = h / 2;
      const maxR = Math.min(w, h) * 0.44;

      ctx.clearRect(0, 0, w, h);

      // Stars
      for (const s of stars) {{
        ctx.fillStyle = `rgba(210, 225, 255, ${{s.a}})`;
        ctx.beginPath();
        ctx.arc(s.x * w, s.y * h, s.r, 0, Math.PI * 2);
        ctx.fill();
      }}

      // Distance rings
      const rings = useLogScale ? [1, 5, 19.5, 50, 100, 200] : [50, 100, 150, 200];
      ctx.font = "10px ui-monospace, SFMono-Regular, monospace";
      ctx.textAlign = "left";
      for (const ld of rings) {{
        const r = distToPx(ld, maxR);
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        if (ld === PHA_LD) {{
          ctx.setLineDash([5, 5]);
          ctx.strokeStyle = "rgba(255, 77, 106, 0.48)";
          ctx.lineWidth = 1.25;
        }} else if (ld === 1) {{
          ctx.setLineDash([2, 4]);
          ctx.strokeStyle = "rgba(203, 213, 225, 0.32)";
          ctx.lineWidth = 1;
        }} else {{
          ctx.setLineDash([]);
          ctx.strokeStyle = "rgba(100, 130, 180, 0.16)";
          ctx.lineWidth = 1;
        }}
        ctx.stroke();
        ctx.setLineDash([]);

        if (r > 18 && r < maxR + 10) {{
          ctx.fillStyle = ld === PHA_LD ? "rgba(255, 110, 135, 0.85)" : "rgba(130, 152, 186, 0.68)";
          const label = ld === 1 ? "1 LD (Moon)" : (ld === PHA_LD ? "19.5 LD PHA" : ld + " LD");
          ctx.fillText(label, cx + r * 0.707 + 4, cy - r * 0.707 + 3);
        }}
      }}

      // Subtle crosshairs
      ctx.strokeStyle = "rgba(100, 130, 180, 0.09)";
      ctx.beginPath();
      ctx.moveTo(cx - maxR, cy); ctx.lineTo(cx + maxR, cy);
      ctx.moveTo(cx, cy - maxR); ctx.lineTo(cx, cy + maxR);
      ctx.stroke();

      // Moon dot on 1 LD orbit
      const moonR = Math.max(12, distToPx(1, maxR));
      const moonAngle = -0.8 + simTime * 0.18;
      ctx.fillStyle = "#cbd5e1";
      ctx.beginPath();
      ctx.arc(cx + Math.cos(moonAngle) * moonR, cy + Math.sin(moonAngle) * moonR, 2.8, 0, Math.PI * 2);
      ctx.fill();

      // Earth at center with atmosphere halo
      const glow = ctx.createRadialGradient(cx, cy, 2, cx, cy, 22);
      glow.addColorStop(0, "rgba(56, 189, 248, 0.9)");
      glow.addColorStop(0.35, "rgba(37, 99, 235, 0.45)");
      glow.addColorStop(1, "rgba(37, 99, 235, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(cx, cy, 22, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#38bdf8";
      ctx.beginPath();
      ctx.arc(cx, cy, 6.2, 0, Math.PI * 2);
      ctx.fill();

      // NEO nodes + subtle velocity arc trails
      for (const node of neoNodes) {{
        const r = Math.max(16, distToPx(node.ld, maxR));
        const angle = node.baseAngle + simTime * node.angularVel;
        node.sx = cx + Math.cos(angle) * r;
        node.sy = cy + Math.sin(angle) * r;

        const isHaz = !!node.neo.is_potentially_hazardous;
        const isSel = selectedId === (node.neo.id + "|" + node.neo.close_approach_date);
        const isHov = hoveredNeo === node;
        const color = isHaz ? "#ff4d6a" : "#4db8ff";

        // Trail
        const trailSpan = Math.min(0.28, node.angularVel * 2.1);
        ctx.beginPath();
        ctx.arc(cx, cy, r, angle - trailSpan, angle);
        ctx.strokeStyle = isHaz ? "rgba(255, 77, 106, 0.42)" : "rgba(77, 184, 255, 0.25)";
        ctx.lineWidth = isSel || isHov ? 2.2 : 1.2;
        ctx.stroke();

        // Selection ring
        if (isSel || isHov) {{
          ctx.beginPath();
          ctx.arc(node.sx, node.sy, node.radiusPx + 5, 0, Math.PI * 2);
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1.4;
          ctx.stroke();
        }}

        // Asteroid body
        ctx.fillStyle = color;
        ctx.shadowColor = color;
        ctx.shadowBlur = isHaz ? 10 : 5;
        ctx.beginPath();
        ctx.arc(node.sx, node.sy, node.radiusPx, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;

        // Label key objects directly
        if (isHaz || isSel || isHov) {{
          ctx.fillStyle = isHaz ? "#ff9bad" : "#dbeafe";
          ctx.font = "10.5px ui-monospace, SFMono-Regular, monospace";
          ctx.fillText(node.neo.name, node.sx + node.radiusPx + 6, node.sy + 3);
        }}
      }}
    }}

    function animate() {{
      if (isPlaying) simTime += 0.016;
      drawRadar();
      requestAnimationFrame(animate);
    }}

    function findNodeAt(mx, my) {{
      let best = null;
      let bestDist = 18;
      for (const node of neoNodes) {{
        const d = Math.hypot(mx - node.sx, my - node.sy);
        if (d < Math.max(bestDist, node.radiusPx + 8)) {{
          best = node;
          bestDist = d;
        }}
      }}
      return best;
    }}

    canvas.addEventListener("mousemove", e => {{
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const hit = findNodeAt(mx, my);
      hoveredNeo = hit;
      if (hit) {{
        canvas.style.cursor = "pointer";
        const n = hit.neo;
        tooltip.style.display = "block";
        tooltip.style.left = Math.min(rect.width - 210, mx + 14) + "px";
        tooltip.style.top = Math.max(8, my - 12) + "px";
        tooltip.innerHTML = `
          <strong style="color:${{n.is_potentially_hazardous ? '#ff6b81' : '#7dd3fc'}}">${{n.name}}</strong>
          <div class="mono">${{Number(n.miss_distance_lunar).toFixed(2)}} LD &bull; ${{Number(n.estimated_diameter_avg_m).toFixed(0)}} m</div>
          <div class="mono" style="color:#94a3b8">${{Number(n.relative_velocity_km_s).toFixed(2)}} km/s &bull; ${{n.close_approach_date}}</div>
        `;
      }} else {{
        canvas.style.cursor = "crosshair";
        tooltip.style.display = "none";
      }}
    }});

    canvas.addEventListener("mouseleave", () => {{
      hoveredNeo = null;
      tooltip.style.display = "none";
    }});

    canvas.addEventListener("click", e => {{
      const rect = canvas.getBoundingClientRect();
      const hit = findNodeAt(e.clientX - rect.left, e.clientY - rect.top);
      if (hit) selectNeo(hit.neo);
    }});

    document.getElementById("btn-scale-log").addEventListener("click", () => {{
      useLogScale = true;
      document.getElementById("btn-scale-log").classList.add("active");
      document.getElementById("btn-scale-lin").classList.remove("active");
    }});
    document.getElementById("btn-scale-lin").addEventListener("click", () => {{
      useLogScale = false;
      document.getElementById("btn-scale-lin").classList.add("active");
      document.getElementById("btn-scale-log").classList.remove("active");
    }});
    document.getElementById("btn-play").addEventListener("click", e => {{
      isPlaying = !isPlaying;
      e.target.textContent = isPlaying ? "Pause" : "Play";
      e.target.classList.toggle("active", isPlaying);
    }});

    window.addEventListener("resize", resizeCanvas);

    // --- Sortable / Filterable Catalog Table ---
    const tbody = document.getElementById("neo-tbody");
    const rowCount = document.getElementById("row-count");
    const searchInput = document.getElementById("search-input");
    const sortSelect = document.getElementById("sort-select");
    const hazardOnly = document.getElementById("hazard-only");

    function renderTableHighlight() {{
      tbody.querySelectorAll("tr").forEach(tr => {{
        tr.classList.toggle("selected", tr.dataset.key === selectedId);
      }});
    }}

    function renderTable() {{
      const query = searchInput.value.trim().toLowerCase();
      const [key, dir] = sortSelect.value.split(":");
      const onlyHaz = hazardOnly.checked;

      const filtered = NEO_DATA
        .filter(r => (!onlyHaz || r.is_potentially_hazardous))
        .filter(r => (!query || String(r.name).toLowerCase().includes(query)));

      filtered.sort((a, b) => {{
        const av = a[key];
        const bv = b[key];
        if (typeof av === "string" || typeof bv === "string") {{
          return dir === "asc"
            ? String(av || "").localeCompare(String(bv || ""))
            : String(bv || "").localeCompare(String(av || ""));
        }}
        return dir === "asc" ? (av - bv) : (bv - av);
      }});

      rowCount.textContent = String(filtered.length);
      tbody.innerHTML = filtered.map(r => {{
        const rowKey = r.id + "|" + r.close_approach_date;
        return `
          <tr data-key="${{rowKey}}" class="${{rowKey === selectedId ? 'selected' : ''}}">
            <td class="mono">${{r.name}}</td>
            <td class="mono">${{r.close_approach_date}}</td>
            <td class="mono">${{Number(r.estimated_diameter_avg_m).toLocaleString(undefined, {{maximumFractionDigits: 1}})}}</td>
            <td class="mono">${{Number(r.miss_distance_lunar).toFixed(2)}}</td>
            <td class="mono">${{Number(r.miss_distance_km).toLocaleString(undefined, {{maximumFractionDigits: 0}})}}</td>
            <td class="mono">${{Number(r.relative_velocity_km_s).toFixed(2)}}</td>
            <td><span class="pill ${{r.is_potentially_hazardous ? 'pill-yes' : 'pill-no'}}">${{r.is_potentially_hazardous ? 'PHA' : 'NOMINAL'}}</span></td>
            <td>${{r.nasa_jpl_url ? `<a class="tbl-link" href="${{r.nasa_jpl_url}}" target="_blank" rel="noopener" onclick="event.stopPropagation()">JPL</a>` : '—'}}</td>
          </tr>
        `;
      }}).join("");

      tbody.querySelectorAll("tr").forEach((tr, idx) => {{
        tr.addEventListener("click", () => selectNeo(filtered[idx]));
      }});
    }}

    searchInput.addEventListener("input", renderTable);
    sortSelect.addEventListener("change", renderTable);
    hazardOnly.addEventListener("change", renderTable);

    // Initialize with closest approach selected
    const initialNeo = neoNodes.length ? neoNodes[0].neo : NEO_DATA[0];
    selectNeo(initialNeo);
    renderTable();
    resizeCanvas();
    animate();
  </script>
</body>
</html>
"""
    output_path.write_text(html, encoding="utf-8")
    return output_path


def _base_layout(title: str, height: int = 380) -> dict[str, Any]:
    return dict(
        title=dict(
            text=title,
            font=dict(color=TEXT_MAIN, size=13),
            x=0.01,
            xanchor="left",
            y=0.96,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#070c17",
        font=dict(color=TEXT_MUTED, size=11),
        height=height,
        margin=dict(l=64, r=24, t=58, b=48),
    )


def _make_risk_scatter(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()

    # Threshold reference lines
    fig.add_vline(
        x=PHA_DISTANCE_LD,
        line_dash="dash",
        line_color="rgba(255, 77, 106, 0.55)",
        annotation_text="19.5 LD (0.05 AU)",
        annotation_position="top right",
        annotation_font=dict(color="#ff8ea1", size=10),
    )
    fig.add_hline(
        y=PHA_DIAMETER_M,
        line_dash="dot",
        line_color="rgba(245, 158, 11, 0.5)",
        annotation_text="140 m PHA min size",
        annotation_position="bottom right",
        annotation_font=dict(color="#fbbf24", size=10),
    )

    for is_haz, label, color in [
        (False, "Nominal NEO", COLOR_SAFE),
        (True, "Potentially Hazardous (PHA)", COLOR_HAZARD),
    ]:
        sub = df[df["is_potentially_hazardous"] == is_haz]
        if sub.empty:
            continue
        # Balanced sqrt sizing so small objects remain readable and huge ones don't dominate
        sizes = (sub["relative_velocity_km_s"].clip(lower=4, upper=45) ** 0.5) * 4.2
        fig.add_trace(
            go.Scatter(
                x=sub["miss_distance_lunar"],
                y=sub["estimated_diameter_avg_m"],
                mode="markers",
                name=label,
                text=sub["name"],
                customdata=sub[
                    ["close_approach_date", "miss_distance_km", "relative_velocity_km_s"]
                ].values,
                marker=dict(
                    size=sizes,
                    color=color,
                    opacity=0.88,
                    line=dict(color="rgba(255,255,255,0.22)", width=1),
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Date: %{customdata[0]}<br>"
                    "Est. Diameter: %{y:,.1f} m<br>"
                    "Miss Distance: %{x:.2f} LD (%{customdata[1]:,.0f} km)<br>"
                    "Velocity: %{customdata[2]:.2f} km/s<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        **_base_layout(
            "SIZE VS. MISS DISTANCE  (marker size = relative velocity)",
            height=420,
        ),
        xaxis=dict(
            title="Miss Distance (Lunar Distances, 1 LD = 384,400 km)",
            gridcolor=BORDER,
            zeroline=False,
        ),
        yaxis=dict(
            title="Estimated Avg Diameter (log scale)",
            type="log",
            gridcolor=BORDER,
            tickvals=[5, 10, 25, 50, 100, 250, 500, 1000, 2500],
            ticktext=["5 m", "10 m", "25 m", "50 m", "100 m", "250 m", "500 m", "1 km", "2.5 km"],
            zeroline=False,
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=1.10,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    return fig


def _make_largest_range_chart(df: pd.DataFrame) -> go.Figure:
    """Dumbbell/range chart showing min–max estimated diameter uncertainty."""
    top = df.nlargest(12, "estimated_diameter_avg_m").sort_values("estimated_diameter_avg_m")
    fig = go.Figure()

    for _, row in top.iterrows():
        color = COLOR_HAZARD if row["is_potentially_hazardous"] else COLOR_SAFE
        fig.add_trace(
            go.Scatter(
                x=[row["estimated_diameter_min_m"], row["estimated_diameter_max_m"]],
                y=[row["name"], row["name"]],
                mode="lines",
                line=dict(color=COLOR_RANGE, width=3),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[row["estimated_diameter_avg_m"]],
                y=[row["name"]],
                mode="markers",
                marker=dict(color=color, size=9, line=dict(color="#05070d", width=1)),
                showlegend=False,
                customdata=[[row["estimated_diameter_min_m"], row["estimated_diameter_max_m"]]],
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Avg: %{x:,.0f} m<br>"
                    "Range: %{customdata[0]:,.0f} – %{customdata[1]:,.0f} m<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        **_base_layout("TOP 12 LARGEST NEOs  (min–max uncertainty)", height=390),
        xaxis=dict(title="Estimated Diameter (m)", gridcolor=BORDER, zeroline=False),
        yaxis=dict(automargin=True, gridcolor="rgba(26,37,61,0.35)"),
    )
    return fig


def _make_closest_bar(df: pd.DataFrame) -> go.Figure:
    top = df.nsmallest(12, "miss_distance_lunar").sort_values(
        "miss_distance_lunar", ascending=False
    )
    colors = [COLOR_HAZARD if h else COLOR_SAFE for h in top["is_potentially_hazardous"]]
    fig = go.Figure(
        go.Bar(
            x=top["miss_distance_lunar"],
            y=top["name"],
            orientation="h",
            marker=dict(color=colors, line=dict(color="rgba(255,255,255,0.1)", width=0.5)),
            customdata=top[["miss_distance_km", "close_approach_date"]].values,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Miss: %{x:.2f} LD (%{customdata[0]:,.0f} km)<br>"
                "Date: %{customdata[1]}<extra></extra>"
            ),
        )
    )
    fig.add_vline(
        x=PHA_DISTANCE_LD,
        line_dash="dash",
        line_color="rgba(255, 77, 106, 0.5)",
    )
    fig.update_layout(
        **_base_layout("TOP 12 CLOSEST APPROACHES", height=390),
        xaxis=dict(title="Miss Distance (Lunar Distances)", gridcolor=BORDER, zeroline=False),
        yaxis=dict(automargin=True, gridcolor="rgba(0,0,0,0)"),
    )
    return fig


def _make_daily_timeline(df: pd.DataFrame) -> go.Figure:
    grouped = (
        df.groupby(["close_approach_date", "is_potentially_hazardous"])
        .size()
        .unstack(fill_value=0)
        .sort_index()
    )
    dates = grouped.index.tolist()
    safe_counts = grouped[False].tolist() if False in grouped.columns else [0] * len(dates)
    haz_counts = grouped[True].tolist() if True in grouped.columns else [0] * len(dates)

    fig = go.Figure(
        [
            go.Bar(name="Nominal", x=dates, y=safe_counts, marker_color=COLOR_SAFE),
            go.Bar(name="PHA", x=dates, y=haz_counts, marker_color=COLOR_HAZARD),
        ]
    )
    fig.update_layout(
        **_base_layout("CLOSE APPROACHES BY DAY", height=340),
        barmode="stack",
        xaxis=dict(title="Date (UTC)", gridcolor=BORDER),
        yaxis=dict(title="Objects", gridcolor=BORDER),
        legend=dict(orientation="h", yanchor="top", y=1.12, xanchor="left", x=0),
    )
    return fig


def _make_velocity_hist(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Histogram(
            x=df["relative_velocity_km_s"],
            nbinsx=14,
            marker=dict(color=COLOR_AMBER, opacity=0.85, line=dict(color=BG_DARK, width=1)),
            hovertemplate="Velocity: %{x:.1f} km/s<br>Count: %{y}<extra></extra>",
        )
    )
    fig.update_layout(
        **_base_layout("RELATIVE VELOCITY DISTRIBUTION", height=340),
        xaxis=dict(title="Relative Velocity (km/s)", gridcolor=BORDER),
        yaxis=dict(title="Objects", gridcolor=BORDER),
    )
    return fig
