# Historique (P7.4) : graphique « Évolution » (ui.echart) et journal des événements, avec la fenêtre « Voir tout »
# (30 jours, durée de conservation de la base). Lectures en base dans un fil ; textes affichés par ui.label seulement.
import math
from datetime import datetime, timedelta, timezone
from nicegui import run, ui
from config import RANGES
from db.database import db_events, db_get_config, db_measures_between
from dashboard.style import PARAMS, PARIS, SLEEP_MODE_NAMES, clock, event_title, fmt, sleep_text

PERIODS = {"1 h": timedelta(hours=1), "24 h": timedelta(days=1), "7 j": timedelta(days=7)}
CHART_SECONDS = 30
JOURNAL_LIMIT = 30
PAGE = 50
FILTERS = {
    "Tous": None,
    "Alertes": ["intrusion", "critical", "smoke_gas"],
    "Sécurité": ["surveillance_on", "surveillance_off", "presence_detected", "neutralized", "intrusion", "pin_rejected"],
    "Environnement": ["out_of_tolerance", "back_in_tolerance", "critical", "smoke_gas", "smoke_gas_end"],
    "Système": ["connection_lost", "connection_restored", "config_changed"],
}
SOURCES = {"board": "prototype", "dashboard": "tableau de bord", "server": "serveur"}
# Icône (None = celle du paramètre) et couleur de chaque type d'événement.
LOOKS = {
    "out_of_tolerance": (None, "yellow"), "back_in_tolerance": (None, "green"), "critical": (None, "red"),
    "smoke_gas": ("sym_o_local_fire_department", "red"), "smoke_gas_end": ("sym_o_local_fire_department", "green"),
    "surveillance_on": ("sym_o_shield", "orange"), "surveillance_off": ("sym_o_shield", "grey"),
    "neutralized": ("sym_o_check", "green"), "presence_detected": ("sym_o_photo_camera", "yellow"),
    "intrusion": ("sym_o_warning", "red"), "pin_rejected": ("sym_o_lock", "red"),
    "connection_lost": ("sym_o_wifi_off", "red"), "connection_restored": ("sym_o_wifi", "green"),
    "config_changed": ("sym_o_edit", "blue"),
}
PHOTO_TITLES = {"surveillance_on": "Photo d'activation", "presence_detected": "Image de détection"}
FIELD_NAMES = {"setpoint": "consigne", "tolerance": "tolérance", "critical_low": "critique bas",
               "critical_high": "critique haut", "mq2_alert": "seuil d'alerte", "mq2_release": "fin d'alerte",
               "screen_sleep_s": "veille", "screen_sleep_mode": "en veille", "eco_mode": "mode environnement",
               "intrusion": "courriel intrusion", "smoke_gas": "courriel fumée / gaz", "critical": "courriel seuil critique"}
DAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
          "novembre", "décembre")


def number(value):
    return "—" if value is None else fmt(value)


# Valeur d'un réglage dans le journal ; réglages de l'écran (P6.6) et courriels (P7.5) en mots.
def setting_text(field, value):
    if type(value) is bool:
        return "activé" if value else "désactivé"
    if field == "screen_sleep_mode":
        return SLEEP_MODE_NAMES.get(value, "—")
    if field == "screen_sleep_s":
        return sleep_text(value)
    return number(value)


# Sous-titre : heure (sauf dans « Voir tout », où elle est à gauche), source, valeur avec son unité ou réglage modifié.
def event_info(event, with_time):
    param = PARAMS.get(event.get("param"))
    unit = f" {param['unit']}" if param else ""
    parts = ([clock(event["at"])] if with_time else []) + [SOURCES.get(event.get("source"), "")]
    if event.get("value") is not None:
        parts.append(fmt(event["value"], param["digits"]) + unit if param else fmt(event["value"], 0))
    details = event.get("details")
    if event["type"] == "config_changed" and isinstance(details, dict):
        field = details["field"]
        parts.append(f"{FIELD_NAMES.get(field, '')} {setting_text(field, details['old'])} → "
                     f"{setting_text(field, details['new'])}{unit}")
    return " · ".join(parts)


