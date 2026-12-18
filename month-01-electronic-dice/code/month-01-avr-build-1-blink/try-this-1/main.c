/*
 * Month 1 (ATmega328P) - Build 1: Blink an LED  (Try this: three short flashes)
 *
 * Chip     : ATmega328P-PU (28-pin PDIP)
 * Compiler : avr-gcc (with avr-libc)
 * Supply   : 5 V
 * Clock    : internal oscillator, 1 MHz (the chip's factory setting: no crystal needed)
 * LED      : PD3 (pin 5) -> 680 ohm -> LED -> GND
 *
 * What it does: three short flashes, a pause, then three more, forever.
 */

#ifndef F_CPU           /* (the build tool may already have set it) */
#define F_CPU 1000000UL /* tells _delay_ms() the clock speed: 1 MHz */
#endif

#include <avr/io.h>
#include <util/delay.h>

#define LED (1 << PD3)  /* port D, bit 3 */

int main(void)
{
    unsigned char i;

    DDRD |= LED; /* a 1 bit makes the pin an OUTPUT */

    while (1)
    {
        for (i = 0; i < 3; i++)
        {
            PORTD |= LED;   /* LED on  */
            _delay_ms(100);
            PORTD &= ~LED;  /* LED off */
            _delay_ms(100);
        }
        _delay_ms(500);     /* the pause */
    }
}
