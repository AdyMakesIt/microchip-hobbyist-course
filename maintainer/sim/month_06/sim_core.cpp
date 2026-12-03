// Logic simulator for Month 6: a PIC24FJ64GA002's SPI1 module with pin mapping (RP5 clock, RP6 data out, RP7 data in),
// two chip selects on RB3/RB4, a 25LC1024 SPI EEPROM and a 23LC1024 SPI SRAM, timer 1, eight LEDs on RB8..RB15.
#include "sim6.h"
#include "xc.h"
#include <cstring>
#include <cmath>
#include <algorithm>

Reg16 TRISA, TRISB, LATA, LATB, AD1PCFG, CLKDIV, OSCCON, SPI1CON1, SPI1CON2;
T1Reg T1CON; PpsReg RPINR20(0), RPOR2(1), RPOR3(2); SpiBuf SPI1BUF; SpiStat SPI1STAT; Tmr TMR1;
Sim sim;

static uint16_t pps[3];
static bool spi_on = false, rbf = false; static uint8_t rx_byte = 0;
static uint64_t t1_start = 0;
static const uint8_t CS_EE = 0x10, CS_SR = 0x08;
static bool prev_cs_ee = false, prev_cs_sr = false;
static int prev_led = 0, prev_hb = 0;

static void advance(uint64_t us) {
    sim.now_us += us;
    if (sim.now_us >= sim.end_us) throw SimEnd();
}

// ---------------- EEPROM 25LC1024 ----------------
struct Sess { int pos = 0; uint8_t cmd = 0; uint32_t addr = 0; std::vector<uint8_t> w; bool ignore = false; };
static Sess es, ss;
static bool ee_busy() { return sim.now_us < sim.busy_until; }
static void ee_start() { es = Sess(); }
static uint8_t ee_byte(uint8_t in) {
    uint8_t out = 0x00;
    if (es.pos == 0) { es.cmd = in; es.ignore = ee_busy() && in != 0x05; }
    else if (es.cmd == 0x05) out = (uint8_t)((sim.wel ? 2 : 0) | (ee_busy() ? 1 : 0));
    else if (es.ignore) out = (uint8_t)sim.miso_idle;                       // a busy chip does not answer anything but the status
    else if (es.cmd == 0x03 || es.cmd == 0x02) {
        if (es.pos <= 3) es.addr = ((es.addr << 8) | in) & 0xFFFFFF;
        else if (es.cmd == 0x03) { uint8_t v = sim.ee[(es.addr++) & 0x1FFFF]; if (sim.ee_corrupt) v ^= 1; out = v; }
        else es.w.push_back(in);
    }
    es.pos++;
    return out;
}
static void ee_stop() {
    if (es.ignore) return;
    if (es.cmd == 0x06 && es.pos == 1) sim.wel = true;
    else if (es.cmd == 0x04 && es.pos == 1) sim.wel = false;
    else if (es.cmd == 0x02 && es.pos >= 5) {
        if (!sim.wel) { sim.errors.push_back("EEPROM write without write-enable (the data was ignored)"); return; }
        uint32_t start = es.addr;
        if (((start & 0xFF) + es.w.size()) > 256) sim.ee_page_wraps++;
        for (size_t i = 0; i < es.w.size(); i++) sim.ee[(start & ~0xFFu) | ((start + (uint32_t)i) & 0xFF)] = es.w[i];
        sim.busy_until = sim.ee_never_ready ? ~0ULL : sim.now_us + sim.ee_write_us;
        sim.wel = false; sim.ee_writes++;
    }
}