def event_row(event, photo_open, time_left=False):
    icon, color = LOOKS[event["type"]]
    param = PARAMS.get(event.get("param"))
    alert = " ev-alert" if event["type"] in FILTERS["Alertes"] else ""
    with ui.element("li").classes("ev" + alert):
        if time_left:
            ui.label(clock(event["at"])).classes("ev-time")
        with ui.element("span").classes(f"ev-icon ev-{color}"):
            ui.icon(icon or (param["icon"] if param else "sym_o_info"))
        with ui.element("div").classes("ev-text"):
            ui.label(event_title(event)).classes("ev-title")
            ui.label(event_info(event, not time_left)).classes("ev-sub")
        image_id = event.get("image_id")
        if image_id:
            title = f"{PHOTO_TITLES.get(event['type'], '')} · {clock(event['at'])}"
            with ui.element("button").classes("thumb").on("click", lambda: photo_open(image_id, title)):
                ui.image(f"/api/images/{image_id}").props("fit=cover")


def day_label(moment):
    day, today = moment.astimezone(PARIS).date(), datetime.now(PARIS).date()
    if day == today:
        return "Aujourd'hui"
    if day == today - timedelta(days=1):
        return "Hier"
    return f"{DAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]}"


# Groupe de boutons dont un seul est choisi (filtres, paramètre, période) ; on_select(nom) au clic.
def choices_create(names, css, on_select, dots=None):
    buttons = {}
    for name in names:
        with ui.element("button").classes(css).on("click", lambda n=name: on_select(n)) as buttons[name]:
            if dots:
                ui.element("span").classes("dot").style(f"color:{dots[name]}")
            ui.label(name)
    return buttons


def choices_set(buttons, css, current):
    for name, button in buttons.items():
        button.classes(replace=f"{css} on" if name == current else css)


# Graphique : courbe du paramètre choisi (couleur d'accent, échantillonnage lttb), plage conforme en bande verte,
# consigne en pointillés verts, seuils critiques s'ils sont dans l'échelle ; données relues toutes les 30 s.
def chart_create(db):
    st = {"param": "temperature", "period": "1 h"}
    names = {p["name"]: param for param, p in PARAMS.items()}

    def read():
        now = datetime.now(timezone.utc)
        return db_measures_between(db, now - PERIODS[st["period"]], now), db_get_config(db)

    # Résultat ignoré si le paramètre ou la période a changé pendant la lecture.
    async def chart_refresh():
        param, period, p = st["param"], st["period"], PARAMS[st["param"]]
        measures, config = await run.io_bound(read)
        if (param, period) != (st["param"], st["period"]):
            return
        points = [[int(m["measured_at"].timestamp() * 1000), m[p["key"]]] for m in measures if m.get(p["key"]) is not None]
        setting = config["params"][param]
        setpoint, tolerance = setting["setpoint"], setting["tolerance"]
        minimum, maximum = RANGES[param]
        band = [] if setpoint is None else [max(setpoint - tolerance, minimum), min(setpoint + tolerance, maximum)]
        values = [value for _, value in points] + band
        low, high = (math.floor(min(values)) - 1, math.ceil(max(values)) + 1) if values else (0, 1)
        criticals = [c for c in (setting["critical_low"], setting["critical_high"]) if c is not None and low <= c <= high]
        options = chart.options
        options["yAxis"].update(min=low, max=high)
        options["tooltip"][":valueFormatter"] = f'v => v.toFixed({p["digits"]}).replace(".", ",") + " {p["unit"]}"'
        series = options["series"][0]
        series.update(name=p["name"], data=points, lineStyle={"color": p["accent"], "width": 2}, itemStyle={"color": p["accent"]})
        series["markArea"]["data"] = [[{"yAxis": band[0]}, {"yAxis": band[1]}]] if band else []
        series["markLine"]["data"] = ([{"yAxis": setpoint, "lineStyle": {"color": "#53c556", "type": "dashed"}}] if band else []) + [
            {"yAxis": c, "lineStyle": {"color": "#ff7b72", "type": "dashed"}} for c in criticals]
        chart.update()
        legend.set_visibility(bool(band))

    async def select(key, value):
        st[key] = value
        choices_set(param_buttons, "seg", PARAMS[st["param"]]["name"])
        choices_set(period_buttons, "seg", st["period"])
        await chart_refresh()

    with ui.element("section").classes("card chart-card"):
        with ui.element("div").classes("chart-head"):
            ui.label("Évolution").classes("h2")
            with ui.element("div").classes("legend") as legend:
                with ui.element("span"):
                    ui.element("span").classes("swatch")
                    ui.label("Plage conforme")
                with ui.element("span"):
                    ui.element("span").classes("dash")
                    ui.label("Consigne")
            with ui.element("div").classes("segments"):
                with ui.element("div").classes("segment seg-params"):
                    param_buttons = choices_create(names, "seg", lambda n: select("param", names[n]),
                                                   {p["name"]: p["accent"] for p in PARAMS.values()})
                with ui.element("div").classes("segment seg-periods"):
                    period_buttons = choices_create(PERIODS, "seg", lambda n: select("period", n))
        chart = ui.echart({
            "animation": False, "backgroundColor": "transparent", "grid": {"left": 48, "right": 16, "top": 16, "bottom": 28},
            "tooltip": {"trigger": "axis"},
            "xAxis": {"type": "time", "axisLabel": {"color": "#8b949e", "hideOverlap": True},
                      "axisLine": {"lineStyle": {"color": "#3d444d"}}, "splitLine": {"show": False}},
            "yAxis": {"type": "value", "axisLabel": {"color": "#8b949e"}, "splitLine": {"lineStyle": {"color": "#262d36"}}},
            "series": [{"type": "line", "showSymbol": False, "sampling": "lttb", "data": [],
                        "markArea": {"silent": True, "itemStyle": {"color": "rgba(83,197,86,.10)"}, "data": []},
                        "markLine": {"silent": True, "symbol": "none", "label": {"show": False}, "data": []}}],
        }).classes("chart")
    choices_set(param_buttons, "seg", PARAMS[st["param"]]["name"])
    choices_set(period_buttons, "seg", st["period"])
    ui.timer(CHART_SECONDS, chart_refresh)


