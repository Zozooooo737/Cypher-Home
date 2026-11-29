#pragma once
#include <Arduino.h>

// Enchaîne une fois les tests des composants (progression sur l'écran, E2 ; test de l'écran remplacé par une ligne OK), saute ceux dont le Wi-Fi ou la caméra manque, puis affiche le récapitulatif OK/KO
void self_test_run();

// Affiche « [tag] libellé ..... valeur unité » : les points alignent toutes les valeurs
void self_test_print(const char *tag, const char *label, const char *value);
void self_test_print(const char *tag, const char *label, unsigned long value, const char *unit);
void self_test_print(const char *tag, const char *label, float value, const char *unit);
