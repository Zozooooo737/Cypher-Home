#pragma once
#include <Arduino.h>
#include "conformity.h"

// E1 : efface l'écran, puis logo et titre « Cypher Home »
void screen_boot_logo();

// E2 : barre de progression à done / total sous le titre, puis nom du test en cours suivi de « ... » (aucun nom si label vaut nullptr)
void screen_boot_progress(uint8_t done, uint8_t total, const char *label);

// Repos (E3) : efface l'écran, dessine le fond de l'en-tête et du pied, puis oublie ce qui était affiché (tout sera redessiné)
void screen_idle();

// En-tête : statut en ligne ou hors ligne, badge « ARMÉE », heure HH:MM (minute du jour, -1 = « --:-- ») ; seule la partie changée est redessinée
void screen_header(bool online, bool armed, int16_t minute);

// Tuile du paramètre param : valeur (texte) et unité, état ; tuile entière redessinée si l'état change, zone de la valeur seule si la valeur change
void screen_tile(uint8_t param, const char *value, State state);

// Texte du pied, redessiné seulement s'il change
void screen_footer(const char *text);
