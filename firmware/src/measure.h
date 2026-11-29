#pragma once

// Toutes les MEASURE_PERIOD_MS : lit le BME680 et le MQ-2, met à jour la conformité, puis publie la mesure et ses états sur cypherhome/measures si l'heure UTC est connue
void measure_loop();

// Dernières valeurs lues (ordre de board_config.h, gaz = indice de qualité de l'air en %), ou nullptr avant la première lecture
const float *measure_values();
