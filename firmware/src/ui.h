#pragma once

// Écran de repos (E3, hors ligne E9) : en-tête (connexion et heure lues chaque seconde, badge de surveillance), tuiles (dernière mesure, état confirmé) et pied (fumée), redessinés seulement quand ils changent ; à appeler dans loop()
void ui_loop();
