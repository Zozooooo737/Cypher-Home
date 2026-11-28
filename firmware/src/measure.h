#pragma once

// Toutes les MEASURE_PERIOD_MS : lit le BME680 et le MQ-2, met à jour la conformité, puis publie la mesure et ses états sur cypherhome/measures si l'heure UTC est connue
void measure_loop();
