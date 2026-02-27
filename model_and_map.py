from __future__ import annotations

import html
import json
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Literal, Tuple

import folium
import pandas as pd
from folium.elements import Element
from folium.plugins import Fullscreen, MeasureControl, Search


# ---------------------------------------------------------------------
# Regions (approximate coordinates; demo-ready)
# ---------------------------------------------------------------------

REGIONS: Dict[str, Tuple[float, float]] = {
    "Potheri": (12.8230, 80.0440),
    "Guduvancheri": (12.8430, 80.0610),
    "Urapakkam": (12.8620, 80.0680),
    "Vandalur": (12.8926, 80.0800),
    "Perungattur": (12.9050, 80.0930),
    "Tambaram": (12.9249, 80.1000),
}

ROUTE_ORDER: List[str] = [
    "Potheri",
    "Guduvancheri",
    "Urapakkam",
    "Vandalur",
    "Perungattur",
    "Tambaram",
]

Weather = Literal["Clear", "Moderate Rain", "Heavy Rain", "Storm"]
YN = Literal["Yes", "No"]


# ---------------------------------------------------------------------
# Explainable "AI" (rule-based risk)
# ---------------------------------------------------------------------


def vibration_category(v: int) -> Literal["Low", "Medium", "High"]:
    if 1 <= v <= 3:
        return "Low"
    if 4 <= v <= 6:
        return "Medium"
    return "High"


@dataclass(frozen=True)
class RiskResult:
    score: int
    level: Literal["Low Risk", "Medium Risk", "High Risk"]
    color: Literal["green", "orange", "red"]
    icon: str
    vib_category: Literal["Low", "Medium", "High"]
    reasons: List[str]


def compute_risk(
    *,
    weather: Weather,
    road_construction: YN,
    disaster_condition: YN,
    signal_tampering: YN,
    vibration_intensity: int,
) -> RiskResult:
    # Weights tuned for demo impact; vibration is critical.
    weather_points: Dict[Weather, int] = {
        "Clear": 0,
        "Moderate Rain": 2,
        "Heavy Rain": 4,
        "Storm": 6,
    }

    score = 0
    reasons: List[str] = []

    wp = weather_points[weather]
    score += wp
    reasons.append(f"Weather: {weather} (+{wp})")

    if road_construction == "Yes":
        score += 3
        reasons.append("Road construction: Yes (+3)")
    else:
        reasons.append("Road construction: No (+0)")

    if disaster_condition == "Yes":
        score += 5
        reasons.append("Disaster condition: Yes (+5)")
    else:
        reasons.append("Disaster condition: No (+0)")

    if signal_tampering == "Yes":
        score += 4
        reasons.append("Signal tampering: Yes (+4)")
    else:
        reasons.append("Signal tampering: No (+0)")

    v = int(vibration_intensity)
    vib_pts = int(round(v * 1.3))  # strong base contribution
    score += vib_pts
    reasons.append(f"Vibration intensity: {v}/10 (+{vib_pts})")

    vc = vibration_category(v)
    if vc == "Medium":
        score += 2
        reasons.append("Vibration category: Medium (+2)")
    elif vc == "High":
        score += 7  # significant boost
        reasons.append("Vibration category: High (+7)")
    else:
        reasons.append("Vibration category: Low (+0)")

    # Classification thresholds
    if score >= 18:
        return RiskResult(
            score=score,
            level="High Risk",
            color="red",
            icon="exclamation-triangle",  # red warning
            vib_category=vc,
            reasons=reasons,
        )
    if score >= 10:
        return RiskResult(
            score=score,
            level="Medium Risk",
            color="orange",
            icon="exclamation-circle",  # distinct vs triangle
            vib_category=vc,
            reasons=reasons,
        )
    return RiskResult(
        score=score,
        level="Low Risk",
        color="green",
        icon="check-circle",
        vib_category=vc,
        reasons=reasons,
    )


# ---------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------


