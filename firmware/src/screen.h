#pragma once
#include <Arduino.h>
#include "conformity.h"

// E1 : efface l'écran, puis logo et titre « Cypher Home »
void screen_boot_logo();

// E2 : barre de progression à done / total sous le titre, nom du test en cours suivi de « ... » (aucun nom si label vaut nullptr), points gris des tests done à total - 1
void screen_boot_progress(uint8_t done, uint8_t total, const char *label);

// E2 : point du test index sous le nom du test, vert si ok, rouge sinon (points des tests suivants en gris)
void screen_boot_result(uint8_t index, bool ok);

// E2 : ligne rouge « KO: noms » à la place du nom du test, après le dernier test
void screen_boot_failures(const char *text);

// Repos (E3) : efface l'écran, dessine le fond de l'en-tête, puis oublie ce qui était affiché (tout sera redessiné)
void screen_idle();

// En-tête : point en ligne (vert) ou hors ligne (rouge), batterie en % (-1 = rien), badge « ARMÉE », heure HH:MM (minute du jour, -1 = « --:-- ») ; seule la partie changée est redessinée
void screen_header(bool online, int8_t battery_pct, bool armed, int16_t minute);

// Tuile du paramètre param : valeur (texte) et unité, état, sélection (E4) ; tuile entière redessinée si l'état ou la sélection change, zone de la valeur seule si la valeur change
void screen_tile(uint8_t param, const char *value, State state, bool selected);

// Pied avec un texte de la couleur color, redessiné seulement si le texte change
void screen_footer(const char *text, uint16_t color);

// Feuille verte du mode « respect de l'environnement » à droite du pied, redessinée si on change ou si le pied a été redessiné
void screen_eco(bool on);

// Veille écran éteint : écran noir
void screen_blank();

// Barre de maintien du centre (E6) dans le pied, de width pixels sur 160, par pas de 8 : « Maintenir pour armer » ou « pour désarmer » si disarm
void screen_hold(int16_t width, bool disarm);

// Réglage de la consigne (E5) du paramètre param : efface l'écran, puis fond de l'en-tête, carte, titre, flèches et pied « annuler / valider »
void screen_edit(uint8_t param);

// Valeur de la consigne (avec l'unité) et « Conforme low à high » de l'écran E5, redessinées seulement si la valeur change
void screen_edit_value(uint8_t param, const char *value, const char *low, const char *high);

// Écran PIN (E10 délai ou E11 intrusion) : efface l'écran, puis bandeau, « Code PIN », 4 cases vides et aide des touches
void screen_pin(bool intrusion);

// Désactivation (E12) : efface l'écran, puis fond de l'en-tête, « Désactiver », « Code PIN », 4 cases vides et aide
void screen_disarm();

// Saisie du PIN : efface les cadres E13 et E14, puis « Code PIN » et 4 cases vides
void screen_pin_entry();

// Point du chiffre saisi dans la case index (0 à 3) ; jamais le chiffre
void screen_pin_digit(uint8_t index);

// Compte à rebours du délai (E10), redessiné seulement s'il change
void screen_countdown(uint8_t seconds);

// Cadre « Code refusé » (E13) sur la saisie
void screen_pin_rejected();

// Cadre « Trop d'essais » et « Réessaie dans N s » (E14) sur la saisie ; ligne du décompte redessinée seulement si elle change
void screen_pin_locked(uint8_t seconds);

// Fumée / gaz (E15) : efface l'écran en fond rouge, puis « FUMÉE », « ou gaz » et « • masquer »
void screen_smoke();

// Ligne « MQ-2 : N » de l'écran E15, redessinée seulement si la valeur change
void screen_smoke_value(uint16_t value);

// Bandeau « ALERTE FUMÉE » en bas des écrans PIN (E10, E11, E12), dessiné ou effacé seulement s'il change
void screen_smoke_banner(bool on);
