# Surveillance dans le dashboard (P7.2) : carte à 4 états, armement, fenêtre du PIN, alerte d'intrusion, photo agrandie.
# Armement et PIN par les fonctions du serveur (surveillance.py, source dashboard). Le PIN reste en mémoire du serveur :
# jamais affiché ni écrit en console, effacé après chaque envoi et à chaque ouverture ou fermeture de la fenêtre.
import math
from datetime import datetime, timezone
from nicegui import run, ui
from db.database import db_events
from surveillance import DELAY_SECONDS, surveillance_arm, surveillance_pin, surveillance_status
from dashboard.style import buzzer_create, buzzer_set, clock, led_create, led_set

SWITCH_TYPES = ["surveillance_on", "surveillance_off", "neutralized"]
DETECTION_TYPES = ["presence_detected", "intrusion"]
IMAGE_WAIT_SECONDS = 20
WAITING_TEXT = "Image en cours de réception"
# État affiché : icône, texte, bouton (texte, icône, couleur), voyant orange et buzzer (comme sur la carte, P6.3).
STATES = {
    "inactive": ("sym_o_shield", "Inactive", "Activer", "sym_o_shield", "btn-blue", "off", "off"),
    "armed": ("sym_o_verified_user", "Armée", "Désactiver", "sym_o_lock", "btn-grey", "on", "off"),
    "delay": ("sym_o_photo_camera", "Présence détectée", "Saisir le PIN", "sym_o_lock", "btn-blue", "blink", "beep"),
    "intrusion": ("sym_o_warning", "Intrusion", "Saisir le PIN", "sym_o_lock", "btn-red", "on", "alarm"),
}
# Clavier en croix du prototype : haut = 1, droite = 2, bas = 3, gauche = 4, centre = valider.
PAD = [None, ("1", "Haut, 1"), None, ("4", "Gauche, 4"), "ok", ("2", "Droite, 2"), None, ("3", "Bas, 3"), None]


# Lecture en base (dans le fil de lecture du dashboard) : dernier armement ou désarmement, dernières détection et intrusion.
def alarm_read(db):
    return db_events(db, SWITCH_TYPES, 1), db_events(db, DETECTION_TYPES, 2)


def signals_create():
    with ui.element("span").classes("signals"):
        return buzzer_create(), led_create("orange")


def signals_set(signals, state):
    buzzer_set(signals[0], STATES[state][6])
    led_set(signals[1], "orange", STATES[state][5])


# Vignette cliquable : image si image_id, sinon le texte donné ; masquée sans les deux.
def thumb_create(photo_open):
    thumb = {"id": None, "title": ""}
    with ui.element("button").classes("thumb empty").on("click", lambda: photo_open(thumb["id"], thumb["title"])) as thumb["button"]:
        thumb["image"] = ui.image().props("fit=cover")
        thumb["text"] = ui.label().classes("thumb-text")
        with ui.element("span").classes("thumb-zoom"):
            ui.icon("sym_o_open_in_full")
    return thumb


def thumb_set(thumb, image_id, title="", text=""):
    thumb["id"], thumb["title"] = image_id, title
    thumb["button"].set_visibility(image_id is not None or text != "")
    thumb["text"].set_text(text)
    # Ajout ou retrait de « empty » seulement : replace effacerait la classe hidden posée par set_visibility().
    if image_id:
        thumb["button"].classes(remove="empty")
        thumb["image"].set_source(f"/api/images/{image_id}")
    else:
        thumb["button"].classes(add="empty")


