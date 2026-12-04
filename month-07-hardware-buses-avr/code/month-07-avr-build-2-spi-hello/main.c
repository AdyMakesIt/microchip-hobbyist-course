/*
 * Month 7 (ATmega328P) - Build 2: SPI hello (the MCP23S17)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * Bus      : SPI. SCK = PB5 (pin 19), MOSI = PB3 (pin 17), MISO = PB4 (pin 18),
 *            CS = PB2 (pin 16)
 * Expander : MCP23S17 at hardware address 0 (A2, A1, A0 tied to GND); GPA0 drives D9
 *
 * What it does: the LED on GPA0 turns on and off once a second.  After setting
 * the expander's direction register the program reads it back; if the value is
 * wrong the LED blinks fast (ten times a second) so the fault is visible.
 *
 * The ATmega328P's SPI module shifts each byte out and in at the same time.
 * PB2 is the chip select: it must be low while we talk and high when we finish.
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

int main(void)
{
    uint8_t ok;

    spi_init();
    mcp23s17_write(IODIRA, 0x00); /* all eight port A pins are outputs */
    ok = (mcp23s17_read(IODIRA) == 0x00);

    while (1)
    {
        mcp23s17_write(GPIOA, 0x01); /* GPA0 high: D9 on  */
        _delay_ms(ok ? 500 : 100);
        mcp23s17_write(GPIOA, 0x00); /* GPA0 low:  D9 off */
        _delay_ms(ok ? 500 : 100);
    }
}
