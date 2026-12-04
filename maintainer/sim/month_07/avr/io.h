// Stand-in for avr-libc's <avr/io.h> for the Month 7 logic tests (ATmega328P). PC use only.
#pragma once
#include <cstdint>

void sim_reg_written(int which);

struct Reg8 {
    uint8_t v;
    int id;
    Reg8(int i = 0) : v(0), id(i) {}
    operator uint8_t() const { return v; }
    Reg8& operator=(int x)  { v = (uint8_t)x;  sim_reg_written(id); return *this; }
    Reg8& operator|=(int x) { v |= (uint8_t)x; sim_reg_written(id); return *this; }
    Reg8& operator&=(int x) { v &= (uint8_t)x; sim_reg_written(id); return *this; }
    Reg8& operator^=(int x) { v ^= (uint8_t)x; sim_reg_written(id); return *this; }
};

// register ids (the simulator only needs to act on a few of them)
enum {
    R_DDRB = 1, R_PORTB, R_DDRC, R_PORTC, R_DDRD, R_PORTD,
    R_SPCR, R_SPSR, R_SPDR, R_TWBR, R_TWSR, R_TWDR, R_TWCR
};

extern Reg8 DDRB, PORTB, DDRC, PORTC, DDRD, PORTD;
extern Reg8 SPCR, SPSR, SPDR;
extern Reg8 TWBR, TWSR, TWDR, TWCR;

// port B (SPI) and port C (TWI) bit names
enum { PB0 = 0, PB1, PB2, PB3, PB4, PB5, PB6, PB7 };
enum { PC0 = 0, PC1, PC2, PC3, PC4, PC5, PC6 };

// SPI control register bits
enum { SPR0 = 0, SPR1, CPHA, CPOL, MSTR, DORD, SPE, SPIE };
// SPI status register bits
enum { SPI2X = 0, WCOL = 6, SPIF = 7 };
// TWI control register bits
enum { TWIE = 0, TWEN = 2, TWWC = 3, TWSTO = 4, TWSTA = 5, TWEA = 6, TWINT = 7 };
// TWI status register bits (the top five bits are the status code)
enum { TWPS0 = 0, TWPS1, TWS3 = 3, TWS4, TWS5, TWS6, TWS7 };
