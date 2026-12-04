/*
 * Month 7 (ATmega328P) - Build 3: Both buses - 16 LEDs
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Buses    : TWI on PC4/PC5 (MCP23008) and SPI on PB2..PB5 (MCP23S17)
 * Expanders: MCP23008 address 0x20 -> D1..D8 on GP0..GP7
 *            MCP23S17 address 0     -> D9..D16 on GPA0..GPA7
 *
 * What it does: a sixteen-LED bar graph.  One more LED lights every 120 ms
 * until all sixteen are on, then one goes out every 120 ms until all are off,
 * and the pattern repeats.
 *
 * The 16-bit number below is split into two bytes: the low byte goes to the
 * MCP23008 (D1..D8) and the high byte to the MCP23S17 (D9..D16).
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

static void mcp23s17_write(uint8_t reg, uint8_t value)
{
    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(MCP23S17_WRITE);
    spi_transfer(reg);
    spi_transfer(value);
    PORTB |= (1 << PB2);
}

static uint8_t mcp23s17_read(uint8_t reg)
{
    uint8_t value;

    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(MCP23S17_READ);
    spi_transfer(reg);
    value = spi_transfer(0xFF);
    PORTB |= (1 << PB2);
    return value;
}

/* ---- the bar graph -------------------------------------------------------- */
static void set_leds(uint16_t mask)
{
    mcp23008_write(GPIO, (uint8_t)(mask & 0xFF));  /* D1..D8  */
    mcp23s17_write(GPIOA, (uint8_t)(mask >> 8));   /* D9..D16 */
}

int main(void)
{
    uint16_t mask = 0x0000;
    uint8_t i;

    TWBR = 0;
    TWSR = 0;
    mcp23008_write(IODIR, 0x00);
    if (mcp23008_read(IODIR) != 0x00)
        mask = 0xFFFF; /* wrong chip: hold every LED on as a visible fault */

    spi_init();
    mcp23s17_write(IODIRA, 0x00);
    if (mcp23s17_read(IODIRA) != 0x00)
        mask = 0xFFFF;

    while (1)
    {
        for (i = 0; i < 16; i++)
        {
            mask = (uint16_t)((mask << 1) | 1);
            set_leds(mask);
            _delay_ms(120);
        }
        for (i = 0; i < 16; i++)
        {
            mask = (uint16_t)(mask << 1);
            set_leds(mask);
            _delay_ms(120);
        }
        _delay_ms(400);
    }
}