def simulate_dataset(rng: random.Random) -> pd.DataFrame:
    weather_choices: List[Weather] = ["Clear", "Moderate Rain", "Heavy Rain", "Storm"]
    yn_choices: List[YN] = ["Yes", "No"]

    rows: List[Dict[str, Any]] = []
    for region in ROUTE_ORDER:
        lat, lon = REGIONS[region]

        w: Weather = rng.choice(weather_choices)
        road: YN = rng.choice(yn_choices)
        disaster: YN = rng.choice(yn_choices)
        tamper: YN = rng.choice(yn_choices)
        vib = int(rng.randint(1, 10))

        risk = compute_risk(
            weather=w,
            road_construction=road,
            disaster_condition=disaster,
            signal_tampering=tamper,
            vibration_intensity=vib,
        )

        rows.append(
            {
                "region": region,
                "latitude": lat,
                "longitude": lon,
                "weather": w,
                "road_construction": road,
                "disaster_condition": disaster,
                "signal_tampering": tamper,
                "vibration_intensity": vib,
                "vibration_category": risk.vib_category,
                "risk_score": risk.score,
                "risk_level": risk.level,
            }
        )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------
# Map building
# ---------------------------------------------------------------------


def popup_html(region: str, data: Dict[str, Any], risk: RiskResult) -> str:
    reasons = "".join(f"<li>{html.escape(r)}</li>" for r in risk.reasons)
    badge_bg = "#ffe5e5" if risk.color == "red" else "#fff2d9" if risk.color == "orange" else "#e7f7ec"
    badge_fg = "#b30000" if risk.color == "red" else "#b35a00" if risk.color == "orange" else "#0b6b2d"
    badge_bd = "#ffb3b3" if risk.color == "red" else "#ffd49a" if risk.color == "orange" else "#bfe8cd"

    return f"""
    <div style="font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif; width: 340px;">
      <div style="display:flex; align-items:center; justify-content:space-between; gap:12px;">
        <div>
          <div style="font-size: 16px; font-weight: 800;">{html.escape(region)}</div>
          <div style="font-size: 12px; color: #666;">Optical fiber threat zone (simulated + rule-based AI)</div>
        </div>
        <div style="padding:6px 10px; border-radius: 999px; font-weight:800; font-size: 12px;
                    background:{badge_bg}; color:{badge_fg}; border:1px solid {badge_bd};">
          {risk.level} • Score {risk.score}
        </div>
      </div>

      <table style="width:100%; border-collapse: collapse; margin-top: 10px; font-size: 12px;">
        <tr><td style="padding:6px 0; color:#555;">Weather</td><td style="padding:6px 0; font-weight:700;">{html.escape(str(data["weather"]))}</td></tr>
        <tr><td style="padding:6px 0; color:#555;">Road construction</td><td style="padding:6px 0; font-weight:700;">{html.escape(str(data["road_construction"]))}</td></tr>
        <tr><td style="padding:6px 0; color:#555;">Disaster condition</td><td style="padding:6px 0; font-weight:700;">{html.escape(str(data["disaster_condition"]))}</td></tr>
        <tr><td style="padding:6px 0; color:#555;">Signal tampering</td><td style="padding:6px 0; font-weight:700;">{html.escape(str(data["signal_tampering"]))}</td></tr>
        <tr><td style="padding:6px 0; color:#555;">Vibration</td><td style="padding:6px 0; font-weight:700;">{int(data["vibration_intensity"])}/10 ({risk.vib_category} vibration risk)</td></tr>
      </table>

      <div style="margin-top: 10px; font-size: 12px;">
        <div style="font-weight:900; margin-bottom: 4px;">Explainable AI reasoning</div>
        <ul style="margin: 0 0 0 16px; padding: 0;">{reasons}</ul>
      </div>
    </div>
    """


def build_regions_geojson(df: pd.DataFrame) -> Dict[str, Any]:
    feats: List[Dict[str, Any]] = []
    for r in df.to_dict(orient="records"):
        feats.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [float(r["longitude"]), float(r["latitude"])]},
                "properties": {"name": r["region"]},
            }
        )
    return {"type": "FeatureCollection", "features": feats}


def add_fixed_panel(m: folium.Map, html_str: str) -> None:
    m.get_root().html.add_child(Element(html_str))


