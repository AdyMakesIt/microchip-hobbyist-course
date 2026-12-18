/*
 * Month 4 - Build 1: Blink on a new chip  (Try this: the Month 1 dice on PIC16F18446)
 *
 * Chip     : PIC16F18446-I/P (20-pin PDIP)
 * Compiler : MPLAB XC8
 * Supply   : 5 V
 * Clock    : 1 MHz internal oscillator
 * Button   : RA2 (pin 17) -> button -> GND
 *
 * This is the Month 1 dice, ported from the PIC16F18857 to this chip.
 * The seven pips move to RC0..RC6, and the button goes on RA2 (RA0, RA1 and
 * RA3 are not good choices on the 20-pin package: RA0 is not an input here,
 * RA1 is the same pin as MCLR (reset), and RA3 is a supply pin).
 *
 * What it does: the centre LED flashes 3 times to say "ready". Press the
 * button and the dice "rolls" through several faces, then stops on one.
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

#define BUTTON        0x04       /* RA2 */

/* One bit per LED on port C */
#define TOP_LEFT      0x01
#define MID_LEFT      0x02
#define BOTTOM_LEFT   0x04
#define CENTRE        0x08
#define TOP_RIGHT     0x10
#define MID_RIGHT     0x20
#define BOTTOM_RIGHT  0x40

/* Which LEDs are lit for each face. faces[3] is the pattern for a "3". */
const unsigned char faces[7] =
{
    0x00,                                                    /* (unused) */
    CENTRE,                                                  /* 1 */
    TOP_LEFT | BOTTOM_RIGHT,                                 /* 2 */
    TOP_LEFT | CENTRE | BOTTOM_RIGHT,                        /* 3 */
    TOP_LEFT | TOP_RIGHT | BOTTOM_LEFT | BOTTOM_RIGHT,       /* 4 */
    TOP_LEFT | TOP_RIGHT | BOTTOM_LEFT | BOTTOM_RIGHT | CENTRE, /* 5 */
    TOP_LEFT | MID_LEFT | BOTTOM_LEFT |
    TOP_RIGHT | MID_RIGHT | BOTTOM_RIGHT                     /* 6 */
};

unsigned char counter = 0;       /* free-running 0..5 */

void showFace(unsigned char face)
{
    LATC = faces[face];
}

void readyFlash(void)
{
    unsigned char i;
    for (i = 0; i < 3; i++)
    {
        LATC = CENTRE;
        __delay_ms(150);
        LATC = 0x00;
        __delay_ms(150);
    }
}

void rollDice(void)
{
    unsigned char step;

    for (step = 0; step < 15; step++)
    {
        counter++;
        if (counter >= 6) counter = 0;

        showFace(counter + 1);   /* counter is 0..5, faces are 1..6 */

        if (step < 9)       __delay_ms(60);    /* fast at first...      */
        else if (step < 13) __delay_ms(120);   /* ...then slowing down  */
        else                __delay_ms(240);
    }
    /* The last face shown stays lit until the next roll. */
}

void main(void)
{
    ANSELC = 0x00;
    LATC   = 0x00;
    TRISC  = 0x80;               /* RC0..RC6 outputs, RC7 unused input */
    TRISA  = 0xFF;               /* port A: all inputs                 */
    WPUA   = BUTTON;             /* weak pull-up on RA2 only           */

    readyFlash();
    showFace(1);

    while (1)
    {
        counter++;               /* keep counting while we wait        */
        if (counter >= 6) counter = 0;

        if ((PORTA & BUTTON) == 0)
        {
            __delay_ms(30);                  /* wait out contact bounce  */
            if ((PORTA & BUTTON) == 0)       /* still pressed? then it is real */
            {
                rollDice();
                while ((PORTA & BUTTON) == 0)
                {
                    /* wait here until the button is released */
                }
                __delay_ms(30);
            }
        }
    }
}
