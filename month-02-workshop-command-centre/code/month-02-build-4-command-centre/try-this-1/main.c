/*
 * Month 2 - Build 4: Workshop Command Centre  (Try this: bounce + beep + both-off)
 *
 * Chip     : PIC18F47K42-I/P (40-pin PDIP) talking to MCP23017 (I2C address 0x20)
 * Compiler : MPLAB XC8
 * Supply   : 5 V
 * Clock    : 64 MHz internal oscillator
 * Button 1 : MCP23017 GPB0 (pin 1) -> button -> GND    MODE
 * Button 2 : MCP23017 GPB1 (pin 2) -> button -> GND    SPEED
 * LEDs     : MCP23017 GPA0..GPA7, each through 680 ohm
 * Piezo    : RD3 (pin 22) -> 100 ohm -> piezo -> GND
 *
 * Three extras over the build:
 *   1. A fourth animation, a "bounce": a single light runs right, then back
 *      left. It needs one extra variable for the direction.
 *   2. The beep is different for MODE and SPEED (the `125` and the `200` change).
 *   3. Holding BOTH buttons together switches all the LEDs off.
 *
 * Only the animation, beep and button parts differ; the I2C and expander
 * helpers are unchanged from the build.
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
#define LED        0x01      /* RD0 (pin 19): heartbeat / fault LED, on LATD  */
#define PIEZO      0x08      /* RD3 (pin 22): piezo, on LATD                  */
#define SCL        0x08      /* RC3 (pin 18): I2C clock line, on port C       */
#define SDA        0x10      /* RC4 (pin 23): I2C data line, on port C        */

/* ---- The MCP23017 expander ---------------------------------------------- */
#define MCP_WRITE  0x40      /* address 0x20 (A0=A1=A2=GND), shifted left, + write bit 0 */
#define MCP_READ   0x41      /* the same address with the read bit 1                      */

#define IODIRA     0x00      /* 1 = input, 0 = output  (port A)          */
#define IODIRB     0x01      /* 1 = input, 0 = output  (port B)          */
#define GPPUB      0x0D      /* 1 = turn on the internal pull-up (port B) */
#define GPIOB      0x13      /* read the 8 pins of port B                 */
#define OLATA      0x14      /* levels to drive on port A outputs         */

#define I2C_DELAY()  __delay_us(5)   /* about 100 kHz: slow and forgiving */

static void sdaRelease(void)  { TRISC |= SDA;  }    /* let go: line goes HIGH */
static void sdaLow(void)      { TRISC &= ~SDA; }    /* pull the line LOW      */
static void sclRelease(void)  { TRISC |= SCL;  }
static void sclLow(void)      { TRISC &= ~SCL; }
static unsigned char sdaRead(void) { return (PORTC & SDA) ? 1 : 0; }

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

static unsigned char mcpWrite(unsigned char reg, unsigned char value)
{
    unsigned char ok;

    i2cStart();
    ok  = i2cWrite(MCP_WRITE);
    ok &= i2cWrite(reg);
    ok &= i2cWrite(value);
    i2cStop();
    return ok;
}

static unsigned char mcpRead(unsigned char reg, unsigned char *value)
{
    unsigned char ok;

    i2cStart();
    ok  = i2cWrite(MCP_WRITE);
    ok &= i2cWrite(reg);
    i2cStart();
    ok &= i2cWrite(MCP_READ);
    *value = i2cRead(0);
    i2cStop();
    return ok;
}

static void fault(unsigned char code)
{
    unsigned char n;

    while (1)
    {
        for (n = 0; n < code; n++)
        {
            LATD |= LED;  __delay_ms(200);
            LATD &= ~LED; __delay_ms(200);
        }
        __delay_ms(1000);
    }
}

static void setup(void)
{
    OSCFRQ = 0x08;               /* make sure the internal clock is 64 MHz */

    ANSELC = 0x00;               /* ports C and D are digital              */
    ANSELD = 0x00;
    LATC   = 0x00;               /* SDA and SCL latch bits stay LOW        */
    LATD   = 0x00;
    TRISC  = 0xFF;               /* all of port C inputs = I2C lines released */
    TRISD  = 0xF6;               /* RD0 (LED) and RD3 (piezo) are outputs  */
}

#define MODE_BUTTON   0x01   /* GPB0 */
#define SPEED_BUTTON  0x02   /* GPB1 */

