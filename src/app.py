from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw

from graph_data import SEGMENTS, TRANSFERS
from routing import (
    WAIT_INITIAL,
    WAIT_TRANSFER,
    DWELL_PER_STOP,
    build_graph,
    find_candidate_routes,
    choose_route_variants,
)
from station_positions import STATION_POSITIONS


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
MAP_PATH = PROJECT_ROOT / "data" / "input" / "harta_metro.png"
CSS_PATH = SRC_DIR / "style.css"


def format_minutes(value):
    value = float(value)
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.1f}".replace(".", ",")


def get_arrival_time(total_minutes: float) -> str:
    now = datetime.now()
    arrival = now + timedelta(minutes=float(total_minutes))
    return arrival.strftime("%H:%M")


def load_css():
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def init_state(station_list):
    if "start_station" not in st.session_state:
        st.session_state.start_station = "Gara de Nord" if "Gara de Nord" in station_list else station_list[0]

    if "end_station" not in st.session_state:
        if "Constantin Brancusi" in station_list:
            st.session_state.end_station = "Constantin Brancusi"
        else:
            st.session_state.end_station = station_list[1] if len(station_list) > 1 else station_list[0]

    if st.session_state.start_station == st.session_state.end_station and len(station_list) > 1:
        for station in station_list:
            if station != st.session_state.start_station:
                st.session_state.end_station = station
                break

    if "selected_label" not in st.session_state:
        st.session_state.selected_label = None


def draw_route_on_map(image_path, selected_route):
    base = Image.open(image_path).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    route_color = (255, 0, 170, 255)
    halo_color = (255, 255, 255, 235)
    shadow_color = (0, 0, 0, 80)
    start_color = (34, 197, 94, 255)
    end_color = (239, 68, 68, 255)

    path_nodes = selected_route["path"]

    for i in range(len(path_nodes) - 1):
        station1, _line1 = path_nodes[i]
        station2, _line2 = path_nodes[i + 1]

        if station1 == station2:
            continue

        if station1 in STATION_POSITIONS and station2 in STATION_POSITIONS:
            x1, y1 = STATION_POSITIONS[station1]
            x2, y2 = STATION_POSITIONS[station2]

            draw.line((x1 + 2, y1 + 2, x2 + 2, y2 + 2), width=20, fill=shadow_color)
            draw.line((x1, y1, x2, y2), width=18, fill=halo_color)
            draw.line((x1, y1, x2, y2), width=10, fill=route_color)

    used_stations = []
    for station, _ in path_nodes:
        if not used_stations or used_stations[-1] != station:
            used_stations.append(station)

    if not used_stations:
        return base.convert("RGB")

    start_station = used_stations[0]
    end_station = used_stations[-1]

    for station in used_stations:
        if station not in STATION_POSITIONS:
            continue

        x, y = STATION_POSITIONS[station]

        if station == start_station:
            outer_r = 15
            inner_r = 10
            inner_color = start_color
        elif station == end_station:
            outer_r = 15
            inner_r = 10
            inner_color = end_color
        else:
            outer_r = 12
            inner_r = 7
            inner_color = route_color

        draw.ellipse(
            (x - outer_r + 2, y - outer_r + 2, x + outer_r + 2, y + outer_r + 2),
            fill=(0, 0, 0, 70)
        )
        draw.ellipse(
            (x - outer_r, y - outer_r, x + outer_r, y + outer_r),
            fill=(255, 255, 255, 255),
            outline=(255, 255, 255, 255)
        )
        draw.ellipse(
            (x - inner_r, y - inner_r, x + inner_r, y + inner_r),
            fill=inner_color,
            outline=(0, 0, 0, 255)
        )

    box_w = 285
    box_h = 118
    margin = 24
    x0 = base.width - box_w - margin
    y0 = margin
    x1_box = x0 + box_w
    y1_box = y0 + box_h

    draw.rounded_rectangle(
        (x0 + 2, y0 + 2, x1_box + 2, y1_box + 2),
        radius=18,
        fill=(0, 0, 0, 70)
    )
    draw.rounded_rectangle(
        (x0, y0, x1_box, y1_box),
        radius=18,
        fill=(15, 23, 42, 230),
        outline=(255, 255, 255, 160),
        width=2
    )

    lx1, ly = x0 + 20, y0 + 27
    lx2 = x0 + 80
    draw.line((lx1, ly, lx2, ly), width=14, fill=halo_color)
    draw.line((lx1, ly, lx2, ly), width=8, fill=route_color)

    draw.ellipse((x0 + 20, y0 + 48, x0 + 34, y0 + 62), fill=start_color, outline=(255, 255, 255, 255))
    draw.ellipse((x0 + 50, y0 + 48, x0 + 64, y0 + 62), fill=end_color, outline=(255, 255, 255, 255))

    draw.text((x0 + 95, y0 + 17), "Ruta selectata", fill=(255, 255, 255, 255))
    draw.text((x0 + 95, y0 + 43), f"Cost total: {format_minutes(selected_route['weight'])} min", fill=(220, 220, 220, 255))
    draw.text((x0 + 95, y0 + 69), "Start / Final", fill=(220, 220, 220, 255))

    return Image.alpha_composite(base, overlay).convert("RGB")


