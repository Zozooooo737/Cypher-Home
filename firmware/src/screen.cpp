#include <Arduino.h>

#include "screen.h"
#include "config.h"
#include "board_config.h"
#include "components/display.h"

struct Tile {
    int16_t x;
    int16_t y;
    uint16_t color;
    const char *label;
    const char *unit;
};

constexpr Tile TILES[CONFIG_PARAM_COUNT] = {
    {1, 16, COL_TEMP, "Temp.", "\xF8" "C"},
    {81, 16, COL_HUM, "Humidit\x82", "%"},
    {81, 64, COL_PRES, "Pression", "hPa"},
    {1, 64, COL_AIR, "Air", "%"},
};

static Adafruit_GFX &s_gfx = display_gfx();

static void screen_text(int16_t x, int16_t y, uint8_t size, uint16_t color, const char *text) {
    s_gfx.setCursor(x, y);
    s_gfx.setTextSize(size);
    s_gfx.setTextColor(color);
    s_gfx.print(text);
}

static void screen_text_center(int16_t y, uint8_t size, uint16_t color, const char *text) {
    screen_text(80 - static_cast<int16_t>(strlen(text)) * 3 * size, y, size, color, text);
}

static void screen_thick_line(int16_t x0, int16_t y0, int16_t x1, int16_t y1) {
    int16_t steps = max(abs(x1 - x0), abs(y1 - y0));
    for (int16_t i = 0; i <= steps; i++) {
        s_gfx.fillCircle(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps, 2, COL_LOGO);
    }
}

static void screen_tile(uint8_t i, const char *value) {
    const Tile &tile = TILES[i];
    s_gfx.fillRect(tile.x, tile.y, 78, 46, COL_CARD);
    s_gfx.drawRect(tile.x, tile.y, 78, 46, COL_BORDER);
    s_gfx.fillRect(tile.x, tile.y, 3, 46, tile.color);
    screen_text(tile.x + 7, tile.y + 4, 1, COL_MUTED, tile.label);
    screen_text(tile.x + 7, tile.y + 18, 2, COL_TEXT, value);
    screen_text(tile.x + 9 + strlen(value) * 12, tile.y + 25, 1, COL_MUTED, tile.unit);
}

void screen_boot_logo() {
    s_gfx.fillScreen(COL_BG);
    screen_thick_line(61, 54, 61, 30);
    screen_thick_line(61, 30, 80, 12);
    screen_thick_line(80, 12, 99, 30);
    screen_thick_line(99, 30, 99, 54);
    screen_thick_line(99, 54, 61, 54);
    s_gfx.fillCircle(80, 33, 7, COL_LOGO);
    s_gfx.fillCircle(80, 33, 3, COL_BG);
    s_gfx.fillRoundRect(78, 38, 4, 9, 2, COL_LOGO);
    screen_text_center(68, 2, COL_TEXT, "Cypher Home");
}

void screen_boot_progress(uint8_t done, uint8_t total, const char *label) {
    int16_t filled = 120 * done / total;
    s_gfx.fillRect(20, 96, filled, 5, COL_BLUE);
    s_gfx.fillRect(20 + filled, 96, 120 - filled, 5, COL_CARD);
    s_gfx.fillRect(0, 106, 160, 10, COL_BG);
    if (label != nullptr) {
        char text[16];
        snprintf(text, sizeof(text), "%s...", label);
        screen_text_center(108, 1, COL_MUTED, text);
    }
}

void screen_idle() {
    s_gfx.fillScreen(COL_BG);
    s_gfx.fillRect(0, 0, 160, 13, COL_CARD);
    s_gfx.fillRect(0, 13, 160, 1, COL_BORDER);
    for (uint8_t i = 0; i < CONFIG_PARAM_COUNT; i++) {
        screen_tile(i, "--");
    }
    s_gfx.fillRect(0, 113, 160, 15, COL_CARD);
    s_gfx.fillRect(0, 113, 160, 1, COL_BORDER);
}
