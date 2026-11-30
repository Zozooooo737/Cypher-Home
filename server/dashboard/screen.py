# Fenêtre « Paramètres » : section « Écran » (P6.6, BONUS : F16 veille, F17 mode « respect de l'environnement ») et
# section « Courriels » (P7.5, BONUS : une case par type de courriel d'alerte).
# Mode environnement actif : délai et mode grisés, affichés avec les valeurs que la carte applique (5 s, éteint) ;
# les valeurs choisies sont gardées et enregistrées telles quelles.
# L'enregistrement revérifie la session, puis le serveur revalide, écrit la config, journalise et la republie.
from nicegui import run, ui
from config import NOTIFY_FIELDS, SLEEP_DELAYS, config_save
from dashboard.style import SLEEP_MODE_NAMES, sleep_text

ECO_VALUES = (5, "off")
# Cases des courriels : libellé et icône, dans l'ordre de NOTIFY_FIELDS.
NOTIFY_ROWS = {"intrusion": ("Intrusion", "sym_o_warning"), "smoke_gas": ("Fumée / gaz", "sym_o_local_fire_department"),
               "critical": ("Seuil critique", "sym_o_error")}


def screen_create(db, client, session_ok, refresh):
    st = {"kept": None}

    # Mode environnement actif : réglages grisés, valeurs de la carte.
    def eco_render():
        on = eco.value
        delay.value, mode.value = ECO_VALUES if on else st["kept"]
        for row, select in ((delay_row, delay), (mode_row, mode)):
            row.classes(add="muted") if on else row.classes(remove="muted")
            select.set_enabled(not on)

    # Activation : valeurs choisies gardées avant d'afficher celles de la carte.
    def eco_change():
        if eco.value:
            st["kept"] = (delay.value, mode.value)
        eco_render()

    async def save():
        if not session_ok():
            return
        sleep_s, sleep_mode = st["kept"] if eco.value else (delay.value, mode.value)
        values = {"screen_sleep_s": sleep_s, "screen_sleep_mode": sleep_mode, "eco_mode": eco.value}
        notify = {field: boxes[field].value for field in NOTIFY_FIELDS}
        if (await run.io_bound(config_save, client, db, "screen", values, "dashboard")
                and await run.io_bound(config_save, client, db, "notify_email", notify, "dashboard")):
            dialog.close()
            ui.notify("Réglage enregistré", type="positive", position="top")
            await refresh()
        else:
            ui.notify("Réglage refusé", type="negative", position="top")

    def screen_open(config):
        delay.value, mode.value = st["kept"] = (config["screen_sleep_s"], config["screen_sleep_mode"])
        eco.value = config["eco_mode"]
        for field in NOTIFY_FIELDS:
            boxes[field].value = config["notify_email"][field]
        eco_render()
        dialog.open()

    with ui.dialog() as dialog, ui.element("div").classes("set-card screen-card").style(
            "--accent:#c9d1d9;--tint:rgba(139,148,158,.15)"):
        with ui.element("div").classes("set-head"):
            with ui.element("div").classes("set-title"):
                with ui.element("span").classes("tile-icon"):
                    ui.icon("sym_o_settings")
                ui.label("Paramètres")
            with ui.element("button").classes("close-btn").props('aria-label="Fermer"').on("click", dialog.close):
                ui.icon("sym_o_close")
        ui.label("Écran").classes("set-section")
        with ui.element("div").classes("set-rows"):
            with ui.element("div").classes("set-row"):
                with ui.element("span").classes("set-label"):
                    ui.icon("sym_o_eco").style("color:#53c556")
                    ui.label("Mode respect de l'environnement")
                eco = ui.switch(on_change=eco_change).props("color=green")
            with ui.element("div").classes("set-row") as delay_row:
                with ui.element("span").classes("set-label"):
                    ui.icon("sym_o_bedtime").style("color:#c9d1d9")
                    ui.label("Mise en veille après")
                delay = ui.select({s: sleep_text(s).capitalize() for s in SLEEP_DELAYS}).props(
                    "outlined dense options-dark popup-content-class=set-menu behavior=menu").classes("set-select")
            with ui.element("div").classes("set-row") as mode_row:
                with ui.element("span").classes("set-label"):
                    ui.icon("sym_o_brightness_low").style("color:#c9d1d9")
                    ui.label("En veille")
                mode = ui.select({key: name.capitalize() for key, name in SLEEP_MODE_NAMES.items()}).props(
                    "outlined dense options-dark popup-content-class=set-menu behavior=menu").classes("set-select")
        ui.label("Courriels d'alerte").classes("set-section")
        boxes = {}
        with ui.element("div").classes("set-rows"):
            for field in NOTIFY_FIELDS:
                name, icon = NOTIFY_ROWS[field]
                with ui.element("div").classes("set-row"):
                    with ui.element("span").classes("set-label"):
                        ui.icon(icon).style("color:#c9d1d9")
                        ui.label(name)
                    boxes[field] = ui.checkbox().props(f'dark color=blue aria-label="Courriel : {name}"')
        with ui.element("div").classes("set-foot"):
            with ui.element("div").classes("set-buttons"):
                with ui.element("button").classes("btn btn-ghost").on("click", dialog.close):
                    ui.label("Annuler")
                with ui.element("button").classes("btn btn-blue").on("click", save):
                    ui.label("Enregistrer")
    return screen_open
