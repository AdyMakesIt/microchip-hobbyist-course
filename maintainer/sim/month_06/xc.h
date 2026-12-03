// Stand-in for <xc.h> for the Month 6 logic tests (PIC24FJ64GA002, SPI1, pin mapping). PC use only.
#pragma once
#include <cstdint>
void sim_reg_written();
void sim_delay_us(unsigned long us);
uint16_t sim_porta();
void sim_osccon_write(uint8_t low);
uint16_t sim_tmr1();
void sim_t1con_written();
uint16_t sim_spi_stat();
void sim_spi_stat_write(uint16_t v);
uint16_t sim_spi_buf_read();
void sim_spi_buf_write(uint16_t v);
void sim_pps_write(int which, uint16_t v);
uint16_t sim_pps_read(int which);

struct Reg16 {
    uint16_t v;
    Reg16() : v(0) {}
    operator uint16_t() const { return v; }
    Reg16& operator=(int x)  { v = (uint16_t)x;  sim_reg_written(); return *this; }
    Reg16& operator|=(int x) { v |= (uint16_t)x; sim_reg_written(); return *this; }
    Reg16& operator&=(int x) { v &= (uint16_t)x; sim_reg_written(); return *this; }
    Reg16& operator^=(int x) { v ^= (uint16_t)x; sim_reg_written(); return *this; }
};
struct T1Reg : Reg16 { T1Reg& operator=(int x) { v = (uint16_t)x; sim_t1con_written(); return *this; } };
struct PpsReg {
    int id;
    explicit PpsReg(int i) : id(i) {}
    operator uint16_t() const { return sim_pps_read(id); }
    PpsReg& operator=(int x) { sim_pps_write(id, (uint16_t)x); return *this; }
};
struct SpiBuf  { operator uint16_t() const { return sim_spi_buf_read(); } SpiBuf& operator=(int x) { sim_spi_buf_write((uint16_t)x); return *this; } };
struct SpiStat { operator uint16_t() const { return sim_spi_stat(); } SpiStat& operator=(int x) { sim_spi_stat_write((uint16_t)x); return *this; } };
struct Tmr     { operator uint16_t() const { return sim_tmr1(); } };

extern Reg16 TRISA, TRISB, LATA, LATB, AD1PCFG, CLKDIV, OSCCON, SPI1CON1, SPI1CON2;
extern T1Reg T1CON;
extern PpsReg RPINR20, RPOR2, RPOR3;
extern SpiBuf SPI1BUF; extern SpiStat SPI1STAT; extern Tmr TMR1;
#define PORTA sim_porta()
#define __builtin_write_OSCCONL(x) sim_osccon_write((uint8_t)(x))