# Crée la carte et les fenêtres ; renvoie la mise à jour de chaque seconde (état en mémoire), celle des 5 s (base)
# et l'ouverture de la photo agrandie (aussi utilisée par le journal).
def alarm_create(db, client, session_ok, refresh):
    st = {"phase": "", "enabled": False, "switch": None, "presence": None, "intrusion": None, "waiting": False}
    pin = []

    def state_now():
        if st["phase"] in ("delay", "intrusion"):
            return st["phase"]
        return "armed" if st["enabled"] else "inactive"

    # Photo d'activation ou de détection attendue pendant 20 s après son événement (ou tant qu'il n'est pas en base),
    # relue chaque seconde ; ensuite « Image indisponible » (envoi en échec, P6.4).
    def image_text(image_id, event):
        if image_id:
            return ""
        if event is None or (datetime.now(timezone.utc) - event["at"]).total_seconds() < IMAGE_WAIT_SECONDS:
            return WAITING_TEXT
        return "Image indisponible"

    # Intrusion gardée seulement si elle suit la dernière détection (sinon : celle d'un cycle précédent).
    def detection_set(detection):
        st["presence"] = next((e for e in detection if e["type"] == "presence_detected"), None)
        intrusion = next((e for e in detection if e["type"] == "intrusion"), None)
        st["intrusion"] = intrusion if intrusion and (st["presence"] is None or intrusion["at"] > st["presence"]["at"]) else None

    def render():
        state = state_now()
        icon, text, button, button_icon, color, _, _ = STATES[state]
        card.classes(replace=f"card surv surv-{state}")
        card_icon.set_name(icon)
        card_state.set_text(text)
        action.classes(replace=f"btn {color}")
        action_icon.set_name(button_icon)
        action_text.set_text(button)
        for signals in (card_signals, pin_signals, alert_signals):
            signals_set(signals, state)
        switch, presence, intrusion = st["switch"], st["presence"], st["intrusion"]
        armed = switch if switch and switch["type"] == "surveillance_on" else None
        sub = ""
        if state == "inactive" and switch and not armed:
            sub = f"depuis {clock(switch['at'])[:5]}"
        elif state == "armed" and armed:
            sub = f"depuis {clock(armed['at'])[:5]}"
        elif state == "intrusion" and intrusion:
            sub = f"à {clock(intrusion['at'])}"
        card_sub.set_text(sub)
        card_sub.set_visibility(state != "delay")
        countdown.set_visibility(state == "delay")
        pin_head.set_visibility(state == "delay")
        arming_id = armed and armed.get("image_id")
        detection_id = presence and presence.get("image_id")
        detection_title = f"Image de détection · {clock(presence['at'])}" if presence else ""
        detection_text = image_text(detection_id, intrusion)
        if state == "armed":
            thumb_set(card_thumb, arming_id, f"Photo d'activation · {clock(armed['at'])}" if armed else "", image_text(arming_id, armed))
        elif state == "intrusion":
            thumb_set(card_thumb, detection_id, detection_title, detection_text)
        else:
            thumb_set(card_thumb, None)
        st["waiting"] = card_thumb["text"].text == WAITING_TEXT
        thumb_set(alert_thumb, detection_id, detection_title, detection_text)
        alert_time.set_text(clock(intrusion["at"]) if intrusion else "")
        presence_time.set_text(clock(presence["at"]) if presence else "")
        if state == "inactive":
            pin_dialog.close()

    def alarm_update(enabled, data):
        switch, detection = data
        st["enabled"] = enabled
        st["switch"] = switch[0] if switch else None
        detection_set(detection)
        render()

    # Changement de phase : fenêtre du PIN ouverte au délai, alerte à l'intrusion, tout fermé au retour en idle.
    async def alarm_tick():
        status = surveillance_status()
        if status["phase"] != st["phase"]:
            st["phase"] = status["phase"]
            if st["phase"] == "delay":
                pin_dialog.open()
            else:
                pin_dialog.close()
                alert_dialog.set_value(st["phase"] == "intrusion")
            render()
            await refresh()
        if st["phase"] == "delay":
            left = status["delay_left"]
            bar_fill.style(f"width:{100 * left / DELAY_SECONDS}%")
            countdown_text.set_text(f"{math.ceil(left)} s")
            ring.set_value(left)
            ring_num.set_text(str(math.ceil(left)))
        elif st["waiting"]:
            alarm_update(st["enabled"], await run.io_bound(alarm_read, db))

    async def on_action():
        if state_now() != "inactive":
            pin_dialog.open()
        elif session_ok():
            await run.io_bound(surveillance_arm, client, db, "dashboard")
            await refresh()

    def pin_show():
        for i, dot in enumerate(dots):
            dot.classes(replace="pin-dot on" if i < len(pin) else "pin-dot")

    def pin_clear():
        pin.clear()
        pin_message.set_text("")
        pin_show()

    def pin_add(digit):
        if len(pin) < 4:
            pin.append(digit)
            pin_show()

    # PIN juste : fenêtre fermée ; faux ou bloqué : message (blocage de 60 s après 5 échecs, tous canaux confondus).
    async def pin_send():
        if len(pin) < 4 or not session_ok():
            return
        code = "".join(pin)
        pin_clear()
        result = await run.io_bound(surveillance_pin, client, db, code, "dashboard")
        lock = surveillance_status()["pin_lock_left"]
        if result in ("rejected", "locked"):
            pin_message.set_text(f"Trop d'essais : réessaie dans {math.ceil(lock)} s" if lock else "Code incorrect")
        else:
            pin_dialog.close()
            await refresh()

    def photo_open(image_id, title):
        if image_id:
            photo_title.set_text(title)
            photo_image.set_source(f"/api/images/{image_id}")
            photo_dialog.open()

    with ui.dialog() as photo_dialog, ui.element("div").classes("photo-card"):
        with ui.element("div").classes("photo-head"):
            photo_title = ui.label()
            with ui.element("button").classes("close-btn").props('aria-label="Fermer"').on("click", photo_dialog.close):
                ui.icon("sym_o_close")
        photo_image = ui.image().classes("photo-image")

    with ui.element("section").classes("card surv") as card:
        card_signals = signals_create()
        with ui.element("div").classes("surv-main"):
            with ui.element("div").classes("surv-icon"):
                card_icon = ui.icon("sym_o_shield")
            with ui.element("div"):
                ui.label("Surveillance").classes("surv-title")
                with ui.element("div").classes("surv-line"):
                    card_state = ui.label().classes("surv-state")
                    card_sub = ui.label().classes("surv-sub")
                    with ui.element("div").classes("countdown") as countdown:
                        with ui.element("div").classes("bar"):
                            bar_fill = ui.element("span").classes("bar-fill")
                        countdown_text = ui.label()
        with ui.element("div").classes("surv-actions"):
            card_thumb = thumb_create(photo_open)
            with ui.element("button").classes("btn").on("click", on_action) as action:
                action_icon = ui.icon("sym_o_shield")
                action_text = ui.label()

    with ui.dialog().on_value_change(pin_clear) as pin_dialog, ui.element("div").classes("pin-card"):
        with ui.element("div").classes("pin-top"):
            ui.element("span")
            ui.label("Code PIN").classes("pin-title")
            pin_signals = signals_create()
        with ui.element("div").classes("pin-head") as pin_head:
            with ui.circular_progress(min=0, max=DELAY_SECONDS, size="84px", show_value=False,
                                      color="#f0883e").props("thickness=0.17").classes("countdown-ring") as ring:
                ring_num = ui.label().classes("count-num")
                ui.label("s").classes("count-unit")
            ui.label("Présence détectée").classes("pin-sub")
        with ui.element("div").classes("pin-dots").props('aria-label="Chiffres saisis"'):
            dots = [ui.element("span").classes("pin-dot") for _ in range(4)]
        with ui.element("div").classes("pin-pad"):
            for key in PAD:
                if key is None:
                    ui.element("span")
                elif key == "ok":
                    with ui.element("button").classes("key key-ok").props('aria-label="Valider"').on("click", pin_send):
                        ui.icon("sym_o_check")
                else:
                    digit, label = key
                    with ui.element("button").classes("key").props(f'aria-label="{label}"').on("click", lambda d=digit: pin_add(d)):
                        ui.label(digit)
        with ui.element("button").classes("btn btn-ghost").on("click", pin_clear):
            ui.label("Effacer")
        pin_message = ui.label().classes("pin-message")

    with ui.dialog().props("content-class=intrusion") as alert_dialog, ui.element("div").classes("alert-card"):
        with ui.element("div").classes("alert-banner").props("role=alert"):
            alert_signals = signals_create()
            ui.icon("sym_o_warning").classes("alert-icon")
            with ui.element("div"):
                ui.label("INTRUSION").classes("alert-title")
                alert_time = ui.label().classes("alert-time")
        with ui.element("div").classes("alert-body"):
            alert_thumb = thumb_create(photo_open)
            with ui.element("div").classes("alert-presence"):
                with ui.element("span").classes("presence"):
                    ui.icon("sym_o_photo_camera")
                    ui.label("Présence détectée")
                presence_time = ui.label()
        with ui.element("div").classes("alert-actions"):
            with ui.element("button").classes("btn btn-red").on("click", pin_dialog.open):
                ui.icon("sym_o_lock")
                ui.label("Saisir le PIN")
            with ui.element("button").classes("btn btn-ghost").on("click", alert_dialog.close):
                ui.label("Fermer")

    render()
    return alarm_tick, alarm_update, photo_open
