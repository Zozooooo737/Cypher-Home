# Page principale du dashboard (P7.1 à P7.4) : en-tête, bandeau hors ligne, surveillance, tuiles de mesure, fumée / gaz,
# réglages, évolution, journal, paramètres de l'écran, notifications. Session vérifiée à l'ouverture, à chaque rafraîchissement et à chaque action ; minuterie de 1 s pour
# l'état en mémoire, de 5 s pour la base (lectures dans un fil : une base lente ne bloque pas le serveur).
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from fastapi import Request
from fastapi.responses import RedirectResponse
from nicegui import app as nicegui_app, run, ui
from pymongo.errors import PyMongoError
from auth import COOKIE_NAME, auth_logout, auth_session_valid
from db.database import db_events, db_get_config, db_last_connection_event, db_last_measure
from events import events_board_status
from measures import measures_latest
from surveillance import surveillance_status
from dashboard.alarm import alarm_create, alarm_read
from dashboard.battery import battery_create
from dashboard.history import chart_create, journal_create
from dashboard.login import login_page
from dashboard.screen import screen_create
from dashboard.setpoint import setpoint_create
from dashboard.style import CSS, LOGO_SVG, PARAMS, clock, event_title, logo
from dashboard.tiles import mq2_create, mq2_update, tile_create, tile_update

STALE_SECONDS = 15
SMOKE_TYPES = ["smoke_gas", "smoke_gas_end"]
RECENT_EVENTS = 50
# Notifications (liste fixe, réduction n° 6) : type de bulle par événement ; pas de bulle pour la connexion (bandeau)
# ni pour config_changed (journal). Les bulles critiques restent affichées jusqu'à leur fermeture.
NOTIFY_TYPES = {
    "out_of_tolerance": "warning", "back_in_tolerance": "positive", "critical": "negative", "smoke_gas": "negative",
    "smoke_gas_end": "positive", "surveillance_on": "info", "surveillance_off": "info", "neutralized": "positive",
    "presence_detected": "warning", "intrusion": "negative", "pin_rejected": "warning",
}
STICKY_TYPES = ("critical", "smoke_gas", "intrusion")
# Ajouté à l'écran d'accueil de l'iPhone ou de l'iPad : ouvert comme une app (sans la barre de Safari), logo en icône
# (PNG 180 x 180 : iOS n'accepte pas le SVG pour cette icône).
APP_HEAD = ('<meta name="apple-mobile-web-app-capable" content="yes">'
            '<meta name="apple-mobile-web-app-status-bar-style" content="black">'
            '<meta name="apple-mobile-web-app-title" content="Cypher Home">'
            '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')


