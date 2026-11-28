#pragma once

// Banc D11, caméra en résolution de détection : toutes les PRESENCE_PERIOD_MS, une capture puis « fifo/jpeg/ecart/ms » (longueur du tampon, taille jusqu'au premier FF D9, écart de taille avec la première capture, durée), ou « [presence] KO »
void presence_bench_loop();
