/*
 * Month 3 - Build 1: Read a knob (ADC bar graph)  (Try this: moving LED + faster heartbeat)
 *
 * Chip     : PIC18F47K42-I/P with an MCP3008 8-channel 10-bit ADC (SPI)
 * Compiler : MPLAB XC8
 * Supply   : 5 V (the MCP3008 measures against the same 5 V)
 * Clock    : 64 MHz internal oscillator
 *
 * Two extras over the build:
 *   1. `bar()` lights ONE LED that moves along the row instead of a growing
 *      bar (a `1 << lit` pattern instead of a mask of `lit` low bits).
 *   2. The heartbeat LED flashes faster as the knob reading goes up.
 *
 * The self-test and the SPI helpers are unchanged from the build.
 */

#include <xc.h>

/* ---- Configuration bits: how the chip starts up ------------------------- */
#pragma config FEXTOSC  = OFF            /* no external crystal            */
#pragma config RSTOSC   = HFINTOSC_64MHZ /* start on the internal 64 MHz   */
#pragma config CLKOUTEN = OFF
#pragma config CSWEN    = ON
#pragma config FCMEN    = OFF
#pragma config WDTE     = OFF            /* watchdog OFF, or it keeps resetting */
#pragma config LVP      = ON
#pragma config XINST    = OFF

#define _XTAL_FREQ 64000000UL            /* tells __delay_ms() the clock speed */

/* ---- Pins ----------------------------------------------------------------
 * The LED bar graph is port D: RD0 (pin 19) ... RD7 (pin 30), one LED each.
 */
#define SCK        0x01      /* RC0 (pin 15): SPI clock, to both chips        */
#define MOSI       0x02      /* RC1 (pin 16): data to the chips               */
#define MISO       0x04      /* RC2 (pin 17): data from the ADC               */
#define CS_ADC     0x08      /* RC3 (pin 18): chip select, MCP3008 (ADC)      */
#define CS_DAC     0x10      /* RC4 (pin 23): chip select, MCP4822 (DAC)      */
#define HEARTBEAT  0x01      /* RB0 (pin 33): heartbeat / fault LED, on LATB  */

#define SPI_DELAY()  __delay_us(1)     /* about 400 kHz: slow and forgiving */

static unsigned char spiTransfer(unsigned char out)
{
    unsigned char n, in = 0;

    for (n = 0; n < 8; n++)
    {
        if (out & 0x80) LATC |= MOSI; else LATC &= ~MOSI;
        out = (unsigned char)(out << 1);
        SPI_DELAY();
        LATC |= SCK;
        SPI_DELAY();
        in = (unsigned char)(in << 1);
        if (PORTC & MISO) in |= 0x01;
        LATC &= ~SCK;
    }
    return in;
}

static unsigned int adcRead(unsigned char channel)
{
    unsigned char high, low;

    LATC &= ~CS_ADC;
    SPI_DELAY();
    spiTransfer(0x01);
    high = spiTransfer((unsigned char)(0x80 | (channel << 4)));
    low  = spiTransfer(0x00);
    LATC |= CS_ADC;
    SPI_DELAY();
    return (unsigned int)(((unsigned int)(high & 0x03) << 8) | low);
}

/* Turn a reading 0..1023 into ONE lit LED that moves along the row (port D). */
static unsigned char bar(unsigned int reading)
{
    unsigned char lit = (unsigned char)((reading * 8UL) / 1024UL);    /* 0 to 7 */
    return (unsigned char)(1u << lit);                                 /* 0x01 to 0x80 */
}

static void fault(unsigned char code)
{
    unsigned char n;

    LATD = 0x00;
    while (1)
    {
        for (n = 0; n < code; n++)
        {
            LATB |= HEARTBEAT;  __delay_ms(200);
            LATB &= ~HEARTBEAT; __delay_ms(200);
        }
        __delay_ms(1000);
    }
}

static void setup(void)
{
    OSCFRQ = 0x08;               /* make sure the internal clock is 64 MHz */

    ANSELB = 0x00; ANSELC = 0x00; ANSELD = 0x00;      /* all digital */
    LATB = 0x00;
    LATC = CS_ADC | CS_DAC;      /* both chip-selects HIGH (chips ignored), clock LOW */
    LATD = 0x00;
    TRISB = 0xFE;                /* RB0 (heartbeat) is an output                 */
    TRISC = 0xE4;                /* RC0, RC1, RC3, RC4 outputs; RC2 (MISO) input */
    TRISD = 0x00;                /* port D: all outputs (the bar graph)          */
}

void main(void)
{
    unsigned char ticks = 0;
    unsigned char beats = 0;       /* how many 10 ms ticks per heartbeat flash */

    setup();

    if (adcRead(7) > 16)   fault(1);     /* tied to GND: must read about 0     */
    if (adcRead(6) < 1007) fault(2);     /* tied to +5 V: must read about 1023 */

    while (1)
    {
        unsigned int reading = adcRead(0);
        LATD = bar(reading);             /* one LED, moving with the knob      */

        /* Faster as the reading goes up: 50 ticks (0.5 s) down to ~5 (50 ms). */
        beats = (unsigned char)(50 - (reading * 45UL) / 1024UL);
        ticks++;
        if (ticks >= beats) { ticks = 0; LATB ^= HEARTBEAT; }

        __delay_ms(10);
    }
}
