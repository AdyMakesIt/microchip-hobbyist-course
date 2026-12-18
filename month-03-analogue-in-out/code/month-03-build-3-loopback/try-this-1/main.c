/*
 * Month 3 - Build 3: Loop the DAC back into the ADC  (Try this: DAC error in millivolts)
 *
 * Chip     : PIC18F47K42-I/P with an MCP3008 (ADC) and an MCP4822 (DAC)
 * Compiler : MPLAB XC8
 * Supply   : 5 V
 * Clock    : 64 MHz internal oscillator
 * Extra wire: DAC channel A output -> ADC channel 1 input
 *
 * The new function `dacError(code)`:
 *   - sets the DAC to `code` millivolts,
 *   - reads the loop-back wire on the ADC,
 *   - returns the error in millivolts (requested minus measured).
 *
 * Its accuracy is limited by the ADC measuring against the supply. We assume
 * the supply is exactly 5.000 V and turn counts into millivolts with
 * `counts * 5000 / 1024`. If the supply is really 5.1 V, every reading is
 * about 2% high, so the "millivolts" the error reports are only as good as
 * that assumption.
 *
 * The self-tests and the SPI helpers are unchanged from the build.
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

/* ---- Pins ---------------------------------------------------------------- */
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

static unsigned char bar(unsigned int reading)
{
    unsigned char lit = (unsigned char)((reading * 9UL) / 1024UL);    /* 0 to 8 */
    return (unsigned char)((1u << lit) - 1u);                         /* 0x00 to 0xFF */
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

static void dacWrite(unsigned char channel, unsigned int value)
{
    unsigned int word = (unsigned int)(0x1000 | (value & 0x0FFF));
    if (channel) word |= 0x8000;                                       /* channel B */

    LATC &= ~CS_DAC;
    SPI_DELAY();
    spiTransfer((unsigned char)(word >> 8));
    spiTransfer((unsigned char)(word & 0xFF));
    LATC |= CS_DAC;
    SPI_DELAY();
}

/* The DAC's error, in millivolts, for a requested output of 'code'.
 * We set the DAC, read the loop-back wire on the ADC and convert the counts
 * to millivolts against the assumed 5.000 V supply. */
static signed int dacError(unsigned int code)
{
    unsigned int reading = adcRead(1);                    /* loop-back: channel 1 */
    unsigned int measured = (unsigned int)(reading * 5000UL) / 1024UL;
    return (signed int)code - (signed int)measured;       /* requested minus actual */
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

static void loopbackTest(void)
{
    static const unsigned int millivolts[4] = { 500, 1500, 2500, 3500 };
    unsigned int reading, previous = 0;
    unsigned char i;

    for (i = 0; i < 4; i++)
    {
        dacWrite(0, millivolts[i]);
        __delay_ms(5);
        reading = adcRead(1);
        if (reading < previous + 60) fault(3);
        previous = reading;
    }
    if (previous < 600 || previous > 850) fault(3);
}

void main(void)
{
    unsigned char ticks = 0, rising = 1;
    unsigned int  code = 0;

    setup();

    if (adcRead(7) > 16)   fault(1);
    if (adcRead(6) < 1007) fault(2);
    loopbackTest();

    while (1)
    {
        dacWrite(0, code);                    /* the DAC outputs "code" millivolts...      */
        __delay_ms(2);
        LATD = bar(adcRead(1));               /* ...the ADC measures it, we show the bar   */

        if (rising)
        {
            code += 41;
            if (code >= 4095) { code = 4095; rising = 0; }
        }
        else
        {
            if (code <= 41) { code = 0; rising = 1; }
            else code -= 41;
        }

        ticks++;
        if (ticks >= 50) { ticks = 0; LATB ^= HEARTBEAT; }

        __delay_ms(10);
    }
}
