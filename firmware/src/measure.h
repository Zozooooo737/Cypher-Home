#pragma once

// Toutes les MEASURE_PERIOD_MS : lit le BME680, le MQ-2 et la jauge de batterie, met à jour la conformité, puis publie la mesure et ses états sur cypherhome/measures si l'heure UTC est connue
void measure_loop();

// Dernier pourcentage de la batterie lu par la jauge (0 à 100), ou -1 sans batterie
int8_t measure_battery_pct();

// Dernières valeurs lues (ordre de board_config.h, gaz = indice de qualité de l'air en %), ou nullptr avant la première lecture
const float *measure_values();