# Journal : derniers événements du filtre choisi (relus à chaque rafraîchissement de 5 s, liste refaite seulement
# s'ils ont changé) ; « Voir tout » : 30 jours regroupés par jour, 50 de plus à chaque « Plus anciens ».
# Bouton « Paramètres » sous le journal : fenêtre « Paramètres » (écran P6.6, courriels P7.5).
def journal_create(db, photo_open, settings_open):
    st = {"filter": "Tous", "all_filter": "Tous", "shown": None, "loaded": []}

    # Liste refaite seulement si elle a changé, et si le filtre n'a pas changé pendant la lecture.
    async def journal_refresh():
        name = st["filter"]
        events = await run.io_bound(db_events, db, FILTERS[name], JOURNAL_LIMIT)
        shown = [(event["_id"], event.get("image_id")) for event in events]
        if name == st["filter"] and shown != st["shown"]:
            st["shown"] = shown
            card_list.clear()
            with card_list:
                for event in events:
                    event_row(event, photo_open)

    async def card_filter(name):
        st["filter"], st["shown"] = name, None
        choices_set(card_chips, "chip", name)
        await journal_refresh()

    async def all_load(more):
        last = st["loaded"][-1] if more and st["loaded"] else None
        page = await run.io_bound(db_events, db, FILTERS[st["all_filter"]], PAGE, last and (last["at"], last["_id"]))
        st["loaded"] = (st["loaded"] if more else []) + page
        all_list.clear()
        day = None
        with all_list:
            for event in st["loaded"]:
                if day_label(event["at"]) != day:
                    day = day_label(event["at"])
                    ui.label(day).classes("day")
                event_row(event, photo_open, time_left=True)
        older.set_visibility(len(page) == PAGE)

    async def all_filter(name):
        st["all_filter"] = name
        choices_set(all_chips, "chip", name)
        await all_load(False)

    async def all_open():
        all_dialog.open()
        await all_filter(st["filter"])

    with ui.element("aside").classes("aside"):
        with ui.element("section").classes("card journal"):
            ui.label("Événements").classes("h2")
            with ui.element("div").classes("chips"):
                card_chips = choices_create(FILTERS, "chip", card_filter)
            card_list = ui.element("ol").classes("ev-list")
            with ui.element("button").classes("btn btn-grey").on("click", all_open):
                ui.label("Voir tout")
        with ui.element("button").classes("btn btn-grey settings-btn").on("click", settings_open):
            ui.icon("sym_o_settings")
            ui.label("Paramètres")
    with ui.dialog() as all_dialog, ui.element("div").classes("all-card"):
        with ui.element("div").classes("photo-head"):
            ui.label("Événements · 30 jours")
            with ui.element("button").classes("close-btn").props('aria-label="Fermer"').on("click", all_dialog.close):
                ui.icon("sym_o_close")
        with ui.element("div").classes("chips"):
            all_chips = choices_create(FILTERS, "chip", all_filter)
        all_list = ui.element("ol").classes("ev-list all-list")
        with ui.element("button").classes("btn btn-grey").on("click", lambda: all_load(True)) as older:
            ui.label("Plus anciens")
    choices_set(card_chips, "chip", st["filter"])
    return journal_refresh