/* How many 10 ms ticks between animation steps: 400 ms, 200 ms, 100 ms */
const unsigned char stepTicks[3] = { 40, 20, 10 };

unsigned char mode    = 0;
unsigned char speed   = 0;
unsigned char pattern = 0x01;
unsigned char dirUp   = 1;        /* bounce direction: 1 = right, 0 = left */

/* A short click-beep. length is the number of toggles, halfPeriod the
 * microseconds between them. MODE and SPEED use different values. */
static void beep(unsigned char length, unsigned char halfPeriod)
{
    unsigned char n, i;
    for (n = 0; n < length; n++)
    {
        LATD ^= PIEZO;
        for (i = halfPeriod / 5; i > 0; i--)
        {
            __delay_us(5);
        }
    }
    LATD &= ~PIEZO;                    /* leave the piezo pin LOW */
}

static void show(void)
{
    if (!mcpWrite(OLATA, pattern)) fault(1);
}

/* Move the animation on by one step. */
static void nextStep(void)
{
    if (mode == 0)                     /* running light */
    {
        pattern = (unsigned char)(pattern << 1);
        if (pattern == 0) pattern = 0x01;
    }
    else if (mode == 1)                /* filling bar */
    {
        if (pattern == 0xFF) pattern = 0x00;
        else pattern = (unsigned char)((pattern << 1) | 0x01);
    }
    else if (mode == 2)                /* alternate */
    {
        pattern = (pattern == 0xAA) ? 0x55 : 0xAA;
    }
    else                               /* mode 3: bounce right, then left */
    {
        if (pattern == 0)
        {
            pattern = 0x01;
            dirUp = 1;
        }
        else if (dirUp)
        {
            pattern = (unsigned char)(pattern << 1);
            if (pattern == 0x80) { dirUp = 0; }    /* reached the top end: turn round */
        }
        else
        {
            pattern = (unsigned char)(pattern >> 1);
            if (pattern == 0x01) { dirUp = 1; }    /* back to the bottom */
        }
    }
}

/* Start the current mode from its first picture. */
static void restartMode(void)
{
    if (mode == 0)      pattern = 0x01;
    else if (mode == 1) pattern = 0x01;
    else if (mode == 2) pattern = 0xAA;
    else                { pattern = 0x01; dirUp = 1; }
    show();
}

void main(void)
{
    unsigned char buttons, ok;
    unsigned char modeDown, speedDown;
    unsigned char modeWas = 0, speedWas = 0;
    unsigned char ticks = 0, beatTicks = 0;

    setup();

    ok  = mcpWrite(IODIRA, 0x00);      /* port A: all outputs (the LEDs)    */
    ok &= mcpWrite(IODIRB, 0xFF);      /* port B: all inputs (the buttons)  */
    ok &= mcpWrite(GPPUB,  0xFF);      /* port B: internal pull-ups on      */
    if (!ok) fault(1);

    mcpWrite(OLATA, 0xFF);             /* lamp test */
    beep(200, 125);                    /* MODE: a longer, lower beep */
    __delay_ms(400);
    restartMode();

    while (1)
    {
        if (!mcpRead(GPIOB, &buttons)) fault(2);

        modeDown  = ((buttons & MODE_BUTTON)  == 0);
        speedDown = ((buttons & SPEED_BUTTON) == 0);

        /* Both buttons together: switch all the LEDs off. */
        if (modeDown && speedDown)
        {
            pattern = 0x00;
            show();
        }
        else
        {
            if (modeDown && !modeWas)      /* MODE pressed */
            {
                mode++;
                if (mode >= 4) mode = 0;
                restartMode();
                ticks = 0;
                beep(200, 125);            /* MODE: longer, lower beep */
            }
            if (speedDown && !speedWas)    /* SPEED pressed */
            {
                speed++;
                if (speed >= 3) speed = 0;
                beep(100, 80);             /* SPEED: shorter, higher beep */
            }
        }
        modeWas  = modeDown;
        speedWas = speedDown;

        ticks++;
        if (ticks >= stepTicks[speed] && !(modeDown && speedDown))
        {
            ticks = 0;
            nextStep();
            show();
        }

        beatTicks++;                   /* heartbeat: toggle every 50 x 10 ms */
        if (beatTicks >= 50)
        {
            beatTicks = 0;
            LATD ^= LED;
        }

        __delay_ms(10);                /* the 10 ms tick; also hides button bounce */
    }
}
