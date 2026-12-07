# Fenêtre « Batterie » (jauge MAX17048, N7) ouverte par la pastille du header : pourcentage et jauge, état lu sur la
# vitesse de charge de la puce (positive = en charge), tension, heure de mesure, puis courbe du pourcentage sur la période.
from datetime import datetime, timezone
from nicegui import run, ui
from db.database import db_measures_between
from dashboard.history import PERIODS, choices_create, choices_set
from dashboard.style import clock, fmt

ACCENT = "#39c5cf"


def battery_state(rate):
    if rate > 0:
        return "En charge"
    if rate < 0:
        return "En décharge"
    return "Stable"


def battery_create(db, session_ok):
    st = {"period": "24 h"}

    def read():
        now = datetime.now(timezone.utc)
        return db_measures_between(db, now - PERIODS[st["period"]], now)

    # Résultat ignoré si la période a changé pendant la lecture.
    async def chart_refresh():
        period = st["period"]
        measures = await run.io_bound(read)
        if period != st["period"] or not session_ok():
            return
        chart.options["series"][0]["data"] = [[int(m["measured_at"].timestamp() * 1000), m["battery_pct"]]
                                              for m in measures if m.get("battery_pct") is not None]
        chart.update()

    async def select(period):
        st["period"] = period
        choices_set(period_buttons, "seg", period)
        await chart_refresh()

    async def battery_open(measure):
        pct = measure["battery_pct"]
        value.set_text(f"{pct} %")
        fill.style(f"width:{pct}%")
        rate = measure.get("battery_rate_pct_h")
        state_row.set_visibility(rate is not None)
        if rate is not None:
            state.set_text(f"{battery_state(rate)} · {fmt(rate, 1)} %/h")
        voltage_row.set_visibility("battery_v" in measure)
        voltage.set_text(f"{fmt(measure.get('battery_v', 0), 2)} V")
        measured.set_text(clock(measure["measured_at"]))
        dialog.open()
        await chart_refresh()

    def row(icon, name):
        with ui.element("div").classes("set-row battery-row") as element:
            with ui.element("span").classes("set-label"):
                ui.icon(icon).style("color:#c9d1d9")
                ui.label(name)
            label = ui.label().classes("battery-detail")
        return element, label

    with ui.dialog() as dialog, ui.element("div").classes("set-card battery-card").style(
            f"--accent:{ACCENT};--tint:rgba(57,197,207,.15)"):
        with ui.element("div").classes("set-head"):
            with ui.element("div").classes("set-title"):
                with ui.element("span").classes("tile-icon"):
                    ui.icon("sym_o_battery_full")
                ui.label("Batterie")
            with ui.element("button").classes("close-btn").props('aria-label="Fermer"').on("click", dialog.close):
                ui.icon("sym_o_close")
        value = ui.label().classes("battery-value")
        with ui.element("div").classes("battery-bar"):
            fill = ui.element("div").classes("battery-fill")
        with ui.element("div").classes("set-rows"):
            state_row, state = row("sym_o_bolt", "État")
            voltage_row, voltage = row("sym_o_electric_meter", "Tension")
            _, measured = row("sym_o_schedule", "Mesuré à")
        with ui.element("div").classes("chart-head"):
            ui.label("Évolution").classes("set-section battery-section")
            with ui.element("div").classes("segment seg-periods battery-periods"):
                period_buttons = choices_create(PERIODS, "seg", select)
        chart = ui.echart({
            "animation": False, "backgroundColor": "transparent", "grid": {"left": 40, "right": 12, "top": 12, "bottom": 28},
            "tooltip": {"trigger": "axis", ":valueFormatter": 'v => v + " %"'},
            "xAxis": {"type": "time", "axisLabel": {"color": "#8b949e", "hideOverlap": True},
                      "axisLine": {"lineStyle": {"color": "#3d444d"}}, "splitLine": {"show": False}},
            "yAxis": {"type": "value", "min": 0, "max": 100, "axisLabel": {"color": "#8b949e"},
                      "splitLine": {"lineStyle": {"color": "#262d36"}}},
            "series": [{"type": "line", "name": "Batterie", "showSymbol": False, "sampling": "lttb", "data": [],
                        "lineStyle": {"color": ACCENT, "width": 2}, "itemStyle": {"color": ACCENT},
                        "areaStyle": {"color": "rgba(57,197,207,.12)"}}],
        }).classes("battery-chart")
    choices_set(period_buttons, "seg", st["period"])
    return battery_open