def home_page(request, db, client):
    token = request.cookies.get(COOKIE_NAME)
    if not auth_session_valid(token):
        return RedirectResponse("/login")
    data = {"measure": None, "config": None, "status": "", "last_id": None}
    # Un rafraîchissement à la fois (minuterie et changement de phase) : pas de bulle en double.
    refresh_lock = asyncio.Lock()

    def session_ok():
        if auth_session_valid(token):
            return True
        ui.navigate.to("/login")
        return False

    def logout():
        auth_logout(token)
        ui.navigate.to("/login")

    # Base : dernière mesure (mémoire, sinon base après un redémarrage du serveur), config, dernier événement fumée,
    # événements de la surveillance, derniers événements (notifications).
    def read():
        return (measures_latest() or db_last_measure(db), db_get_config(db), db_events(db, SMOKE_TYPES, 1),
                alarm_read(db), db_events(db, None, RECENT_EVENTS))

    # Bulle pour chaque événement plus récent que le dernier vu (ObjectId croissants : un seul processus écrit) ;
    # aucune pour ceux présents à l'ouverture de la page.
    def notify(recent):
        if data["last_id"] is not None:
            for event in sorted(recent, key=lambda e: e["_id"]):
                if event["_id"] > data["last_id"] and event["type"] in NOTIFY_TYPES:
                    sticky = event["type"] in STICKY_TYPES
                    ui.notify(event_title(event), type=NOTIFY_TYPES[event["type"]], position="top",
                              timeout=0 if sticky else 5000, close_button="Fermer" if sticky else False)
        data["last_id"] = max([data["last_id"] or ""] + [event["_id"] for event in recent])

    async def refresh():
        if not session_ok():
            return
        async with refresh_lock:
            try:
                measure, config, smoke, alarm, recent = await run.io_bound(read)
                await journal_refresh()
            except PyMongoError as error:
                print(f"[dashboard] base injoignable : {type(error).__name__}")
                return
            data["measure"], data["config"] = measure, config
            smoke_alert = bool(smoke) and smoke[0]["type"] == "smoke_gas"
            for param, tile in tiles.items():
                tile_update(tile, param, measure, config)
            mq2_update(mq2, measure, config, smoke_alert)
            battery_pct = (measure or {}).get("battery_pct")
            battery.set_visibility(battery_pct is not None)
            battery_text.set_text(f"{battery_pct} %")
            alarm_update(config["surveillance_enabled"], alarm)
            notify(recent)
            count = smoke_alert + (surveillance_status()["phase"] == "intrusion")
            count += sum(state == "critical" for state in (measure or {}).get("states", {}).values())
            alerts.set_visibility(count > 0)
            alerts_text.set_text(f"{count} alerte{'s' if count > 1 else ''}")

    # Mémoire : surveillance, statut de la carte et fraîcheur ; heure de la perte lue en base seulement quand le statut change.
    async def tick():
        if not session_ok():
            return
        await alarm_tick()
        measure = data["measure"]
        age = None if measure is None else int((datetime.now(timezone.utc) - measure["received_at"]).total_seconds())
        stale = age is not None and age > STALE_SECONDS
        tiles_box.classes(replace="tiles stale" if stale else "tiles")
        measure_text.set_text("" if measure is None else f"Mesuré à {clock(measure['measured_at'])}")
        online_ago.set_text("" if age is None else f"il y a {age} s")
        status = events_board_status()
        if status == data["status"]:
            return
        data["status"] = status
        # Hors ligne : pastille « Hors ligne · depuis » à la place de la pastille « En ligne », batterie masquée ; alertes toujours visibles.
        header.classes(replace="header" if status == "online" else "header offline")
        offline_since.set_text("")
        if status != "online":
            lost = await run.io_bound(db_last_connection_event, db)
            if lost is not None and lost["type"] == "connection_lost":
                offline_since.set_text(f"depuis {clock(lost['at'])}")

    battery_open = battery_create(db, session_ok)

    async def on_battery():
        if session_ok() and data["measure"] is not None and "battery_pct" in data["measure"]:
            await battery_open(data["measure"])

    with ui.element("header").classes("header") as header:
        with ui.element("div").classes("brand"):
            logo(34)
            ui.label("Cypher Home")
        with ui.element("span").classes("pill pill-bad alerts") as alerts:
            ui.icon("sym_o_warning")
            alerts_text = ui.label()
        with ui.element("button").classes("pill battery").props('aria-label="Détails de la batterie"').on(
                "click", on_battery) as battery:
            ui.icon("sym_o_battery_full")
            battery_text = ui.label()
            ui.icon("sym_o_chevron_right").classes("battery-more")
        with ui.element("div").classes("status").props("role=status"):
            with ui.element("span").classes("pill pill-ok online"):
                with ui.element("span").classes("lead part"):
                    ui.icon("sym_o_wifi")
                    ui.label("En ligne")
                measure_text = ui.label().classes("part")
                online_ago = ui.label().classes("part")
            with ui.element("span").classes("pill pill-bad offline-pill"):
                with ui.element("span").classes("lead part"):
                    ui.icon("sym_o_wifi_off")
                    ui.label("Hors ligne")
                offline_since = ui.label().classes("part")
        with ui.element("button").classes("icon-btn logout").props('aria-label="Se déconnecter"').on("click", logout):
            ui.icon("sym_o_logout")
    with ui.element("main").classes("main"):
        with ui.element("div").classes("left"):
            alarm_tick, alarm_update, photo_open = alarm_create(db, client, session_ok, refresh)
            setpoint_open = setpoint_create(db, client, session_ok, refresh)

            # Réglage ouvert avec la dernière config et la dernière mesure lues (rien avant la 1re lecture).
            def on_setpoint(target):
                if data["config"] is not None:
                    setpoint_open(target, data["config"], data["measure"])
            with ui.element("div").classes("tiles") as tiles_box:
                tiles = {param: tile_create(param, on_setpoint) for param in PARAMS}
            mq2 = mq2_create(on_setpoint)
            chart_create(db)
        screen_open = screen_create(db, client, session_ok, refresh)

        # Fenêtre « Paramètres » ouverte avec la dernière config lue (rien avant la 1re lecture).
        def on_settings():
            if data["config"] is not None:
                screen_open(data["config"])
        journal_refresh = journal_create(db, photo_open, on_settings)

    ui.timer(1, tick)
    ui.timer(5, refresh)


# Branche le dashboard sur l'application FastAPI du serveur (même processus, port 8000), après ses routes.
def dashboard_start(app, db, client):
    ui.add_css(CSS, shared=True)
    ui.add_head_html(APP_HEAD, shared=True)
    nicegui_app.add_static_file(local_file=Path(__file__).parent / "apple-touch-icon.png", url_path="/apple-touch-icon.png")
    ui.page("/login")(login_page)

    @ui.page("/")
    def home(request: Request):
        return home_page(request, db, client)

    ui.run_with(app, title="Cypher Home", dark=True, language="fr", favicon=LOGO_SVG.format(size=24))
