/*
 * Month 1 (ATmega328P) - Build 2: A button controls the LED  (Try this: toggle)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (factory setting)
 * LED      : PD3 (pin 5)  -> 680 ohm -> LED -> GND
 * Button   : PC0 (pin 23) -> button -> GND
 *
 * What it does: each press of the button flips the LED (on, off, on...).
 *
 * The problem the exercise asks about is contact bounce: one press is read
 * many times, so a naive "toggle while pressed" flips the LED several times
 * in a row. The fix is to act only on the EDGE - the moment the button first
 * becomes pressed - and to wait out the bounce before and after it.
 */

#ifndef F_CPU
#define F_CPU 1000000UL
#endif

#include <avr/io.h>
#include <util/delay.h>

#define LED (1 << PD3)    /* port D, bit 3 */
#define BUTTON (1 << PC0) /* port C, bit 0 */

int main(void)
{
    unsigned char ledOn = 0;
    unsigned char wasPressed = 0;

    DDRD |= LED; /* LED pin: output                        */

    DDRC &= ~BUTTON; /* button pin: input (DDR bit = 0)        */
    PORTC |= BUTTON; /* for an INPUT, PORT bit = 1 turns on the pull-up */

    while (1)
    {
        /* Read the button with the pull-up: 0 = pressed. */
        unsigned char pressed = ((PINC & BUTTON) == 0);

        /* Only act on the first read of a new press. */
        if (pressed && !wasPressed)
        {
            _delay_ms(30);          /* wait out contact bounce */
            ledOn = !ledOn;         /* flip the LED           */
            if (ledOn)
                PORTD |= LED;
            else
                PORTD &= ~LED;
        }

        wasPressed = pressed;
    }
}
