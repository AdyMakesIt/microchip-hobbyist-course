/*
 * Month 4 - Build 3: The binary clock  (Try this: compressed bar + 12-hour AM/PM)
 *
 * Chip     : PIC16F18446-I/P (20-pin PDIP) talking to an MCP7940N clock chip (I2C address 0x6F)
 * Compiler : MPLAB XC8
 * Supply   : 5 V
 * Clock    : 1 MHz internal oscillator
 * Button   : RA2 (pin 17) -> button -> GND
 *
 * Two extras over the build:
 *   1. A mode that shows "seconds + 1 minute" as a BAR. That value runs 0..59
 *      (sixty LEDs would be needed), so it is compressed: each LED stands for
 *      8 seconds (0..7), so 60 steps become 8 LEDs.
 *   2. A 12-hour display with an AM/PM LED. The clock chip does the conversion:
 *      bit 6 of the hours register switches it to 12-hour mode, and then bit 5
 *      of that register reads 1 for PM and 0 for AM.
 *
 * The clock start-up, I2C and BCD helpers are unchanged from the build.
 */

#include <xc.h>

/* ---- Configuration bits: how the chip starts up ------------------------- */
#pragma config FEXTOSC  = OFF    /* no external crystal                   */
#pragma config RSTOSC   = HFINT1 /* start on the internal 1 MHz clock     */
#pragma config CLKOUTEN = OFF
#pragma config CSWEN    = ON
#pragma config FCMEN    = OFF
#pragma config WDTE     = OFF    /* watchdog OFF, or the chip keeps resetting */
#pragma config LVP      = ON
#pragma config CP       = OFF

#define _XTAL_FREQ 1000000UL     /* tells __delay_ms() the clock speed    */

/* ---- Pins ----------------------------------------------------------------
 * LEDs: RC0..RC7 on port C (pins 16, 15, 14, 7, 6, 5, 8, 9).
 * I2C : SDA on RB4 (pin 13), SCL on RB6 (pin 11).
 * Button: RA2 (pin 17), with the chip's pull-up.
 */
#define SDA        0x10      /* RB4 */
#define SCL        0x40      /* RB6 */
#define BUTTON     0x04      /* RA2 */

#define RTC_WRITE  0xDE      /* the clock chip's I2C address 0x6F, shifted left, + write bit 0 */
#define RTC_READ   0xDF      /* the same with the read bit 1                                    */
#define REG_SEC    0x00      /* seconds, and bit 7 = "start the oscillator"                    */
#define REG_MIN    0x01
#define REG_HOUR   0x02      /* bit 6 = 12-hour mode, bit 5 = AM/PM in 12-hour mode            */
#define REG_WKDAY  0x03      /* bit 5 = OSCRUN: the 32.768 kHz crystal is running              */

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

static unsigned char rtcWrite(unsigned char reg, unsigned char value)
{
    unsigned char ok;
    i2cStart();
    ok  = i2cWrite(RTC_WRITE);
    ok &= i2cWrite(reg);
    ok &= i2cWrite(value);
    i2cStop();
    return ok;
}

static unsigned char rtcRead(unsigned char reg, unsigned char *value)
{
    unsigned char ok;
    i2cStart();
    ok  = i2cWrite(RTC_WRITE);
    ok &= i2cWrite(reg);
    i2cStart();
    ok &= i2cWrite(RTC_READ);
    *value = i2cRead(0);
    i2cStop();
    return ok;
}

/* Read the clock, keeping the 12-hour/AM-PM bits so the program can see them. */
static unsigned char rtcReadTime(unsigned char *sec, unsigned char *min, unsigned char *hour, unsigned char *ampm)
{
    unsigned char ok;
    i2cStart();
    ok  = i2cWrite(RTC_WRITE);
    ok &= i2cWrite(REG_SEC);
    i2cStart();
    ok &= i2cWrite(RTC_READ);
    *sec   = i2cRead(1);
    *min   = i2cRead(1);
    *hour  = i2cRead(0);
    i2cStop();
    *sec  &= 0x7F;
    *min  &= 0x7F;
    *ampm  = (unsigned char)((*hour & 0x20) ? 1 : 0);   /* bit 5 = 1 for PM, 0 for AM */
    *hour &= 0x1F;                                      /* keep the 12-hour digits  */
    return ok;
}

static unsigned char fromBcd(unsigned char b) { return (unsigned char)(((b >> 4) * 10) + (b & 0x0F)); }
static unsigned char toBcd(unsigned char v)   { return (unsigned char)(((v / 10) << 4) | (v % 10)); }