def render_route_card(route, active=False):
    border_color = "#2563eb" if active else "#1e293b"

    changes = ", ".join(route["change_stations"]) if route["change_stations"] else "Fără schimbări"
    lines = " → ".join(route["lines_used"])

    total = float(route["weight"]) or 1
    ride_pct = round(float(route["ride_time"]) / total * 100)
    wait_pct = round(float(route["waiting_time"]) / total * 100)
    dwell_pct = round(float(route["dwell_time"]) / total * 100)
    trans_pct = round(float(route["transfer_time"]) / total * 100)

    stations = route["stations"]

    timeline_rows = []
    for i, station in enumerate(stations):
        is_first = i == 0
        is_last = i == len(stations) - 1
        is_transfer = station in route.get("change_stations", [])

        if is_first:
            dot_color = "#22c55e"
            dot_label = "START"
            dot_label_color = "#22c55e"
        elif is_last:
            dot_color = "#ef4444"
            dot_label = "FINAL"
            dot_label_color = "#ef4444"
        elif is_transfer:
            dot_color = "#f59e0b"
            dot_label = "SCHIMB"
            dot_label_color = "#f59e0b"
        else:
            dot_color = "#3b82f6"
            dot_label = ""
            dot_label_color = "transparent"

        connector = "" if is_last else '<div class="tl-line"></div>'
        badge = f'<span class="tl-badge" style="color:{dot_label_color};">{dot_label}</span>' if dot_label else ""

        timeline_rows.append(f"""
        <div class="tl-row">
            <div class="tl-left">
                <div class="tl-dot" style="background:{dot_color}; box-shadow: 0 0 0 4px {dot_color}22;"></div>
                {connector}
            </div>
            <div class="tl-content">
                <div class="tl-station">{station}</div>
                {badge}
            </div>
        </div>
        """)

    timeline_html = "".join(timeline_rows)
    card_height = max(760, 500 + 56 * len(stations))
    arrival = get_arrival_time(float(route["weight"]))

    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <link href="https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; }}
            body {{
                font-family: 'DM Sans', Arial, sans-serif;
                background: transparent;
            }}

            .route-card {{
                background: linear-gradient(160deg, #060e1a 0%, #0a1628 55%, #0f1f3d 100%);
                border: 1.5px solid {border_color};
                border-radius: 22px;
                padding: 22px 20px;
                color: #e2e8f0;
                box-shadow: 0 20px 40px rgba(0,0,0,0.25);
            }}

            .route-title {{
                font-family: 'Syne', sans-serif;
                font-size: 1.6rem;
                font-weight: 800;
                color: #f8fafc;
                margin-bottom: 4px;
                letter-spacing: -0.02em;
            }}

            .arrival-row {{
                display: flex;
                align-items: center;
                gap: 8px;
                margin-bottom: 14px;
                color: #93c5fd;
                font-size: 0.88rem;
                font-weight: 600;
            }}

            .arrival-time {{
                font-family: 'Syne', sans-serif;
                font-size: 1.1rem;
                font-weight: 800;
                color: #fff;
                background: rgba(59,130,246,0.2);
                border: 1px solid rgba(59,130,246,0.35);
                border-radius: 8px;
                padding: 2px 10px;
            }}

            .route-metrics {{
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin-bottom: 16px;
            }}

            .metric-pill {{
                background: rgba(255,255,255,0.07);
                color: #e2e8f0;
                padding: 6px 13px;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 600;
                border: 1px solid rgba(255,255,255,0.12);
            }}

            .route-text {{
                font-size: 0.9rem;
                line-height: 1.65;
                margin-top: 6px;
                color: #94a3b8;
            }}

            .route-text b {{
                color: #f8fafc;
                font-weight: 700;
            }}

            .cost-box {{
                margin-top: 16px;
                background: rgba(255,255,255,0.04);
                border: 1px solid rgba(148,163,184,0.12);
                border-radius: 16px;
                padding: 14px 16px;
            }}

            .cost-title {{
                font-size: 0.75rem;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.07em;
                color: #60a5fa;
                margin-bottom: 12px;
            }}

            .cost-row {{
                margin-bottom: 10px;
            }}

            .cost-row-header {{
                display: flex;
                justify-content: space-between;
                font-size: 0.85rem;
                color: #cbd5e1;
                margin-bottom: 4px;
            }}

            .cost-row-header span:last-child {{
                font-weight: 700;
                color: #fff;
            }}

            .progress-track {{
                height: 6px;
                background: rgba(255,255,255,0.08);
                border-radius: 999px;
                overflow: hidden;
            }}

            .progress-fill {{
                height: 100%;
                border-radius: 999px;
                transition: width 0.6s ease;
            }}

            .cost-total-row {{
                display: flex;
                justify-content: space-between;
                padding-top: 10px;
                margin-top: 4px;
                border-top: 1px solid rgba(148,163,184,0.15);
                font-size: 0.95rem;
                font-weight: 800;
                color: #fff;
            }}

            .divider {{
                height: 1px;
                background: rgba(148,163,184,0.15);
                margin: 18px 0;
            }}

            .timeline-title {{
                font-size: 0.75rem;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.07em;
                color: #60a5fa;
                margin-bottom: 14px;
            }}

            .tl-row {{
                display: flex;
                gap: 14px;
                align-items: flex-start;
            }}

            .tl-left {{
                display: flex;
                flex-direction: column;
                align-items: center;
                width: 16px;
                flex-shrink: 0;
            }}

            .tl-dot {{
                width: 14px;
                height: 14px;
                border-radius: 50%;
                flex-shrink: 0;
                margin-top: 3px;
            }}

            .tl-line {{
                width: 2px;
                background: rgba(148,163,184,0.2);
                flex: 1;
                min-height: 22px;
                margin: 3px 0;
            }}

            .tl-content {{
                padding-bottom: 10px;
                flex: 1;
            }}

            .tl-station {{
                font-size: 0.92rem;
                font-weight: 600;
                color: #e2e8f0;
                line-height: 1.3;
            }}

            .tl-badge {{
                font-size: 0.7rem;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                margin-top: 2px;
                display: block;
            }}
        </style>
    </head>
    <body>
        <div class="route-card">
            <div class="route-title">{route['label']}</div>

            <div class="arrival-row">
                🕐 Sosire estimată:
                <span class="arrival-time">{arrival}</span>
            </div>

            <div class="route-metrics">
                <div class="metric-pill">⚖ {format_minutes(route['weight'])} min total</div>
                <div class="metric-pill">⏱ {format_minutes(route['ride_time'])} min parcurs</div>
                <div class="metric-pill">⏳ {format_minutes(route['waiting_time'])} min așteptare</div>
                <div class="metric-pill">⏸ {format_minutes(route['dwell_time'])} min staționare</div>
                <div class="metric-pill">🔁 {route['transfers']} schimbări</div>
                <div class="metric-pill">🚉 {route['station_count']} segmente</div>
            </div>

            <div class="route-text"><b>Magistrale:</b> {lines}</div>
            <div class="route-text"><b>Schimbări la:</b> {changes}</div>

            <div class="cost-box">
                <div class="cost-title">Descompunerea costului</div>

                <div class="cost-row">
                    <div class="cost-row-header">
                        <span>Timp parcurs</span>
                        <span>{format_minutes(route['ride_time'])} min</span>
                    </div>
                    <div class="progress-track">
                        <div class="progress-fill" style="width:{ride_pct}%; background: linear-gradient(90deg, #3b82f6, #60a5fa);"></div>
                    </div>
                </div>

                <div class="cost-row">
                    <div class="cost-row-header">
                        <span>Timp așteptare</span>
                        <span>{format_minutes(route['waiting_time'])} min</span>
                    </div>
                    <div class="progress-track">
                        <div class="progress-fill" style="width:{wait_pct}%; background: linear-gradient(90deg, #f59e0b, #fcd34d);"></div>
                    </div>
                </div>

                <div class="cost-row">
                    <div class="cost-row-header">
                        <span>Timp staționare</span>
                        <span>{format_minutes(route['dwell_time'])} min</span>
                    </div>
                    <div class="progress-track">
                        <div class="progress-fill" style="width:{dwell_pct}%; background: linear-gradient(90deg, #8b5cf6, #a78bfa);"></div>
                    </div>
                </div>

                <div class="cost-row">
                    <div class="cost-row-header">
                        <span>Timp transferuri</span>
                        <span>{format_minutes(route['transfer_time'])} min</span>
                    </div>
                    <div class="progress-track">
                        <div class="progress-fill" style="width:{trans_pct}%; background: linear-gradient(90deg, #10b981, #34d399);"></div>
                    </div>
                </div>

                <div class="cost-total-row">
                    <span>Cost total</span>
                    <span>{format_minutes(route['weight'])} min</span>
                </div>
            </div>

            <div class="divider"></div>

            <div class="timeline-title">Stații parcurse</div>
            {timeline_html}
        </div>
    </body>
    </html>
    """

    components.html(html, height=card_height, scrolling=True)


def render_variants_table(routes, selected_label):
    rows = []

    for route in routes:
        active_class = "active-row" if route["label"] == selected_label else ""
        arrival = get_arrival_time(float(route["weight"]))
        rows.append(
            f"""
            <tr class="{active_class}">
                <td><span class="variant-label">{route['label']}</span></td>
                <td><b>{format_minutes(route['weight'])} min</b></td>
                <td>{arrival}</td>
                <td>{format_minutes(route['ride_time'])} min</td>
                <td>{format_minutes(route['waiting_time'])} min</td>
                <td>{format_minutes(route['dwell_time'])} min</td>
                <td>{format_minutes(route['transfer_time'])} min</td>
                <td>{route['transfers']}</td>
                <td>{route['station_count']}</td>
            </tr>
            """
        )

    rows_html = "".join(rows)
    table_height = max(320, 180 + 62 * len(routes))

    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <link href="https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Sans:wght@400;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; }}
            body {{
                font-family: 'DM Sans', Arial, sans-serif;
                background: transparent;
            }}

            .table-card {{
                background: #ffffff;
                border: 1.5px solid #e2e8f0;
                border-radius: 20px;
                overflow: hidden;
                box-shadow: 0 4px 24px rgba(15,23,42,0.07);
            }}

            .table-header {{
                padding: 14px 18px;
                background: linear-gradient(135deg, #f0f7ff 0%, #f8fbff 100%);
                border-bottom: 1.5px solid #e2e8f0;
                font-family: 'Syne', sans-serif;
                font-size: 1rem;
                font-weight: 800;
                color: #0f172a;
                letter-spacing: -0.01em;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                font-size: 0.88rem;
            }}

            thead th {{
                text-align: left;
                background: #f8fafc;
                color: #64748b;
                padding: 10px 14px;
                border-bottom: 1.5px solid #e2e8f0;
                font-weight: 700;
                font-size: 0.78rem;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                white-space: nowrap;
            }}

            tbody td {{
                padding: 13px 14px;
                border-bottom: 1px solid #f1f5f9;
                color: #1e293b;
                vertical-align: middle;
            }}

            tbody tr {{
                transition: background 0.15s;
            }}

            tbody tr:hover {{
                background: #f8fbff;
            }}

            tbody tr.active-row {{
                background: #eff6ff;
                border-left: 3px solid #2563eb;
            }}

            tbody tr.active-row td:first-child {{
                padding-left: 11px;
            }}

            tbody tr:last-child td {{
                border-bottom: none;
            }}

            .variant-label {{
                font-weight: 700;
                color: #0f172a;
            }}

            tbody tr.active-row .variant-label {{
                color: #1d4ed8;
            }}
        </style>
    </head>
    <body>
        <div class="table-card">
            <div class="table-header">Compararea rutelor și a costurilor</div>
            <table>
                <thead>
                    <tr>
                        <th>Varianta</th>
                        <th>Cost total</th>
                        <th>Sosire est.</th>
                        <th>Parcurs</th>
                        <th>Așteptare</th>
                        <th>Staționare</th>
                        <th>Transfer</th>
                        <th>Schimbări</th>
                        <th>Segmente</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """

    components.html(html, height=table_height, scrolling=True)


def hero_section(selected_route):
    arrival = get_arrival_time(float(selected_route["weight"]))
    now_str = datetime.now().strftime("%H:%M")

    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <link href="https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; }}
            body {{
                font-family: 'DM Sans', Arial, sans-serif;
                background: transparent;
            }}

            .hero-card {{
                background: linear-gradient(135deg, #060e1a 0%, #0a1628 50%, #102040 100%);
                border-radius: 28px;
                padding: 26px 30px;
                color: #f8fafc;
                box-shadow: 0 24px 60px rgba(6,14,26,0.3), inset 0 1px 0 rgba(255,255,255,0.07);
                border: 1px solid rgba(255,255,255,0.07);
                position: relative;
                overflow: hidden;
            }}

            .hero-card::before {{
                content: '🚇';
                position: absolute;
                right: 24px;
                top: 20px;
                font-size: 3.5rem;
                opacity: 0.08;
            }}

            .hero-badge {{
                display: inline-flex;
                align-items: center;
                gap: 6px;
                background: rgba(59,130,246,0.15);
                border: 1px solid rgba(96,165,250,0.3);
                color: #93c5fd;
                font-size: 0.75rem;
                font-weight: 700;
                letter-spacing: 0.07em;
                text-transform: uppercase;
                padding: 5px 14px;
                border-radius: 999px;
                margin-bottom: 12px;
            }}

            .hero-title {{
                font-family: 'Syne', sans-serif;
                font-size: 1.9rem;
                line-height: 1.08;
                font-weight: 800;
                margin: 0 0 8px 0;
                color: #ffffff;
                letter-spacing: -0.03em;
            }}

            .hero-subtitle {{
                font-size: 0.95rem;
                line-height: 1.65;
                color: #94a3b8;
                max-width: 700px;
                margin: 0 0 18px 0;
            }}

            .hero-stats {{
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                align-items: center;
            }}

            .hero-pill {{
                background: rgba(255,255,255,0.07);
                border: 1px solid rgba(255,255,255,0.12);
                color: #f8fafc;
                border-radius: 999px;
                padding: 7px 15px;
                font-size: 0.88rem;
                font-weight: 600;
            }}

            .hero-arrival {{
                background: rgba(34,197,94,0.12);
                border: 1px solid rgba(34,197,94,0.3);
                color: #ffffff;
                border-radius: 999px;
                padding: 7px 15px;
                font-size: 0.92rem;
                font-weight: 700;
                display: flex;
                align-items: center;
                gap: 6px;
                font-family: 'Syne', sans-serif;
                letter-spacing: -0.02em;
            }}

            .hero-arrival strong {{
                color: #ffffff;
                font-family: 'Syne', sans-serif;
                font-weight: 800;
            }}
        </style>
    </head>
    <body>
        <div class="hero-card">
            <div class="hero-badge">🚇 Metro Route Planner · București</div>

            <div class="hero-title">
                Planificator vizual de rute<br>pentru metroul din București
            </div>

            <div class="hero-subtitle">
                Compară variante de traseu folosind un cost total care include timpul de parcurs,
                așteptarea medie și staționarea în stații.
            </div>

            <div class="hero-stats">
                <div class="hero-pill">⚖ Cost total: {format_minutes(selected_route['weight'])} min</div>
                <div class="hero-pill">⏱ Parcurs: {format_minutes(selected_route['ride_time'])} min</div>
                <div class="hero-pill">⏳ Așteptare: {format_minutes(selected_route['waiting_time'])} min</div>
                <div class="hero-pill">⏸ Staționare: {format_minutes(selected_route['dwell_time'])} min</div>
                <div class="hero-arrival">
                    🕐 Plecare {now_str} → Sosire <strong>{arrival}</strong>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

    components.html(html, height=270, scrolling=False)


def block_header(title, subtitle):
    st.markdown(
        f"""
        <div class="block-title">{title}</div>
        <div class="block-subtitle">{subtitle}</div>
        """,
        unsafe_allow_html=True
    )


def render_kpis(route):
    arrival = get_arrival_time(float(route["weight"]))
    st.markdown(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Cost total</div>
                <div class="kpi-value">{format_minutes(route['weight'])} min</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Sosire est.</div>
                <div class="kpi-value">{arrival}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Așteptare</div>
                <div class="kpi-value">{format_minutes(route['waiting_time'])} min</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Schimbări</div>
                <div class="kpi-value">{route['transfers']}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def main():
    st.set_page_config(
        page_title="MetroRoute București",
        page_icon="🚇",
        layout="wide"
    )

    load_css()

    if not MAP_PATH.exists():
        st.error(f"Nu găsesc harta aici: {MAP_PATH}")
        st.info("Pune imaginea în data/input/ și numește-o harta_metro.png")
        return

    G, station_lines = build_graph(SEGMENTS, TRANSFERS)
    station_list = sorted(station_lines.keys())
    init_state(station_list)

    current_candidates = find_candidate_routes(
        G,
        station_lines,
        st.session_state.start_station,
        st.session_state.end_station
    )
    current_route_options = choose_route_variants(current_candidates)

    if st.session_state.start_station == st.session_state.end_station:
        st.warning("Alege două stații diferite.")
        return

    if not current_route_options:
        st.error("Nu am găsit nicio rută pentru combinația selectată.")
        return

    current_labels = [route["label"] for route in current_route_options]

    if st.session_state.selected_label not in current_labels:
        st.session_state.selected_label = current_labels[0]

    selected_route = next(
        route for route in current_route_options
        if route["label"] == st.session_state.selected_label
    )

    hero_section(selected_route)
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    left_col, right_col = st.columns([1.0, 1.25], gap="large")

    with left_col:
        with st.form("planner_form", border=True):
            st.markdown(
                '<div class="planner-title">Selectează traseul</div>',
                unsafe_allow_html=True
            )
            st.markdown(
                '<div class="planner-subtitle">Alege stația de plecare, destinația și strategia de rutare.</div>',
                unsafe_allow_html=True
            )

            st.selectbox("Stație plecare", station_list, key="start_station")
            st.selectbox("Stație destinație", station_list, key="end_station")

            preview_candidates = find_candidate_routes(
                G,
                station_lines,
                st.session_state.start_station,
                st.session_state.end_station
            )
            preview_routes = choose_route_variants(preview_candidates)

            if st.session_state.start_station == st.session_state.end_station:
                st.warning("Alege două stații diferite.")
            elif not preview_routes:
                st.error("Nu există o rută disponibilă pentru această combinație.")
            else:
                preview_labels = [route["label"] for route in preview_routes]

                if st.session_state.selected_label not in preview_labels:
                    st.session_state.selected_label = preview_labels[0]

                st.radio("Varianta de rutare", preview_labels, key="selected_label")

            st.form_submit_button("🚇 Actualizează ruta")

        st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

        block_header("Ruta selectată", "Varianta activă, cu descompunerea costului total.")
        render_kpis(selected_route)
        render_route_card(selected_route, active=True)

    with right_col:
        block_header("Rută pe hartă", "Traseul selectat este evidențiat clar pentru vizibilitate maximă.")
        image = draw_route_on_map(MAP_PATH, selected_route)
        st.image(image, use_container_width=True)

        st.markdown(
            '<div class="map-note"><b>Legendă:</b> magenta = traseul selectat, verde = stația de plecare, roșu = stația de sosire.</div>',
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    st.markdown(
        f'''
        <div class="info-note">
            <b>Ipoteze de modelare:</b>
            așteptare inițială medie = {format_minutes(WAIT_INITIAL)} min,
            așteptare la transfer = {format_minutes(WAIT_TRANSFER)} min,
            staționare = {format_minutes(DWELL_PER_STOP)} min / segment.
            Programul real de circulație nu este inclus.
        </div>
        ''',
        unsafe_allow_html=True
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    block_header(
        "Compararea rutelor",
        "Toate variantele disponibile cu costurile și ora estimată de sosire."
    )
    render_variants_table(current_route_options, st.session_state.selected_label)


if __name__ == "__main__":
    main()