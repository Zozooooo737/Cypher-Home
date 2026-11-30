#pragma once
#include <Arduino.h>

// Écran d'après le dernier état reçu et les boutons : repos (E3, hors ligne E9), sélection d'une tuile aux flèches (E4) puis réglage de sa consigne au centre (E5, envoi de setpoint), appui long du centre (barre E6, en ligne : arm puis attente E7, ou désactivation E12 si armée), PIN (délai E10 avec compte à rebours, intrusion E11, désactivation E12, refus E13, blocage E14 ; haut 1, droite 2, bas 3, gauche 4, centre court = envoi des 4 chiffres), fumée (E15, centre court = masquer jusqu'à la fin de l'alerte ; bandeau seulement sur les écrans PIN), veille de l'écran au repos après le délai sans appui (premier appui = réveil seul, réveil sur alerte) ; à appeler dans loop()
void ui_loop();

// Lit et valide la réponse du serveur à un PIN (cypherhome/pin, size octets dans payload) et l'affiche : refuse, bloque N s, ou rejete
void ui_pin_receive(Stream &payload, int size);

// true si un écran PIN est ouvert et qu'un bouton a été appuyé il y a moins de UI_EDIT_TIMEOUT_MS (reconnexion MQTT suspendue)
bool ui_pin_typing();
