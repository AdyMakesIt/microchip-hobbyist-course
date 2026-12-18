/*
 * Month 5 - Build 3: Memory that survives power-off  (Try this: press-and-hold reset + two counters)
 *
 * Chip     : PIC24FJ64GA002-I/SP talking to a 24LC512 I2C EEPROM (address 0x50)
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 * Button   : RA1 (pin 3) -> button -> GND (with a 10k pull-up to 3.3 V)
 *
 * Two extras over the build:
 *   1. Two counters: the power-up counter lives at addresses 0 and 1 (as in
 *      the build), and a second counter for button presses lives at 0x0100 and
 *      0x0101. Not 0 and 1 again, because those already hold the power-up
 *      counter: each counter gets its own two bytes so they do not overlap.
 *   2. Press-and-hold to reset: holding the button for 3 seconds sets BOTH
 *      counters back to 0.
 *
 * All the I2C and EEPROM helpers are unchanged from the build.
 */

#include <xc.h>

/* ---- Configuration bits: how the chip starts up ------------------------- */
#pragma config JTAGEN   = OFF    /* JTAG off: its pins are free for other uses   */
#pragma config GCP      = OFF    /* no code protection                           */
#pragma config GWRP     = OFF    /* no write protection                          */
#pragma config ICS      = PGx1   /* programmer on PGEC1 / PGED1 (pins 5 and 4)   */
#pragma config FWDTEN   = OFF    /* watchdog OFF, or the chip keeps resetting    */
#pragma config WINDIS   = OFF
#pragma config FWPSA    = PR32
#pragma config WDTPS    = PS1
#pragma config POSCMOD  = NONE   /* no external crystal                          */
#pragma config OSCIOFNC = ON
#pragma config FCKSM    = CSDCMD
#pragma config FNOSC    = FRC    /* start on the internal 8 MHz oscillator       */

#define FCY 4000000UL            /* instruction clock: 8 MHz / 2 = 4 MHz          */
#include <libpic30.h>            /* provides __delay_ms() and __delay_us()        */

/* ---- Pins ----------------------------------------------------------------
 * Heartbeat LED : RA0 (pin 2)
 * Button        : RA1 (pin 3), with an external 10k pull-up to 3.3 V
 * I2C           : SCL on RB8 (pin 17), SDA on RB9 (pin 18)
 * Eight LEDs    : RB2, RB3, RB10, RB11, RB12, RB13, RB14, RB15 (bit 0 .. bit 7)
 */
#define HEARTBEAT  0x0001    /* RA0, on LATA                       */
#define BUTTON     0x0002    /* RA1, on PORTA                      */
#define SCL        0x0100    /* RB8                                */
#define SDA        0x0200    /* RB9                                */
#define LED_MASK   0xFC0C    /* the eight LED pins on port B       */

/* Where the two counters live. The power-up counter keeps the build's addresses
 * 0 and 1; the press counter gets its own pair at 0x0100 so the two never overlap. */
#define ADDR_POWERUPS   0x0000
#define ADDR_PRESSES    0x0100

/* Show an 8-bit value on the eight LEDs. Bits 0 and 1 go to RB2 and RB3; bits 2..7 go to RB10..RB15. */
static void showLeds(unsigned char value)
{
    unsigned int bits = (unsigned int)((value & 0x03) << 2) | (unsigned int)((unsigned int)(value >> 2) << 10);
    LATB = (unsigned int)((LATB & ~LED_MASK) | bits);
}

/* ---- I2C "by hand" (the same routines as Months 2 and 4, on port B) ------ */
#define I2C_DELAY()  __delay_us(5)

static void sdaRelease(void)  { TRISB |= SDA;  }
static void sdaLow(void)      { TRISB &= ~SDA; }
static void sclRelease(void)  { TRISB |= SCL;  }
static void sclLow(void)      { TRISB &= ~SCL; }
static unsigned char sdaRead(void) { return (PORTB & SDA) ? 1 : 0; }

static void i2cStart(void)
{
    sdaRelease(); sclRelease(); I2C_DELAY();
    sdaLow();                   I2C_DELAY();
    sclLow();                   I2C_DELAY();
}

static void i2cStop(void)
{
    sdaLow();                   I2C_DELAY();
    sclRelease();               I2C_DELAY();
    sdaRelease();               I2C_DELAY();
}

static unsigned char i2cWrite(unsigned char data)
{
    unsigned char n, ack;

    for (n = 0; n < 8; n++)
    {
        if (data & 0x80) sdaRelease(); else sdaLow();
        I2C_DELAY();
        sclRelease();           I2C_DELAY();
        sclLow();               I2C_DELAY();
        data = (unsigned char)(data << 1);
    }
    sdaRelease();
    I2C_DELAY();
    sclRelease();               I2C_DELAY();
    ack = (sdaRead() == 0);
    sclLow();                   I2C_DELAY();
    return ack;
}

static unsigned char i2cRead(unsigned char sendAck)
{
    unsigned char n, data = 0;

    sdaRelease();
    for (n = 0; n < 8; n++)
    {
        sclRelease();           I2C_DELAY();
        data = (unsigned char)(data << 1);
        if (sdaRead()) data |= 0x01;
        sclLow();               I2C_DELAY();
    }
    if (sendAck) sdaLow(); else sdaRelease();
    I2C_DELAY();
    sclRelease();               I2C_DELAY();
    sclLow();                   I2C_DELAY();
    sdaRelease();               I2C_DELAY();
    return data;
}

