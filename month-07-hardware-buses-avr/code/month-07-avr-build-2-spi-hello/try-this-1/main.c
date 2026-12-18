/*
 * Month 7 (ATmega328P) - Build 2: SPI hello (the MCP23S17)
 *   (Try this: write both ports in one CS-low period)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Bus      : SPI. SCK = PB5 (pin 19), MOSI = PB3 (pin 17), MISO = PB4 (pin 18),
 *            CS = PB2 (pin 16)
 * Expander : MCP23S17 at hardware address 0 (A2, A1, A0 tied to GND);
 *            GPA0 drives D9, GPB0 drives D10
 *
 * One extra over the build: both ports are written in a SINGLE CS-low period.
 * The expander's address pointer increments by itself, so after the command
 * byte and the address of GPIOA (0x12) the next data byte lands in GPIOB
 * (0x13).  The two LEDs therefore change together in one transaction.
 *
 * The SPI setup and the read helper are unchanged from the build.
 */

#ifndef F_CPU
#define F_CPU 1000000UL
#endif

#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

#define MCP23S17_WRITE 0x40 /* opcode 0100 A2 A1 A0 0, address 0 */
#define MCP23S17_READ 0x41  /* opcode 0100 A2 A1 A0 1, address 0 */

#define IODIRA 0x00 /* port A direction: 0 = output */
#define GPIOA 0x12  /* port A pins                 */
#define GPIOB 0x13  /* port B pins                 */

static void spi_init(void)
{
    DDRB |= (1 << PB2) | (1 << PB3) | (1 << PB5); /* CS, MOSI and SCK are outputs */
    PORTB |= (1 << PB2);                          /* CS idle high: nobody selected */
    SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0); /* master, clock = 1 MHz / 16 */
}

static uint8_t spi_transfer(uint8_t byte)
{
    SPDR = byte;
    while ((SPSR & (1 << SPIF)) == 0)
        ;
    return SPDR; /* what came back while our byte went out */
}

static void mcp23s17_write(uint8_t reg, uint8_t value)
{
    PORTB &= (uint8_t)~(1 << PB2); /* CS low: select the expander */
    spi_transfer(MCP23S17_WRITE);
    spi_transfer(reg);
    spi_transfer(value);
    PORTB |= (1 << PB2); /* CS high: release it */
}

static uint8_t mcp23s17_read(uint8_t reg)
{
    uint8_t value;

    PORTB &= (uint8_t)~(1 << PB2);
    spi_transfer(MCP23S17_READ);
    spi_transfer(reg);
    value = spi_transfer(0xFF); /* a dummy byte clocks the answer out */
    PORTB |= (1 << PB2);
    return value;
}

/* Write port A and port B in ONE CS-low period: the address pointer counts up by
 * itself, so the second data byte goes to GPIOB (the register after GPIOA). */
static void mcp23s17_write_ports(uint8_t portA, uint8_t portB)
{
    PORTB &= (uint8_t)~(1 << PB2); /* CS low: select the expander */
    spi_transfer(MCP23S17_WRITE);
    spi_transfer(GPIOA);
    spi_transfer(portA); /* GPIOA value              */
    spi_transfer(portB); /* GPIOB value (auto-count) */
    PORTB |= (1 << PB2); /* CS high: release it      */
}

int main(void)
{
    uint8_t ok;

    spi_init();
    mcp23s17_write(IODIRA, 0x00); /* all eight port A pins are outputs */
    mcp23s17_write(GPIOB, 0x00);  /* and all eight port B pins too      */
    ok = (mcp23s17_read(IODIRA) == 0x00);

    while (1)
    {
        /* Both LEDs change together in a single transaction. */
        mcp23s17_write_ports(0x01, 0x01); /* GPA0 and GPB0 high: D9 and D10 on  */
        _delay_ms(ok ? 500 : 100);
        mcp23s17_write_ports(0x00, 0x00); /* both low: D9 and D10 off           */
        _delay_ms(ok ? 500 : 100);
    }
}
