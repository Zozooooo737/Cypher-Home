#pragma once
#include <Arduino.h>
#include <Adafruit_GFX.h>

// Met en place l'écran sur le bus SPI, police CP437 (accents) ; toujours true : sans MISO, l'absence de l'écran n'est pas détectable
bool display_setup();

// Rétroéclairage par PWM sur BLK : 0 = éteint, 255 = normal
void display_backlight(uint8_t level);

// Écran à dessiner avec les fonctions d'Adafruit GFX
Adafruit_GFX &display_gfx();

// Test : fond noir, texte, puis « Rouge », « Vert », « Bleu » dans leur couleur ; résultat à vérifier à l'oeil (plus appelé par self_test_run() depuis P6.5)
bool display_test();