// ---------------- SRAM 23LC1024 ----------------
static void sr_start() { ss = Sess(); }
static uint32_t sr_index(uint32_t addr, int k) {
    uint8_t m = sim.sram_mode & 0xC0;
    if (m == 0x80) return (addr & ~31u) | ((addr + (uint32_t)k) & 31);            // page mode: wraps inside 32 bytes
    return (addr + (uint32_t)k) & 0x1FFFF;                                          // sequential
}
static uint8_t sr_byte(uint8_t in) {
    uint8_t out = 0x00;
    if (ss.pos == 0) ss.cmd = in;
    else if (ss.cmd == 0x01 && ss.pos == 1) sim.sram_mode = in;
    else if (ss.cmd == 0x05 && ss.pos == 1) out = sim.sram_mode;
    else if (ss.cmd == 0x03 || ss.cmd == 0x02) {
        if (ss.pos <= 3) ss.addr = ((ss.addr << 8) | in) & 0xFFFFFF;
        else {
            int k = ss.pos - 4; uint8_t m = sim.sram_mode & 0xC0;
            bool byte_mode = (m == 0x00);
            if (ss.cmd == 0x03) {
                if (byte_mode && k > 0) out = 0xFF;
                else { out = sim.sram[sr_index(ss.addr, byte_mode ? 0 : k)]; if (sim.sram_corrupt) out ^= 1; }
            } else {
                if (byte_mode && k > 0) { /* extra bytes are ignored in byte mode */ }
                else sim.sram[sr_index(ss.addr, byte_mode ? 0 : k)] = in;
            }
        }
    }
    ss.pos++;
    return out;
}

// ---------------- SPI module ----------------
static uint8_t spi_xfer(uint8_t out) {
    uint8_t idle = (uint8_t)sim.miso_idle;
    if (!spi_on) { sim.errors.push_back("SPI byte sent while the SPI module is off"); return idle; }
    uint16_t c = SPI1CON1.v;
    bool master = c & 0x20, cke = c & 0x100, ckp = c & 0x40, smp = c & 0x200, m16 = c & 0x400;
    static const int pre[4] = {64, 16, 4, 1}; static const int sec[8] = {8, 7, 6, 5, 4, 3, 2, 1};
    double fspi = 4e6 / (pre[c & 3] * sec[(c >> 2) & 7]);
    if (!master) sim.errors.push_back("SPI module is not in master mode");
    bool mode_ok = cke && !ckp && !smp && !m16;
    if (!mode_ok) sim.mode_errors++;
    advance((uint64_t)std::llround(8e6 / fspi) + 2);            // 8 clock pulses, plus the loop overhead
    sim.spi_bytes++;
    bool sck_ok = ((pps[1] >> 8) & 0x1F) == 8 && !(TRISB.v & 0x20);
    bool sdo_ok = (pps[2] & 0x1F) == 7 && !(TRISB.v & 0x40);
    bool sdi_ok = (pps[0] & 0x1F) == 7 && (TRISB.v & 0x80);
    bool sel_ee = !(LATB.v & CS_EE) && !(TRISB.v & CS_EE), sel_sr = !(LATB.v & CS_SR) && !(TRISB.v & CS_SR);
    if (sel_ee && sel_sr) sim.errors.push_back("both chip selects are LOW at once");
    if (!(sck_ok && sdo_ok)) { sim.routing_errors++; return idle; }      // nothing reaches the chips
    uint8_t in = mode_ok ? out : (uint8_t)(out ^ 0x01), rx = idle;
    if (sel_ee && sim.eeprom_present) rx = ee_byte(in);
    else if (sel_sr && sim.sram_present) rx = sr_byte(in);
    if (!sdi_ok) { sim.routing_errors++; rx = idle; }
    return mode_ok ? rx : (uint8_t)(rx ^ 0x01);
}