static void fault(unsigned char code)
{
    unsigned char n;
    LATC = 0x00;
    while (1)
    {
        for (n = 0; n < code; n++)
        {
            LATC = 0x01; __delay_ms(200);
            LATC = 0x00; __delay_ms(200);
        }
        __delay_ms(1000);
    }
}

static unsigned char digit(char c) { return (unsigned char)(c - '0'); }

/* Set the time and switch the hours register to 12-hour mode (bit 6 = 1). */
static void rtcSetToBuildTime(void)
{
    unsigned char hours   = (unsigned char)(digit(__TIME__[0]) * 10 + digit(__TIME__[1]));
    unsigned char minutes = (unsigned char)(digit(__TIME__[3]) * 10 + digit(__TIME__[4]));
    unsigned char seconds = (unsigned char)(digit(__TIME__[6]) * 10 + digit(__TIME__[7]));
    unsigned char ok;

    /* If the build-time hour is past noon, ask for PM. Hours above 12 in the
     * 12-hour register are written as the 12-hour value. */
    if (hours > 12) hours = (unsigned char)(hours - 12);

    ok  = rtcWrite(REG_HOUR, (unsigned char)(toBcd(hours) | 0x40));   /* bit 6 = 12-hour mode */
    ok &= rtcWrite(REG_MIN,  toBcd(minutes));
    ok &= rtcWrite(REG_SEC,  (unsigned char)(0x80 | toBcd(seconds)));
    if (!ok) fault(1);
}

static void startClock(void)
{
    unsigned char flags, waited = 0;

    if (!rtcRead(REG_WKDAY, &flags)) fault(1);
    if (flags & 0x20) return;

    rtcSetToBuildTime();
    do
    {
        __delay_ms(10);
        if (!rtcRead(REG_WKDAY, &flags)) fault(1);
        waited++;
    } while (!(flags & 0x20) && waited < 200);
    if (!(flags & 0x20)) fault(3);
}

static void setup(void)
{
    ANSELA = 0x00; ANSELB = 0x00; ANSELC = 0x00;           /* all digital */
    LATB   = 0x00;                                         /* SDA and SCL latch bits stay LOW */
    LATC   = 0x00;
    TRISA  = 0xFF;                                         /* port A inputs (the button)     */
    WPUA   = BUTTON;                                       /* weak pull-up on RA2            */
    TRISB  = 0xFF;                                         /* port B inputs: I2C lines released */
    TRISC  = 0x00;                                         /* port C: all outputs (LEDs)     */
}

void main(void)
{
    unsigned char sec, min, hour, ampm, flags;
    unsigned char mode = 0;
    unsigned char down, wasDown = 0, ticks = 0;
    unsigned char value, indicator;

    setup();
    startClock();

    /* Make sure we are in 12-hour mode (bit 6 of the hours register = 1). */
    if (!rtcRead(REG_HOUR, &flags)) fault(1);
    if (!(flags & 0x40)) { rtcWrite(REG_HOUR, (unsigned char)(flags | 0x40)); }
    if (!rtcReadTime(&sec, &min, &hour, &ampm)) fault(2);

    while (1)
    {
        down = ((PORTA & BUTTON) == 0);              /* 0 = pressed (pulled to GND)   */
        if (down && !wasDown)                        /* the moment it goes down       */
        {
            mode++;
            if (mode >= 4) mode = 0;
        }
        wasDown = down;

        ticks++;                                     /* read the clock 10 times a second */
        if (ticks >= 10)
        {
            ticks = 0;
            if (!rtcReadTime(&sec, &min, &hour, &ampm)) fault(2);
        }

        if (mode == 0)                               /* seconds as a binary value */
        {
            value = fromBcd(sec);  indicator = 0x00;
        }
        else if (mode == 1)                          /* minutes: RC6 is the mode LED */
        {
            value = fromBcd(min);  indicator = 0x40;
        }
        else if (mode == 2)                          /* hours in 12-hour mode: RC7 lit */
        {
            value = fromBcd(hour); indicator = 0x80;
        }
        else                                         /* seconds + 1 minute, as a bar */
        {
            unsigned char steps = (unsigned char)(fromBcd(sec) + 60u); /* 0..59 */
            value = (unsigned char)((1u << (steps / 8u)) - 1u);        /* 0..7 LEDs */
            indicator = 0x00;
        }

        if (mode == 2 && ampm) LATC = (unsigned char)(value | indicator | 0x01); /* PM: RC0 lit */
        else                  LATC = (unsigned char)(value | indicator);

        __delay_ms(10);                              /* the 10 ms tick; also hides button bounce */
    }
}
