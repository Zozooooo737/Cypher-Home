#pragma once
#include <Arduino.h>

// Lit et valide l'état reçu sur cypherhome/state (size octets dans payload) et l'affiche, ou affiche « rejete » et garde l'état précédent
void surveillance_receive(Stream &payload, int size);

// LED orange fixe en surveillance, clignotante à 1 Hz avec un bip par seconde en phase delay ; son continu en phase intrusion ; en surveillance et phase idle : détection, presence_detected publié à la 1re détection, puis plus de capture jusqu'à un état reçu en phase idle (publication en échec : captures continuées) ; au passage d'inactive à active (pas au 1er état reçu après le démarrage) : photo d'activation (kind=arming) avant la détection ; photo de détection (kind=detection) prise après la publication de presence_detected, envoyée seulement si le 1er état suivant hors phase delay est en phase intrusion
void surveillance_loop();