// ---------------- register hooks ----------------
void sim_reg_written() {
    bool ee_sel = !(LATB.v & CS_EE) && !(TRISB.v & CS_EE), sr_sel = !(LATB.v & CS_SR) && !(TRISB.v & CS_SR);
    if (ee_sel && !prev_cs_ee) ee_start();
    if (!ee_sel && prev_cs_ee) ee_stop();
    if (sr_sel && !prev_cs_sr) sr_start();
    prev_cs_ee = ee_sel; prev_cs_sr = sr_sel;
    int led = (LATB.v >> 8) & 0xFF;
    if (led != prev_led) { sim.led_events.push_back({sim.now_us, led}); prev_led = led; }
    int hb = (!(TRISA.v & 1)) && (LATA.v & 1);
    if (hb != prev_hb) { sim.hb_events.push_back({sim.now_us, hb}); prev_hb = hb; }
}
void sim_osccon_write(uint8_t low) { sim.iolock = low & 0x40; OSCCON.v = (uint16_t)((OSCCON.v & 0xFF00) | low); }
void sim_pps_write(int which, uint16_t v) { if (sim.iolock) { sim.pps_writes_while_locked++; return; } pps[which] = v; }
uint16_t sim_pps_read(int which) { return pps[which]; }
void sim_spi_stat_write(uint16_t v) { spi_on = v & 0x8000; }
uint16_t sim_spi_stat() { return (uint16_t)((spi_on ? 0x8000 : 0) | (rbf ? 1 : 0)); }
void sim_spi_buf_write(uint16_t v) { if (rbf) sim.overruns++; rx_byte = spi_xfer((uint8_t)v); rbf = true; }
uint16_t sim_spi_buf_read() { rbf = false; return rx_byte; }
void sim_t1con_written() { t1_start = sim.now_us; }
uint16_t sim_tmr1() {
    if (!(T1CON.v & 0x8000)) return 0;
    static const int ps[4] = {1, 8, 64, 256}; int p = ps[(T1CON.v >> 4) & 3];
    return (uint16_t)(((sim.now_us - t1_start) * 4 / p) & 0xFFFF);          // one tick = p instruction cycles of 0.25 us
}
static bool pressed_at(uint64_t t) {
    for (auto& p : sim.presses) {
        if (t >= p.t_down && t < p.t_up) { if (p.bounce && t < p.t_down + 3000) return ((t - p.t_down) / 500) % 2 == 0; return true; }
        if (p.bounce && t >= p.t_up && t < p.t_up + 3000) return ((t - p.t_up) / 500) % 2 == 1;
    }
    return false;
}
uint16_t sim_porta() {                          // RA1: button to GND with an external pull-up to 3.3 V
    uint16_t v = (uint16_t)(LATA.v & ~TRISA.v);
    if (TRISA.v & 2) v |= pressed_at(sim.now_us) ? 0 : 2; else v &= ~2;
    return v;
}
void sim_delay_us(unsigned long us) { advance(us); sim_reg_written(); }

void Sim::reset(bool keep_memory) {
    now_us = 0; eeprom_present = sram_present = true; ee_never_ready = ee_corrupt = sram_corrupt = false; miso_idle = 0; ee_write_us = 5000;
    if (!keep_memory) { memset(ee, 0xFF, sizeof ee); memset(sram, 0x00, sizeof sram); }
    sram_mode = 0x00; wel = false; busy_until = 0;
    led_events.clear(); hb_events.clear(); errors.clear(); presses.clear();
    spi_bytes = routing_errors = mode_errors = ee_page_wraps = pps_writes_while_locked = overruns = ee_writes = 0; iolock = false;
    TRISA.v = 0xFFFF; TRISB.v = 0xFFFF; LATA.v = 0; LATB.v = 0; AD1PCFG.v = 0x0000; CLKDIV.v = 0x0100; OSCCON.v = 0; SPI1CON1.v = 0; SPI1CON2.v = 0;
    T1CON.v = 0; pps[0] = 0x1F1F; pps[1] = pps[2] = 0; spi_on = false; rbf = false; rx_byte = 0; t1_start = 0;
    prev_cs_ee = prev_cs_sr = false; prev_led = prev_hb = 0; es = Sess(); ss = Sess();
}
void Sim::press(uint64_t down_ms, uint64_t up_ms, bool bounce) { presses.push_back({down_ms * 1000, up_ms * 1000, bounce}); }
void Sim::run(int (*entry)(void), uint64_t duration_ms) { end_us = duration_ms * 1000; try { entry(); } catch (SimEnd&) {} }
