# Page de connexion (P7.1) : formulaire HTML classique envoyé à POST /login (auth.py), qui pose le cookie de session.
# Messages fixes, choisis par le code de l'adresse : aucun texte de la requête n'est affiché.
from nicegui import ui
from dashboard.style import logo


def login_page(error: str = "", wait: int = 0):
    with ui.element("div").classes("login"):
        with ui.element("form").props("method=post action=/login").classes("login-card"):
            with ui.element("div").classes("login-brand"):
                logo(64)
                ui.label("Cypher Home")
            with ui.element("div").classes("field"):
                ui.label("Identifiant")
                with ui.input().props("outlined name=username autocomplete=username aria-label=Identifiant").add_slot("prepend"):
                    ui.icon("sym_o_person")
            with ui.element("div").classes("field"):
                ui.label("Mot de passe")
                with ui.input(password=True, password_toggle_button=True).props(
                        'outlined name=password autocomplete=current-password aria-label="Mot de passe"').add_slot("prepend"):
                    ui.icon("sym_o_lock")
            if error in ("bad", "locked"):
                with ui.element("div").classes("alert").props("role=alert"):
                    ui.icon("sym_o_error")
                    ui.label("Identifiant ou mot de passe incorrect" if error == "bad" else f"Trop d'essais : réessaie dans {wait} s")
            with ui.element("button").props("type=submit").classes("btn btn-blue login-btn"):
                ui.label("Se connecter")
