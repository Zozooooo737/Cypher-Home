# Page principale du dashboard (P7.1) : en-tête, bandeau hors ligne, tuiles de mesure, ligne fumée / gaz.
# Session vérifiée à l'ouverture, à chaque rafraîchissement et à chaque action ; minuterie de 1 s pour l'état en
# mémoire, de 5 s pour la base (lectures dans un fil : une base lente ne bloque pas le serveur).
from datetime import datetime, timezone
from fastapi import Request
from fastapi.responses import RedirectResponse
from nicegui import run, ui
from pymongo.errors import PyMongoError
from auth import COOKIE_NAME, auth_logout, auth_session_valid
from db.database import db_events, db_get_config, db_last_connection_event, db_last_measure
from events import events_board_status
from measures import measures_latest
from dashboard.login import login_page
from dashboard.style import CSS, LOGO_SVG, PARAMS, clock, logo
from dashboard.tiles import mq2_create, mq2_update, tile_create, tile_update

STALE_SECONDS = 15
SMOKE_TYPES = ["smoke_gas", "smoke_gas_end"]


def home_page(request, db):
    token = request.cookies.get(COOKIE_NAME)
    if not auth_session_valid(token):
        return RedirectResponse("/login")
    data = {"measure": None, "status": ""}

    def session_ok():
        if auth_session_valid(token):
            return True
        ui.navigate.to("/login")
        return False

    def logout():
        auth_logout(token)
        ui.navigate.to("/login")

    with ui.element("header").classes("header"):
        with ui.element("div").classes("brand"):
            logo(34)
            ui.label("Cypher Home")
        with ui.element("div").classes("header-right"):
            with ui.element("span").classes("pill pill-bad") as alerts:
                ui.icon("sym_o_warning")
                alerts_text = ui.label()
            with ui.element("span").classes("pill") as online:
                ui.element("span").classes("dot")
                online_text = ui.label()
                online_ago = ui.label().classes("ago")
            with ui.element("button").classes("icon-btn").props('aria-label="Se déconnecter"').on("click", logout):
                ui.icon("sym_o_logout")
    with ui.element("main").classes("main"):
        with ui.element("div").classes("banner").props("role=status") as banner:
            ui.icon("sym_o_wifi_off")
            with ui.element("div"):
                banner_text = ui.label().classes("banner-title")
                ui.label("Les commandes partiront à la reconnexion.").classes("banner-sub")
        with ui.element("div").classes("left"):
            with ui.element("div").classes("section-head"):
                ui.label("Mesures").classes("h2")
                with ui.element("span").classes("fresh") as fresh:
                    ui.icon("sym_o_schedule")
                    fresh_text = ui.label()
                    ui.element("span").classes("dot")
            with ui.element("div").classes("tiles") as tiles_box:
                tiles = {param: tile_create(param) for param in PARAMS}
            mq2 = mq2_create()

    # Base : dernière mesure (mémoire, sinon base après un redémarrage du serveur), config, dernier événement fumée.
    def read():
        return measures_latest() or db_last_measure(db), db_get_config(db), db_events(db, SMOKE_TYPES, 1)

    async def refresh():
        if not session_ok():
            return
        try:
            measure, config, smoke = await run.io_bound(read)
        except PyMongoError as error:
            print(f"[dashboard] base injoignable : {type(error).__name__}")
            return
        data["measure"] = measure
        smoke_alert = bool(smoke) and smoke[0]["type"] == "smoke_gas"
        for param, tile in tiles.items():
            tile_update(tile, param, measure, config)
        mq2_update(mq2, measure, config, smoke_alert)
        count = smoke_alert + sum(state != "ok" for state in (measure or {}).get("states", {}).values())
        alerts.set_visibility(count > 0)
        alerts_text.set_text(f"{count} alerte{'s' if count > 1 else ''}")

    # Mémoire : statut de la carte et fraîcheur ; heure de la perte lue en base seulement quand le statut change.
    async def tick():
        if not session_ok():
            return
        measure = data["measure"]
        age = None if measure is None else int((datetime.now(timezone.utc) - measure["received_at"]).total_seconds())
        stale = age is not None and age > STALE_SECONDS
        tiles_box.classes(replace="tiles stale" if stale else "tiles")
        fresh.classes(replace="fresh stale" if stale else "fresh")
        fresh_text.set_text("" if measure is None else f"il y a {age} s" if stale else f"Relevées à {clock(measure['measured_at'])}")
        status = events_board_status()
        online_ago.set_text(f"· il y a {age} s" if status == "online" and age is not None else "")
        if status == data["status"]:
            return
        data["status"] = status
        online.classes(replace="pill pill-ok" if status == "online" else "pill pill-bad")
        online_text.set_text("En ligne" if status == "online" else "Hors ligne")
        banner.set_visibility(status != "online")
        banner_text.set_text("Hors ligne")
        if status != "online":
            lost = await run.io_bound(db_last_connection_event, db)
            if lost is not None and lost["type"] == "connection_lost":
                banner_text.set_text(f"Hors ligne depuis {clock(lost['at'])}")

    ui.timer(1, tick)
    ui.timer(5, refresh)


# Branche le dashboard sur l'application FastAPI du serveur (même processus, port 8000), après ses routes.
def dashboard_start(app, db):
    ui.add_css(CSS, shared=True)
    ui.page("/login")(login_page)

    @ui.page("/")
    def home(request: Request):
        return home_page(request, db)

    ui.run_with(app, title="Cypher Home", dark=True, language="fr", favicon=LOGO_SVG.format(size=24))
