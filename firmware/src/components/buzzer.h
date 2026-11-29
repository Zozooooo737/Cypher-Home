#pragma once
#include <Arduino.h>

// Met la broche Signal en sortie, au repos ; toujours true : l'absence du buzzer n'est pas détectable
bool buzzer_setup();

// Joue un son de freq_hz pendant duration_ms sans bloquer, sans fin si duration_ms vaut 0 (tone() : un nouveau son remplace le précédent, mélodie comprise)
void buzzer_play(unsigned int freq_hz, unsigned long duration_ms);

// Arrête le son en cours, mélodie comprise
void buzzer_stop();

// Joue sans bloquer une suite de notes {fréquence en Hz (0 = silence), durée en ms} terminée par {0, 0} ; remplace la mélodie en cours
void buzzer_melody(const uint16_t (*notes)[2]);

// Enchaîne les notes de la mélodie en cours (à appeler dans loop())
void buzzer_loop();

// true tant qu'une mélodie est en cours
bool buzzer_busy();

// Test : 1000 Hz 300 ms, pause 200 ms, puis 2000 Hz 300 ms ; résultat à vérifier à l'oreille
bool buzzer_test();
