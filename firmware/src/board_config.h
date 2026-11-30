#pragma once
#include <Arduino.h>

// Indices des paramètres et de leurs champs, dans l'ordre de cypherhome/config
enum { CONFIG_TEMPERATURE, CONFIG_HUMIDITY, CONFIG_PRESSURE, CONFIG_GAS, CONFIG_PARAM_COUNT };
enum { CONFIG_SETPOINT, CONFIG_TOLERANCE, CONFIG_CRITICAL_LOW, CONFIG_CRITICAL_HIGH, CONFIG_FIELD_COUNT };

// Config reçue du serveur et validée ; NAN pour une valeur absente (null)
struct BoardConfig {
    float params[CONFIG_PARAM_COUNT][CONFIG_FIELD_COUNT];
    uint16_t mq2_alert;
    uint16_t mq2_release;
    bool surveillance_enabled;
    uint16_t screen_sleep_s;
    bool screen_sleep_dim;
    bool eco_mode;
};

// Relit la config de l'EEPROM (signature, version et somme de contrôle vérifiées) et affiche « relue » ou « absente »
void board_config_setup();

// Lit et valide la config reçue (size octets dans payload), la garde en RAM et en EEPROM si elle a changé ; affiche enregistree, inchangee ou rejetee
void board_config_receive(Stream &payload, int size);

// Config connue (reçue ou relue de l'EEPROM), ou nullptr tant qu'aucune ne l'est
const BoardConfig *board_config_get();
