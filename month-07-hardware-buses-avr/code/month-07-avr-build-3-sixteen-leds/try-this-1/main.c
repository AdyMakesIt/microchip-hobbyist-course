/*
 * Month 7 (ATmega328P) - Build 3: Both buses - 16 LEDs
 *   (Try this: a third expander, and a Knight Rider pattern)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Buses    : TWI on PC4/PC5 (MCP23008) and SPI on PB2..PB5 (MCP23S17)
 * Expanders: MCP23008 address 0x20 -> D1..D8 on GP0..GP7
 *            MCP23S17 address 0     -> D9..D16 on GPA0..GPA7
 *            MCP23S17 address 1     -> D17..D24 on GPA0..GPA7 (A0 to +5 V)
 *
 * One extra over the build: a third MCP23S17 is added on the same four SPI
 * wires, with A0 tied to +5 V so it answers on opcode 0x42/0x43.  The mask is
 * now 24 bits wide, split across the three chips.  Instead of a growing bar,
 * one LED runs up and down the row (a "Knight Rider") - the mask is
 * `1 << position`.
 *
 * The TWI and SPI helpers are unchanged from the build.
 */

#ifndef F_CPU
#define F_CPU 1000000UL
#endif

#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

#define MCP23008_WRITE 0x40
#define MCP23008_READ 0x41
#define MCP23S17_WRITE 0x40
#define MCP23S17_READ 0x41
#define MCP23S17_WRITE_1 0x42 /* A0 to +5 V: the third chip, write */
#define MCP23S17_READ_1 0x43  /* A0 to +5 V: the third chip, read  */

#define IODIR 0x00
#define GPIO 0x09
#define IODIRA 0x00
#define GPIOA 0x12

/* ---- TWI ------------------------------------------------------------------ */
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
    TWCR = (1 << TWINT) | (1 << TWEN);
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
    twi_start();
    twi_write(MCP23008_READ);
    value = twi_read_nack();
    twi_stop();
    return value;
}

/* ---- SPI ------------------------------------------------------------------ */
static void spi_init(void)
{
    DDRB |= (1 << PB2) | (1 << PB3) | (1 << PB5);
    PORTB |= (1 << PB2);
    SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0);
}

static uint8_t spi_transfer(uint8_t byte)
{
    SPDR = byte;
    while ((SPSR & (1 << SPIF)) == 0)
        ;
    return SPDR;
}

/* opcode is 0x40 (chip 0) or 0x42 (chip 1, A0 to +5 V). */
static void mcp23s17_write(uint8_t opcode, uint8_t reg, uint8_t value)
{
    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(opcode);
    spi_transfer(reg);
    spi_transfer(value);
    PORTB |= (1 << PB2);
}

static uint8_t mcp23s17_read(uint8_t opcode, uint8_t reg)
{
    uint8_t value;

    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(opcode);
    spi_transfer(reg);
    value = spi_transfer(0xFF);
    PORTB |= (1 << PB2);
    return value;
}

/* ---- the 24-LED display --------------------------------------------------- */
static void set_leds(uint32_t mask)
{
    mcp23008_write(GPIO, (uint8_t)(mask & 0xFF));        /* D1..D8   */
    mcp23s17_write(MCP23S17_WRITE,   GPIOA, (uint8_t)((mask >> 8) & 0xFF));   /* D9..D16  */
    mcp23s17_write(MCP23S17_WRITE_1, GPIOA, (uint8_t)((mask >> 16) & 0xFF));  /* D17..D24 */
}

int main(void)
{
    uint32_t mask = 0x000000;
    uint8_t i;

    TWBR = 0;
    TWSR = 0;
    mcp23008_write(IODIR, 0x00);
    if (mcp23008_read(IODIR) != 0x00)
        mask = 0xFFFFFF; /* wrong chip: hold every LED on as a visible fault */

    spi_init();
    mcp23s17_write(MCP23S17_WRITE, IODIRA, 0x00);
    if (mcp23s17_read(MCP23S17_READ, IODIRA) != 0x00)
        mask = 0xFFFFFF;
    mcp23s17_write(MCP23S17_WRITE_1, IODIRA, 0x00);      /* the third chip too */
    if (mcp23s17_read(MCP23S17_READ_1, IODIRA) != 0x00)
        mask = 0xFFFFFF;

    while (1)
    {
        /* Knight Rider: one LED, running up the row then back down. */
        for (i = 0; i < 24; i++)
        {
            set_leds((uint32_t)1 << i);
            _delay_ms(80);
        }
        for (i = 22; i != 255; i--)
        {
            set_leds((uint32_t)1 << i);
            _delay_ms(80);
        }
        _delay_ms(400);
    }
}
