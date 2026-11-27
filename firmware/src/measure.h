#pragma once

// Toutes les MEASURE_PERIOD_MS : lit le BME680 et le MQ-2, puis publie la mesure sur cypherhome/measures si l'heure UTC est connue
void measure_loop();
