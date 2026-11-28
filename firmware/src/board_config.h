#pragma once
#include <Arduino.h>

// Relit la config de l'EEPROM (signature, version et somme de contrôle vérifiées) et affiche « relue » ou « absente »
void board_config_setup();

// Lit et valide la config reçue (size octets dans payload), la garde en RAM et en EEPROM si elle a changé ; affiche enregistree, inchangee ou rejetee
void board_config_receive(Stream &payload, int size);
