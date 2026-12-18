/*
 * Month 7 (ATmega328P) - Build 1: TWI hello (the MCP23008)
 *   (Try this: address pins 0x42/0x43 + a two-blink pattern)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Bus      : TWI (I2C). SDA = PC4 (pin 27), SCL = PC5 (pin 28), 4.7k pull-ups to +5 V
 * Expander : MCP23008 at address 0x22 (A2 = +5 V, A1/A0 to GND); GP0 drives D1
 *
 * Two extras over the build:
 *   1. The address pins are tied A2 to +5 V and the address bytes changed to
 *      0x42 / 0x43, so this chip listens on a different address.
 *   2. The LED follows a pattern instead of blinking evenly: two short blinks,
 *      then a pause, repeated forever.  The GPIO register is written several
 *      times in a row to build the pattern.
 *
 * The TWI helpers are unchanged from the build.
 */

#include <avr/io.h>
#include <avr/delay.h>

#define F_CPU 1000000UL
#include <util/delay.h>

#define MCP23008_WRITE 0x42 /* 0x22 address, write bit = 0 */
#define MCP23008_READ 0x43  /* 0x22 address, read bit = 1  */

#define IODIR 0x00 /* direction register: 0 = output */
#define GPIO 0x09  /* the eight pins             */

static void twi_start(void)
{
    TWCR = (1 << TWINT) | (1 << TWSTA) | (1 << TWEN);
    while ((TWCR & (1 << TWINT)) == 0)
        ;
}

static void twi_stop(void)
{
    TWCR = (1 << TWINT) | (1 << TWSTO) | (1 << TWEN);
    while ((TWCR & (1 << TWSTO)) != 0)
        ;
}

static void twi_write(uint8_t byte)
{
    TWDR = byte;
    TWCR = (1 << TWINT) | (1 << TWEN);
    while ((TWCR & (1 << TWINT)) == 0)
        ;
}

static uint8_t twi_read_nack(void)
{
    TWCR = (1 << TWINT) | (1 << TWEN); /* no TWEA: NACK the last byte */
    while ((TWCR & (1 << TWINT)) == 0)
        ;
    return TWDR;
}

static void mcp23008_write(uint8_t reg, uint8_t value)
{
    twi_start();
    twi_write(MCP23008_WRITE);
    twi_write(reg);
    twi_write(value);
    twi_stop();
}

static uint8_t mcp23008_read(uint8_t reg)
{
    uint8_t value;

    twi_start();
    twi_write(MCP23008_WRITE);
    twi_write(reg);

    twi_start(); /* repeated START: turn the bus round without letting go */
    twi_write(MCP23008_READ);
    value = twi_read_nack();
    twi_stop();
    return value;
}

int main(void)
{
    uint8_t ok;

    TWBR = 0; /* SCL = 1 MHz / 16 = 62.5 kHz (standard mode is up to 100 kHz) */
    TWSR = 0; /* prescaler 1 */

    mcp23008_write(IODIR, 0x00); /* all eight GP pins are outputs */
    ok = (mcp23008_read(IODIR) == 0x00);

    while (1)
    {
        /* Two short blinks, then a pause.  Writing GPIO several times in a row
         * builds the pattern: on (150 ms), off (150 ms), on (150 ms), off (600 ms). */
        mcp23008_write(GPIO, 0x01); /* GP0 high: D1 on  */
        _delay_ms(ok ? 150 : 100);
        mcp23008_write(GPIO, 0x00); /* GP0 low:  D1 off */
        _delay_ms(ok ? 150 : 100);
        mcp23008_write(GPIO, 0x01); /* GP0 high: D1 on  */
        _delay_ms(ok ? 150 : 100);
        mcp23008_write(GPIO, 0x00); /* GP0 low:  D1 off */
        _delay_ms(ok ? 600 : 100);
    }
}