def create_map(df: pd.DataFrame, *, output_html: Path) -> None:
    center_lat = sum(REGIONS[k][0] for k in REGIONS) / len(REGIONS)
    center_lon = sum(REGIONS[k][1] for k in REGIONS) / len(REGIONS)

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        control_scale=True,
        tiles=None,
        prefer_canvas=True,
    )

    folium.TileLayer("CartoDB positron", name="Light (Positron)", control=True).add_to(m)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", control=True).add_to(m)
    folium.TileLayer("CartoDB dark_matter", name="Dark", control=True).add_to(m)

    Fullscreen(position="topleft").add_to(m)
    MeasureControl(position="topleft", primary_length_unit="kilometers").add_to(m)

    routes_layer = folium.FeatureGroup(name="Optical Fiber Routes", show=True).add_to(m)
    risk_layer = folium.FeatureGroup(name="Risk Zones", show=True).add_to(m)

    # Fiber route segments
    route_pairs = list(zip(ROUTE_ORDER[:-1], ROUTE_ORDER[1:]))
    segment_vars: Dict[str, str] = {}
    region_to_segments: Dict[str, List[str]] = {r: [] for r in ROUTE_ORDER}

    for a, b in route_pairs:
        seg_id = a + "__" + b
        coords = [REGIONS[a], REGIONS[b]]
        pl = folium.PolyLine(
            coords,
            color="#2b6cb0",
            weight=7,
            opacity=0.9,
            tooltip=f"Fiber route: {a} → {b}",
        )
        pl.add_to(routes_layer)
        segment_vars[seg_id] = pl.get_name()
        region_to_segments[a].append(seg_id)
        region_to_segments[b].append(seg_id)

    # Region markers
    markers: Dict[str, str] = {}
    base_by_region: Dict[str, Dict[str, Any]] = {}

    for r in df.to_dict(orient="records"):
        region = r["region"]
        base_by_region[region] = {
            "weather": r["weather"],
            "road_construction": r["road_construction"],
            "disaster_condition": r["disaster_condition"],
            "signal_tampering": r["signal_tampering"],
            "vibration_intensity": int(r["vibration_intensity"]),
        }

        risk = compute_risk(
            weather=r["weather"],
            road_construction=r["road_construction"],
            disaster_condition=r["disaster_condition"],
            signal_tampering=r["signal_tampering"],
            vibration_intensity=int(r["vibration_intensity"]),
        )

        marker = folium.Marker(
            location=[float(r["latitude"]), float(r["longitude"])],
            tooltip=f"{region} — {risk.level} (score {risk.score})",
            popup=folium.Popup(popup_html(region, base_by_region[region], risk), max_width=460),
            icon=folium.Icon(color=risk.color, icon=risk.icon, prefix="fa"),
        )
        marker.add_to(risk_layer)
        markers[region] = marker.get_name()

    # Search index
    regions_layer = folium.GeoJson(
        build_regions_geojson(df),
        name="Search Index (hidden)",
        show=False,
        popup=folium.GeoJsonPopup(fields=["name"], aliases=["Region"]),
    ).add_to(m)

    search = Search(
        layer=regions_layer,
        search_label="name",
        placeholder="Search region (Potheri, Tambaram, ...)",
        collapsed=False,
        position="topright",
        zoom=14,
    )
    search.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    # UI panel (legend + controls + status)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    panel_html = f"""
    <style>
      .of-panel {{
        position: fixed;
        z-index: 9999;
        left: 12px;
        top: 12px;
        width: 380px;
        padding: 12px;
        background: rgba(255,255,255,0.96);
        border: 1px solid rgba(0,0,0,0.12);
        border-radius: 12px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.12);
        font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif;
      }}
      .of-title {{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; }}
      .of-title h3 {{ margin: 0; font-size: 14px; font-weight: 900; }}
      .of-muted {{ color:#666; font-size:11px; }}
      .of-pill {{
        display:inline-block; padding:2px 8px; border-radius:999px; border:1px solid rgba(0,0,0,0.12);
        font-size:11px; font-weight:900; background:#f6f7f9;
      }}
      .of-row {{ display:flex; align-items:center; gap:8px; margin-top:6px; font-size:12px; }}
      .of-swatch {{ width: 10px; height: 10px; border-radius: 999px; }}
      .of-hr {{ height: 1px; background: rgba(0,0,0,0.08); margin: 10px 0; }}
      .of-grid {{ display:grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
      .of-grid label {{ font-size: 11px; font-weight: 900; color: #333; }}
      .of-grid select, .of-grid input[type="range"] {{
        width:100%; padding:6px; border-radius:10px; border:1px solid rgba(0,0,0,0.14); font-size:12px;
      }}
      .of-btn {{
        cursor:pointer; border:1px solid rgba(0,0,0,0.14); background:white; border-radius:10px;
        padding:8px 10px; font-weight:900; font-size:12px;
      }}
      .of-btn.primary {{ background:#0b5fff; color:white; border-color:#0b5fff; }}
      .of-btn.warn {{ background:#d63b3b; color:white; border-color:#d63b3b; }}
      .of-status {{
        display:flex; align-items:center; gap:8px; font-size:12px; font-weight:900; margin-top:8px;
      }}
      .dot {{ width:10px; height:10px; border-radius:999px; background:#999; }}
      .dot.ok {{ background:#16a34a; }}
      .dot.bad {{ background:#d63b3b; }}
      .of-result {{
        margin-top:8px; padding:8px; border-radius:10px; border:1px solid rgba(0,0,0,0.10);
        background:#f8fafc; font-size:12px;
      }}
    </style>

    <div class="of-panel">
      <div class="of-title">
        <div>
          <h3>Proactive Detection of Optical Fiber Threats (GIS + AI)</h3>
          <div class="of-muted">Chennai corridor • simulated CSV • rule-based explainable AI</div>
          <div class="of-muted">Generated: {generated_at}</div>
        </div>
        <div class="of-pill">Local • Python-only</div>
      </div>

      <div class="of-hr"></div>

      <div style="font-weight:900; font-size:12px;">Legend</div>
      <div class="of-row"><span class="of-swatch" style="background:#d63b3b;"></span><b>High Risk</b> — Immediate action (red warning icon)</div>
      <div class="of-row"><span class="of-swatch" style="background:#f59e0b;"></span><b>Medium Risk</b> — Monitor (orange icon)</div>
      <div class="of-row"><span class="of-swatch" style="background:#16a34a;"></span><b>Low Risk</b> — Safe (green check icon)</div>

      <div class="of-row" style="margin-top:8px;"><b>Vibration risk:</b>
        <span class="of-pill">1–3 Low</span>
        <span class="of-pill">4–6 Medium</span>
        <span class="of-pill">7–10 High</span>
      </div>

      <div class="of-hr"></div>

      <div style="font-weight:900; font-size:12px; margin-bottom:6px;">Manual Input Controls</div>
      <div class="of-grid">
        <div style="grid-column:1 / span 2;">
          <label for="ui_target_region">Apply to region</label>
          <select id="ui_target_region">
            <option value="__ALL__">All regions</option>
            {''.join(f'<option value="{r}">{r}</option>' for r in ROUTE_ORDER)}
          </select>
        </div>
        <div>
          <label for="ui_weather">Weather</label>
          <select id="ui_weather">
            <option>Clear</option>
            <option>Moderate Rain</option>
            <option>Heavy Rain</option>
            <option>Storm</option>
          </select>
        </div>
        <div>
          <label for="ui_vibration">Vibration (1–10)</label>
          <input id="ui_vibration" type="range" min="1" max="10" step="1" value="5" />
          <div class="of-muted">Value: <span id="ui_vibration_value">5</span></div>
        </div>
        <div>
          <label for="ui_road">Road construction</label>
          <select id="ui_road"><option>No</option><option>Yes</option></select>
        </div>
        <div>
          <label for="ui_disaster">Disaster condition</label>
          <select id="ui_disaster"><option>No</option><option>Yes</option></select>
        </div>
        <div style="grid-column:1 / span 2;">
          <label for="ui_tamper">Signal tampering</label>
          <select id="ui_tamper"><option>No</option><option>Yes</option></select>
        </div>
      </div>

      <div style="display:flex; gap:8px; margin-top:10px; flex-wrap:wrap;">
        <button class="of-btn primary" id="btn_apply">Apply inputs</button>
        <button class="of-btn" id="btn_reset">Reset to simulated</button>
        <button class="of-btn warn" id="btn_refresh">Refresh (randomize)</button>
        <button class="of-btn" id="btn_show_all">Show all</button>
      </div>

      <div class="of-result">
        <div style="font-weight:900;">Output</div>
        <div id="ui_output_text" class="of-muted">Waiting for input…</div>
        <div class="of-muted" style="margin-top:4px;">Last randomization: <span id="last_refresh_ts">on load…</span></div>
      </div>

      <div class="of-status">
        <span id="ui_status_dot" class="dot"></span>
        <span id="ui_status_text">Controls: initializing…</span>
      </div>
      <div class="of-muted" style="margin-top:6px;">
        Search is separate (top-right). Selecting a region zooms in and filters to that region’s routes + risk zone.
      </div>
    </div>
    """
    add_fixed_panel(m, panel_html)

    # -----------------------------------------------------------------
    # JavaScript (ES5 style for maximum compatibility)
    # -----------------------------------------------------------------
    payload = {
        "routeOrder": ROUTE_ORDER,
        "markers": markers,  # region -> marker var
        "segments": segment_vars,  # segId -> polyline var
        "regionToSegments": region_to_segments,  # region -> [segId]
        "baseByRegion": base_by_region,  # from CSV baseline (Python)
    }

    # Folium Search plugin renders a JS variable named:
    #   <geojson_var_name>searchControl
    # (it does NOT create a variable matching `search.get_name()`), so we reference it safely via `window[...]`.
    map_var_name = m.get_name()
    geojson_var_name = regions_layer.get_name()
    search_control_var_name = f"{geojson_var_name}searchControl"

    js = f"""
    <script>
    window.addEventListener("load", function() {{
      try {{
        var MAP = window[{json.dumps(map_var_name)}] || null;
        var SEARCH = window[{json.dumps(search_control_var_name)}] || null;
        var PAYLOAD = {json.dumps(payload)};
        if (!MAP) {{
          throw new Error("Leaflet map variable not found");
        }}

        // UI helpers
        function setStatus(ok, msg) {{
          var dot = document.getElementById("ui_status_dot");
          var txt = document.getElementById("ui_status_text");
          if (dot) {{
            dot.className = ok ? "dot ok" : "dot bad";
          }}
          if (txt) {{
            txt.textContent = msg;
          }}
        }}

        function setOutput(msg) {{
          var el = document.getElementById("ui_output_text");
          if (el) el.textContent = msg;
        }}

        function updateLastRefresh() {{
          var el = document.getElementById("last_refresh_ts");
          if (!el) return;
          var now = new Date();
          el.textContent = now.getHours() + ":" + now.getMinutes() + ":" + now.getSeconds();
        }}

        function escapeHtml(s) {{
          return String(s)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
        }}

        // Risk engine (same logic as Python)
        function vibCategory(v) {{
          if (v <= 3) return "Low";
          if (v <= 6) return "Medium";
          return "High";
        }}

        function computeRisk(input) {{
          var weatherPoints = {{
            "Clear": 0,
            "Moderate Rain": 2,
            "Heavy Rain": 4,
            "Storm": 6
          }};
          var score = 0;
          var reasons = [];

          var wp = weatherPoints[input.weather] || 0;
          score += wp;
          reasons.push("Weather: " + input.weather + " (+" + wp + ")");

          if (input.road_construction === "Yes") {{ score += 3; reasons.push("Road construction: Yes (+3)"); }}
          else {{ reasons.push("Road construction: No (+0)"); }}

          if (input.disaster_condition === "Yes") {{ score += 5; reasons.push("Disaster condition: Yes (+5)"); }}
          else {{ reasons.push("Disaster condition: No (+0)"); }}

          if (input.signal_tampering === "Yes") {{ score += 4; reasons.push("Signal tampering: Yes (+4)"); }}
          else {{ reasons.push("Signal tampering: No (+0)"); }}

          var vib = Number(input.vibration_intensity);
          var vibPts = Math.round(vib * 1.3);
          score += vibPts;
          reasons.push("Vibration intensity: " + vib + "/10 (+" + vibPts + ")");

          var vc = vibCategory(vib);
          if (vc === "Medium") {{ score += 2; reasons.push("Vibration category: Medium (+2)"); }}
          else if (vc === "High") {{ score += 7; reasons.push("Vibration category: High (+7)"); }}
          else {{ reasons.push("Vibration category: Low (+0)"); }}

          var level, color, icon;
          if (score >= 18) {{ level = "High Risk"; color = "red"; icon = "exclamation-triangle"; }}
          else if (score >= 10) {{ level = "Medium Risk"; color = "orange"; icon = "exclamation-circle"; }}
          else {{ level = "Low Risk"; color = "green"; icon = "check-circle"; }}

          return {{
            score: score,
            level: level,
            color: color,
            icon: icon,
            vib_category: vc,
            reasons: reasons
          }};
        }}

        function popupHtml(region, data, risk) {{
          var bg = (risk.color === "red") ? "#ffe5e5" : (risk.color === "orange") ? "#fff2d9" : "#e7f7ec";
          var fg = (risk.color === "red") ? "#b30000" : (risk.color === "orange") ? "#b35a00" : "#0b6b2d";
          var bd = (risk.color === "red") ? "#ffb3b3" : (risk.color === "orange") ? "#ffd49a" : "#bfe8cd";
          var i;
          var reasonsHtml = "";
          for (i = 0; i < risk.reasons.length; i++) {{
            reasonsHtml += "<li>" + escapeHtml(risk.reasons[i]) + "</li>";
          }}

          var html = "";
          html += '<div style="font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif; width: 340px;">';
          html += '  <div style="display:flex; align-items:center; justify-content:space-between; gap:12px;">';
          html += '    <div>';
          html += '      <div style="font-size: 16px; font-weight: 800;">' + escapeHtml(region) + '</div>';
          html += '      <div style="font-size: 12px; color: #666;">Optical fiber threat zone (simulated + rule-based AI)</div>';
          html += '    </div>';
          html += '    <div style="padding:6px 10px; border-radius: 999px; font-weight:800; font-size: 12px; background:' + bg + '; color:' + fg + '; border:1px solid ' + bd + ';">';
          html +=          escapeHtml(risk.level) + ' • Score ' + risk.score;
          html += '    </div>';
          html += '  </div>';
          html += '  <table style="width:100%; border-collapse: collapse; margin-top: 10px; font-size: 12px;">';
          html += '    <tr><td style="padding:6px 0; color:#555;">Weather</td><td style="padding:6px 0; font-weight:700;">' + escapeHtml(data.weather) + '</td></tr>';
          html += '    <tr><td style="padding:6px 0; color:#555;">Road construction</td><td style="padding:6px 0; font-weight:700;">' + escapeHtml(data.road_construction) + '</td></tr>';
          html += '    <tr><td style="padding:6px 0; color:#555;">Disaster condition</td><td style="padding:6px 0; font-weight:700;">' + escapeHtml(data.disaster_condition) + '</td></tr>';
          html += '    <tr><td style="padding:6px 0; color:#555;">Signal tampering</td><td style="padding:6px 0; font-weight:700;">' + escapeHtml(data.signal_tampering) + '</td></tr>';
          html += '    <tr><td style="padding:6px 0; color:#555;">Vibration</td><td style="padding:6px 0; font-weight:700;">' + Number(data.vibration_intensity) + '/10 (' + escapeHtml(risk.vib_category) + ' vibration risk)</td></tr>';
          html += '  </table>';
          html += '  <div style="margin-top: 10px; font-size: 12px;">';
          html += '    <div style="font-weight:900; margin-bottom: 4px;">Explainable AI reasoning</div>';
          html += '    <ul style="margin: 0 0 0 16px; padding: 0;">' + reasonsHtml + '</ul>';
          html += '  </div>';
          html += '</div>';
          return html;
        }}

        // Awesome markers icons (Folium includes AwesomeMarkers when using folium.Icon)
        var ICONS = {{
          red: L.AwesomeMarkers.icon({{ icon: "exclamation-triangle", prefix: "fa", markerColor: "red", iconColor: "white" }}),
          orange: L.AwesomeMarkers.icon({{ icon: "exclamation-circle", prefix: "fa", markerColor: "orange", iconColor: "white" }}),
          green: L.AwesomeMarkers.icon({{ icon: "check-circle", prefix: "fa", markerColor: "green", iconColor: "white" }}),
        }};

        function getMarker(region) {{
          var varName = PAYLOAD.markers[region];
          return varName ? window[varName] : null;
        }}

        function getSegment(segId) {{
          var v = PAYLOAD.segments[segId];
          return v ? window[v] : null;
        }}

        // State: simulated snapshot + optional manual overrides per region
        var state = {{
          simulatedByRegion: {{}},
          manualOverridesByRegion: {{}}
        }};

        function cloneCond(c) {{
          return {{
            weather: c.weather,
            road_construction: c.road_construction,
            disaster_condition: c.disaster_condition,
            signal_tampering: c.signal_tampering,
            vibration_intensity: Number(c.vibration_intensity)
          }};
        }}

        // Seed from Python baseline, but we will randomize on page load (required)
        for (var rName in PAYLOAD.baseByRegion) {{
          if (!Object.prototype.hasOwnProperty.call(PAYLOAD.baseByRegion, rName)) continue;
          state.simulatedByRegion[rName] = cloneCond(PAYLOAD.baseByRegion[rName]);
        }}

        function mergeCond(base, override) {{
          if (!override) return cloneCond(base);
          return {{
            weather: (override.weather != null) ? override.weather : base.weather,
            road_construction: (override.road_construction != null) ? override.road_construction : base.road_construction,
            disaster_condition: (override.disaster_condition != null) ? override.disaster_condition : base.disaster_condition,
            signal_tampering: (override.signal_tampering != null) ? override.signal_tampering : base.signal_tampering,
            vibration_intensity: (override.vibration_intensity != null) ? Number(override.vibration_intensity) : Number(base.vibration_intensity),
          }};
        }}

        function updateMarker(region) {{
          var marker = getMarker(region);
          if (!marker) return;

          var base = state.simulatedByRegion[region];
          var override = state.manualOverridesByRegion[region] || null;
          var current = mergeCond(base, override);
          var risk = computeRisk(current);

          marker.setIcon(ICONS[risk.color]);

          // Tooltip update (robust across Leaflet versions)
          var t = region + " — " + risk.level + " (score " + risk.score + ")";
          if (marker.getTooltip && marker.getTooltip()) {{
            marker.getTooltip().setContent(t);
          }} else if (marker.bindTooltip) {{
            marker.bindTooltip(t);
          }}

          // Popup update
          if (marker.getPopup && marker.getPopup()) {{
            marker.getPopup().setContent(popupHtml(region, current, risk));
          }} else if (marker.bindPopup) {{
            marker.bindPopup(popupHtml(region, current, risk));
          }}
        }}

        function updateAllMarkers() {{
          var i;
          for (i = 0; i < PAYLOAD.routeOrder.length; i++) {{
            updateMarker(PAYLOAD.routeOrder[i]);
          }}
        }}

        function randChoice(arr) {{
          return arr[Math.floor(Math.random() * arr.length)];
        }}

        function randomizeSimulatedAll() {{
          var WEATHER = ["Clear", "Moderate Rain", "Heavy Rain", "Storm"];
          var YN = ["Yes", "No"];
          var i, name;
          for (i = 0; i < PAYLOAD.routeOrder.length; i++) {{
            name = PAYLOAD.routeOrder[i];
            state.simulatedByRegion[name] = {{
              weather: randChoice(WEATHER),
              road_construction: randChoice(YN),
              disaster_condition: randChoice(YN),
              signal_tampering: randChoice(YN),
              vibration_intensity: 1 + Math.floor(Math.random() * 10)
            }};
          }}
          state.manualOverridesByRegion = {{}};
          updateAllMarkers();
          updateLastRefresh();
          setOutput("Simulated conditions randomized. Manual overrides cleared.");
        }}

        // Filtering for Search
        function showAll() {{
          var i, region, marker;
          for (i = 0; i < PAYLOAD.routeOrder.length; i++) {{
            region = PAYLOAD.routeOrder[i];
            marker = getMarker(region);
            if (marker && !MAP.hasLayer(marker)) MAP.addLayer(marker);
          }}
          for (var segId in PAYLOAD.segments) {{
            if (!Object.prototype.hasOwnProperty.call(PAYLOAD.segments, segId)) continue;
            var seg = getSegment(segId);
            if (seg && !MAP.hasLayer(seg)) MAP.addLayer(seg);
          }}
          setOutput("Showing all regions.");
        }}

        function showOnlyRegion(regionName) {{
          var i, region, marker;
          for (i = 0; i < PAYLOAD.routeOrder.length; i++) {{
            region = PAYLOAD.routeOrder[i];
            marker = getMarker(region);
            if (!marker) continue;
            if (region === regionName) {{
              if (!MAP.hasLayer(marker)) MAP.addLayer(marker);
            }} else {{
              if (MAP.hasLayer(marker)) MAP.removeLayer(marker);
            }}
          }}

          var keep = PAYLOAD.regionToSegments[regionName] || [];
          for (var segId in PAYLOAD.segments) {{
            if (!Object.prototype.hasOwnProperty.call(PAYLOAD.segments, segId)) continue;
            var seg = getSegment(segId);
            if (!seg) continue;
            if (keep.indexOf(segId) !== -1) {{
              if (!MAP.hasLayer(seg)) MAP.addLayer(seg);
            }} else {{
              if (MAP.hasLayer(seg)) MAP.removeLayer(seg);
            }}
          }}
          setOutput("Filtered to region: " + regionName);
        }}

        if (SEARCH && SEARCH.on) {{
          SEARCH.on("search:locationfound", function(e) {{
            showOnlyRegion(e.text);
          }});
        }}

        // UI wiring
        var uiVib = document.getElementById("ui_vibration");
        var uiVibVal = document.getElementById("ui_vibration_value");
        if (uiVib && uiVibVal) {{
          uiVib.addEventListener("input", function() {{
            uiVibVal.textContent = String(uiVib.value);
          }});
        }}

        function readManualInputs() {{
          return {{
            weather: document.getElementById("ui_weather").value,
            road_construction: document.getElementById("ui_road").value,
            disaster_condition: document.getElementById("ui_disaster").value,
            signal_tampering: document.getElementById("ui_tamper").value,
            vibration_intensity: Number(document.getElementById("ui_vibration").value)
          }};
        }}

        function applyManual() {{
          var target = document.getElementById("ui_target_region").value;
          var manual = readManualInputs();
          if (target === "__ALL__") {{
            var i;
            for (i = 0; i < PAYLOAD.routeOrder.length; i++) {{
              state.manualOverridesByRegion[PAYLOAD.routeOrder[i]] = manual;
            }}
            setOutput("Manual inputs applied to ALL regions.");
          }} else {{
            state.manualOverridesByRegion[target] = manual;
            setOutput("Manual inputs applied to " + target + ".");
          }}
          updateAllMarkers();
        }}

        function resetManual() {{
          state.manualOverridesByRegion = {{}};
          updateAllMarkers();
          setOutput("Manual overrides cleared (back to simulated snapshot).");
        }}

        document.getElementById("btn_apply").addEventListener("click", applyManual);
        document.getElementById("btn_reset").addEventListener("click", resetManual);
        document.getElementById("btn_refresh").addEventListener("click", randomizeSimulatedAll);
        document.getElementById("btn_show_all").addEventListener("click", showAll);

        // Success indicator + required behavior: randomize on page load
        setStatus(true, "Controls: ready");
        randomizeSimulatedAll();
      }} catch (err) {{
        try {{
          var t = document.getElementById("ui_status_text");
          var d = document.getElementById("ui_status_dot");
          if (d) d.className = "dot bad";
          if (t) t.textContent = "Controls failed: " + err;
        }} catch (_) {{}}
      }}
    }});
    </script>
    """
    m.get_root().html.add_child(Element(js))

    output_html.write_text(m.get_root().render(), encoding="utf-8")


def main() -> None:
    root = Path(__file__).resolve().parent
    data_csv = root / "data.csv"
    out_html = root / "output_map.html"

    rng = random.Random()  # non-deterministic: hackathon demo friendly
    df = simulate_dataset(rng)
    df.to_csv(data_csv, index=False)

    create_map(df, output_html=out_html)

    print("Generated:")
    print(f"- {data_csv}")
    print(f"- {out_html}")


if __name__ == "__main__":
    main()

