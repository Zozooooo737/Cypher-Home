#pragma once
#include <Arduino.h>

// E1 : efface l'écran, puis logo et titre « Cypher Home »
void screen_boot_logo();

// E2 : barre de progression à done / total sous le titre, puis nom du test en cours suivi de « ... » (aucun nom si label vaut nullptr)
void screen_boot_progress(uint8_t done, uint8_t total, const char *label);

// E3 : efface l'écran, puis en-tête, 4 tuiles sans valeur (« -- ») et pied
void screen_idle();
