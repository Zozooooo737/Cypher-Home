#pragma once
#include <ArduinoJson.h>

// Calcule l'état de chaque paramètre (values dans l'ordre de board_config.h, gaz = indice de qualité de l'air en %), confirmé après 2 mesures ; publie l'événement de franchissement daté utc (measured_at), avec details high ou low hors tolérance et en critique, rien si utc vaut nullptr
void conformity_update(const float values[], const char *utc);

// Ajoute à doc un objet « states » avec l'état confirmé de chaque paramètre qui a une consigne (aucun sans config)
void conformity_add_states(JsonDocument &doc);

// Met à jour les LED rouge, bleue et jaune : éteinte si conforme ou sans consigne, fixe si hors tolérance, clignotante à 1 Hz si critique
void conformity_leds_loop();
