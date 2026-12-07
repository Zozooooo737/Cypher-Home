#pragma once

// Une lecture de la jauge : tension de la batterie et charge restante
struct Max17048Data {
    float voltage_v;
    float charge_pct;
};

// Met en place Wire1 (Qwiic) et la jauge ; false si elle ne répond pas
bool max17048_setup();

// Lit la tension et le pourcentage de la batterie ; false si la jauge ne répond pas
bool max17048_read(Max17048Data &data);

// Test : tension et pourcentage sur le port série, ou « [max17048] KO »
bool max17048_test();
