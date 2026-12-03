// Month 6 logic tests. Build with -DBUILD=1|2|3 against the matching main.c
#include "sim6.h"
#include "xc.h"
#include <cstdio>
#include <cmath>
extern int sim_main(void);
static int fails = 0, passes = 0;
#define CHECK(c, m) do { if (c) passes++; else { fails++; printf("  FAIL: %s\n", m); } } while (0)
static bool near(double a, double b, double tol) { return std::fabs(a - b) <= tol; }
static int led_at(double ms) { int v = 0; for (auto& e : sim.led_events) if (e.t / 1000.0 <= ms) v = e.v; return v; }
static int hb_toggles(double a, double b) { int n = 0; for (auto& e : sim.hb_events) if (e.t / 1000.0 >= a && e.t / 1000.0 < b) n++; return n; }
static int pulses(double a, double b) { int n = 0; for (auto& e : sim.hb_events) if (e.v == 1 && e.t / 1000.0 >= a && e.t / 1000.0 < b) n++; return n; }
static void config() {
    CHECK(CLKDIV.v == 0x0000 && AD1PCFG.v == 0xFFFF, "clock divider cleared (8 MHz) and every pin digital");
    CHECK(TRISA.v == 0xFFFE && TRISB.v == 0x0087, "pin directions: RA0, chip selects, SPI clock, SPI data out and the LEDs are outputs; SPI data in and the rest are inputs");
    CHECK(SPI1CON1.v == 0x013E && (SPI1STAT.operator uint16_t() & 0x8000), "SPI module: master, mode 0, 1 MHz, switched on");
    CHECK(sim.iolock, "pin mapping locked again after it was set");
    CHECK((RPINR20.operator uint16_t() & 0x1F) == 7 && ((RPOR2.operator uint16_t() >> 8) & 0x1F) == 8 && (RPOR3.operator uint16_t() & 0x1F) == 7,
          "pin mapping: data in = RP7, clock = RP5 (function 8), data out = RP6 (function 7)");
    CHECK(sim.pps_writes_while_locked == 0, "no pin-mapping register written while locked");
    CHECK(sim.routing_errors == 0 && sim.mode_errors == 0 && sim.overruns == 0, "no routing, SPI-mode or buffer-overrun errors");
    CHECK(sim.errors.empty(), "no protocol errors");
    for (auto& e : sim.errors) printf("    %s\n", e.c_str());
    CHECK((LATB.v & 0x18) == 0x18, "both chip selects are HIGH when idle");
}
int main() {
#if BUILD == 1
    printf("Month 6 Build 1 (hello, SPI)\n");
    sim.reset(); sim.run(sim_main, 5200);
    CHECK(led_at(500) == 0x02 && led_at(1500) == 0x00 && led_at(2500) == 0x02 && led_at(3500) == 0x00, "LEDs alternate between 0x02 (write enabled) and 0x00, one second each");
    CHECK(hb_toggles(0, 5200) >= 5, "heartbeat changes every second");
    config();
    CHECK(sim.spi_bytes > 10, "SPI traffic happened");
    sim.reset(); sim.eeprom_present = false; sim.miso_idle = 0x00; sim.run(sim_main, 4000);
    CHECK(pulses(0, 1400) == 1 && pulses(1400, 2800) == 1, "no EEPROM, data line low -> fault code 1");
    sim.reset(); sim.eeprom_present = false; sim.miso_idle = 0xFF; sim.run(sim_main, 5000);
    CHECK(pulses(0, 1800) == 2 && pulses(1800, 3600) == 2, "no EEPROM, data line stuck high -> fault code 2");
#elif BUILD == 2
    printf("Month 6 Build 2 (the SRAM)\n");
    sim.reset(); sim.run(sim_main, 6000);
    CHECK(sim.sram_mode == 0x40, "SRAM set to sequential mode (0x40)");
    bool ok = true; for (int i = 0; i < 256; i++) if (sim.sram[0x1200 + i] != i) ok = false;
    CHECK(ok, "256 bytes 0..255 stored at SRAM address 0x1200");
    CHECK(sim.sram[0x11FF] == 0 && sim.sram[0x1300] == 0 && sim.sram[0x0012] == 0 && sim.sram[0x0100] == 0, "nothing written outside that range");
    auto& e = sim.led_events; bool seq = e.size() > 40; for (size_t i = 2; i < 40 && i < e.size(); i++) if (e[i].v != ((e[i-1].v + 1) & 0xFF)) seq = false;
    CHECK(seq, "the LEDs count up in binary, one step at a time (each byte read from the SRAM)");
    bool gaps = e.size() > 40; for (size_t i = 3; i < 40 && i < e.size(); i++) if (!near((e[i].t - e[i-1].t) / 1000.0, 100.0, 1.0)) gaps = false;
    CHECK(gaps, "one byte every 100 ms");
    CHECK(hb_toggles(0, 6000) >= 8, "heartbeat running");
    config();
    sim.reset(); sim.sram_present = false; sim.miso_idle = 0x00; sim.run(sim_main, 4000);
    CHECK(pulses(0, 1400) == 1, "no SRAM (data low) -> fault code 1");
    sim.reset(); sim.sram_present = false; sim.miso_idle = 0xFF; sim.run(sim_main, 4000);
    CHECK(pulses(0, 1400) == 1, "no SRAM (data high) -> fault code 1");
    sim.reset(); sim.sram_corrupt = true; sim.run(sim_main, 6000);
    CHECK(pulses(0, 2200) == 3 && pulses(2200, 4400) == 3, "SRAM returns wrong data -> fault code 3");
#else
    printf("Month 6 Build 3 (fast and slow memory)\n");
    sim.reset(); sim.press(1500, 1650); sim.press(2500, 2700);
    sim.run(sim_main, 3500);
    bool a = true; for (int i = 0; i < 256; i++) { if (sim.sram[0x2300 + i] != i) a = false; if (sim.ee[0x1200 + i] != i) a = false; }
    CHECK(a, "the same 256 bytes are in the SRAM (address 0x2300) and the EEPROM (address 0x1200)");
    CHECK(sim.ee_page_wraps == 0 && sim.ee_writes == 1, "exactly one EEPROM page write, inside one page");
    int s = led_at(1000), p = led_at(2000), q = led_at(3000);
    printf("    SRAM shows %d, EEPROM shows %d (tenths of a millisecond)\n", s, p);
    CHECK(near(s, 26, 2), "SRAM time is about 2.6 ms (26 tenths): 260 bytes at 10 microseconds each");
    CHECK(near(p, 76, 2), "EEPROM time is about 7.6 ms (76 tenths): the same transfer plus the 5 ms write cycle");
    CHECK(p > 2.5 * s, "the EEPROM is clearly slower");
    CHECK(q == s, "a second press switches back to the SRAM time");
    CHECK(led_at(1400) == s, "no change until the button is pressed (the bounce does not matter)");
    int slow = hb_toggles(600, 1400), fast = hb_toggles(1800, 2400);
    CHECK(fast > 2 * slow, "heartbeat blinks faster while the EEPROM time is shown");
    config();
    sim.reset(); sim.ee_never_ready = true; sim.run(sim_main, 7000);
    CHECK(pulses(0, 2600) == 4 && pulses(2600, 5200) == 4, "EEPROM never ready -> fault code 4");
    sim.reset(); sim.sram_corrupt = true; sim.run(sim_main, 6000);
    CHECK(pulses(0, 2200) == 3, "SRAM returns wrong data -> fault code 3");
    sim.reset(); sim.ee_corrupt = true; sim.run(sim_main, 6000);
    CHECK(pulses(0, 2200) == 3, "EEPROM returns wrong data -> fault code 3");
    sim.reset(); sim.eeprom_present = false; sim.miso_idle = 0x00; sim.run(sim_main, 3000);
    CHECK(pulses(0, 1400) == 1, "no EEPROM -> fault code 1");
#endif
    printf("%s  (%d checks passed, %d failed)\n", fails ? "FAILED" : "PASS", passes, fails);
    return fails != 0;
}
