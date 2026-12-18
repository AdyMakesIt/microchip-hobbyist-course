/*
 * Month 1 - Build 2: A button controls the LED  (Try this: toggle)
 *
 * Chip     : PIC16F18857-I/SP (28-pin SPDIP)
 * Compiler : MPLAB XC8
 * Supply   : 5 V
 * Clock    : 1 MHz internal oscillator
 * LED      : RC3 (pin 14) -> 680 ohm -> LED -> GND
 * Button   : RA0 (pin 2)  -> button -> GND
 *
 * What it does: each press of the button flips the LED (on, off, on...).
 *
 * The problem the exercise asks about is contact bounce: one press is read
 * many times, so a naive "toggle while pressed" flips the LED several times
 * in a row. The fix is to act only on the EDGE - the moment the button first
 * becomes pressed - and to wait out the bounce before and after it.
 */

#include <xc.h>

#pragma config FEXTOSC  = OFF
#pragma config RSTOSC   = HFINT1
#pragma config CLKOUTEN = OFF
#pragma config CSWEN    = ON
#pragma config FCMEN    = OFF
#pragma config MCLRE    = ON
#pragma config PWRTE    = OFF
#pragma config WDTE     = OFF
#pragma config LVP      = ON
#pragma config CP       = OFF

#define _XTAL_FREQ 1000000UL

#define LED     0x08             /* RC3 */
#define BUTTON  0x01             /* RA0 */

void main(void)
{
    unsigned char ledOn = 0;
    unsigned char wasPressed = 0;

    ANSELA = 0x00;               /* ports A and C are digital             */
    ANSELC = 0x00;

    LATC   = 0x00;
    TRISC  = 0xF7;               /* RC3 is an output                      */

    TRISA  = 0xFF;               /* port A: all inputs                    */
    WPUA   = BUTTON;             /* weak pull-up on RA0 only              */

    while (1)
    {
        /* 0 means the button is pressed. */
        unsigned char pressed = ((PORTA & BUTTON) == 0);

        /* Only act on the first read of a new press. */
        if (pressed && !wasPressed)
        {
            __delay_ms(30);      /* wait out contact bounce */
            ledOn = !ledOn;      /* flip the LED           */
            if (ledOn)
                LATC |= LED;
            else
                LATC &= ~LED;
        }

        wasPressed = pressed;
    }
}