/* ---- The 24LC512 EEPROM (I2C address 0x50: its A0, A1, A2 pins are wired to GND) ---- */
#define EE_WRITE  0xA0
#define EE_READ   0xA1

/* Write 'count' bytes starting at a 16-bit address. All bytes must lie in the same 128-byte page. */
static unsigned char eeWrite(unsigned int address, const unsigned char *data, unsigned char count)
{
    unsigned char ok, i;

    i2cStart();
    ok  = i2cWrite(EE_WRITE);
    ok &= i2cWrite((unsigned char)(address >> 8));
    ok &= i2cWrite((unsigned char)(address & 0xFF));
    for (i = 0; i < count; i++) ok &= i2cWrite(data[i]);
    i2cStop();
    return ok;
}

/* While the chip is storing data it does not answer its address. "ACK polling": keep knocking until it answers. */
static unsigned char eeWaitReady(void)
{
    unsigned char tries, ack;

    for (tries = 0; tries < 50; tries++)
    {
        i2cStart();
        ack = i2cWrite(EE_WRITE);
        i2cStop();
        if (ack) return 1;
        __delay_us(200);
    }
    return 0;
}

/* Read 'count' bytes starting at a 16-bit address. */
static unsigned char eeRead(unsigned int address, unsigned char *data, unsigned char count)
{
    unsigned char ok, i;

    i2cStart();
    ok  = i2cWrite(EE_WRITE);
    ok &= i2cWrite((unsigned char)(address >> 8));
    ok &= i2cWrite((unsigned char)(address & 0xFF));
    i2cStart();
    ok &= i2cWrite(EE_READ);
    for (i = 0; i < count; i++) data[i] = i2cRead((unsigned char)(i < count - 1));
    i2cStop();
    return ok;
}

/* If something is wrong, flash the heartbeat LED 'code' times, pause, repeat, forever. */
static void fault(unsigned char code)
{
    unsigned char n;

    showLeds(0x00);
    while (1)
    {
        for (n = 0; n < code; n++)
        {
            LATA |= HEARTBEAT;  __delay_ms(200);
            LATA &= ~HEARTBEAT; __delay_ms(200);
        }
        __delay_ms(1000);
    }
}

static void setup(void)
{
    CLKDIV   = 0x0000;           /* run the internal oscillator at its full 8 MHz        */
    AD1PCFG  = 0xFFFF;           /* every pin digital (a 1 means "digital" on this chip) */
    LATA     = 0x0000;
    LATB     = 0x0000;           /* SDA and SCL latch bits stay LOW                      */
    TRISA    = 0xFFFE;           /* RA0 (heartbeat) is an output, the rest inputs        */
    TRISB    = (unsigned int)~LED_MASK;   /* LED pins are outputs; the I2C pins are released inputs */
}

/* Read a 16-bit counter from a 16-bit address. A brand-new EEPROM reads all 1s: return 0 then. */
static unsigned int loadCounter(unsigned int address)
{
    unsigned char bytes[2];

    if (!eeRead(address, bytes, 2)) fault(2);
    return (unsigned int)(bytes[0] | ((unsigned int)bytes[1] << 8));
}

/* Store a 16-bit counter at a 16-bit address (low byte first), wait, then read it back to check. */
static void saveCounter(unsigned int address, unsigned int counter)
{
    unsigned char bytes[2], check[2];

    bytes[0] = (unsigned char)(counter & 0xFF);
    bytes[1] = (unsigned char)(counter >> 8);

    if (!eeWrite(address, bytes, 2)) fault(1);
    if (!eeWaitReady())             fault(4);
    if (!eeRead(address, check, 2)) fault(2);
    if (check[0] != bytes[0] || check[1] != bytes[1]) fault(3);
}

int main(void)
{
    unsigned int  powerUps, presses;
    unsigned char down;
    unsigned char wasDown = 0, ticks = 0, holdTicks = 0;

    setup();

    powerUps = loadCounter(ADDR_POWERUPS);
    if (powerUps == 0xFFFF) powerUps = 0;
    presses  = loadCounter(ADDR_PRESSES);
    if (presses  == 0xFFFF) presses  = 0;

    powerUps++;                                        /* one more power-up */
    saveCounter(ADDR_POWERUPS, powerUps);
    showLeds((unsigned char)powerUps);                 /* the LEDs show the power-up count */

    while (1)
    {
        down = ((PORTA & BUTTON) == 0);                /* 0 = pressed (pulled to GND)   */

        if (down)
        {
            holdTicks++;
            if (holdTicks >= 300)                      /* held for 3 seconds: reset both */
            {
                powerUps = 0;
                presses  = 0;
                saveCounter(ADDR_POWERUPS, 0);
                saveCounter(ADDR_PRESSES, 0);
                showLeds(0x00);
            }
        }
        else
        {
            holdTicks = 0;                             /* let go: count down again   */
            if (wasDown)                               /* ...but it was just pressed  */
            {
                presses++;
                saveCounter(ADDR_PRESSES, presses);
                showLeds((unsigned char)presses);      /* show the press count now   */
            }
        }
        wasDown = down;

        ticks++;                                       /* heartbeat: toggle every 50 x 10 ms */
        if (ticks >= 50) { ticks = 0; LATA ^= HEARTBEAT; }

        __delay_ms(10);
    }
}
