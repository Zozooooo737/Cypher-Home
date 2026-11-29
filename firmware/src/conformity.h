#pragma once
#include <ArduinoJson.h>

// État de conformité d'un paramètre (STATE_NONE : sans consigne ou sans config)
enum State : uint8_t { STATE_NONE, STATE_OK, STATE_OUT, STATE_CRITICAL };

// Calcule l'état de chaque paramètre (values dans l'ordre de board_config.h, gaz = indice de qualité de l'air en %), confirmé après 2 mesures ; publie l'événement de franchissement daté utc (measured_at), avec details high ou low hors tolérance et en critique, rien si utc vaut nullptr ; joue une fois le son du changement le plus grave de la mesure, sauf en phase delay ou intrusion
void conformity_update(const float values[], const char *utc);

// Ajoute à doc un objet « states » avec l'état confirmé de chaque paramètre qui a une consigne (aucun sans config)
void conformity_add_states(JsonDocument &doc);

// Met à jour les LED rouge, bleue et jaune : éteinte si conforme ou sans consigne, fixe si hors tolérance, clignotante à 1 Hz si critique
void conformity_leds_loop();

// État confirmé du paramètre param (celui des LED et de states)
State conformity_state(int param);
