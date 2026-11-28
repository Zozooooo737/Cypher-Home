#pragma once

// Début de la détection (armement) : caméra en résolution de détection ; les PRESENCE_SKIPPED_CAPTURES captures suivantes sont ignorées
void presence_start();

// Toutes les PRESENCE_PERIOD_MS : une capture comparée à la précédente ; true si l'écart en valeur absolue dépasse PRESENCE_THRESHOLD_BYTES, avec « [presence] detection » et l'écart
bool presence_loop();

// Banc D11, après presence_start() : toutes les PRESENCE_PERIOD_MS, une capture puis « fifo/jpeg/ecart/ms » (longueur du tampon, taille jusqu'au premier FF D9, écart de taille avec la première capture, durée), ou « [presence] KO »
void presence_bench_loop();
