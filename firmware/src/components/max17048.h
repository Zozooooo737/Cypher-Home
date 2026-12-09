#pragma once

// Une lecture de la jauge : tension, charge restante et vitesse de charge (négative en décharge)
struct Max17048Data {
    float voltage_v;
    float charge_pct;
    float charge_rate_pct_h;
};

// Met en place Wire1 (Qwiic), sans réinitialiser la jauge (elle garde son suivi) ; false si elle ne répond pas
bool max17048_setup();

// Lit la tension, le pourcentage et la vitesse de charge de la batterie ; false si la jauge ne répond pas
bool max17048_read(Max17048Data &data);

// Test : tension, pourcentage et vitesse de charge sur le port série, ou « [max17048] KO »
bool max17048_test();
