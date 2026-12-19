# Month 1 (PIC16F18857) · PIC Build 3 – The dice

[← PIC Build 2](month-01-pic-build-2-button.md) · [Month 1](README.md)

**Goal:** six more LEDs, and a program that "rolls" them to show a number from 1 to 6.

**Status:** logic tested in simulation (all six faces occur; one roll per press) · compile and bench test pending

**Before you start:** PIC Build 2 must pass. Power OFF.

## 1. What you are adding

![Schematic for build 3](images/month-01-pic-build-3-schematic.svg)

Six more LEDs, each with its own 680 Ω resistor, on RC0 to RC2 and RC4 to RC6. Together with D4 (RC3, the build-1 LED) they are the seven "pips" of a die:

![Dice pip map](images/month-01-dice-pip-map.svg)

The breadboard picture spreads the seven LED units across columns 26 to 32, in the same holes the AVR
track uses. The program already knows which pin is which pip.
If you would like it to *look* like a die, bend the LED legs out and arrange the seven LEDs using the map above.

## 2. Build it

![Breadboard layout for build 3](images/month-01-pic-build-3-breadboard.svg)

Six little "LED units" in two shapes.  D2, D4 and D6 are single-column: the wire from the chip pin lands in
the bottom strip of one column, the LED crosses the centre channel to the top strip, and a resistor runs from
the top strip to the **top** ground rail.  The other four are longer: the LED sits beside a resistor in the
neighbouring column — D1 and D5 lie in the top strip and reach the **top** ground rail; D3 and D7 lie in the
bottom strip and reach the **bottom** ground rail.

<!-- placement:pic:3 -->
| Step | Part              | Pin(s) | Where it goes                                        | Notes                                  |
| ---: | ----------------- | :----: | ---------------------------------------------------- | -------------------------------------- |
|    1 | jumper wire       |   11   | **18j** → **26d**                                    | signal RC0 (any colour)                |
|    2 | D1 LED            |   –    | **long leg** in **26e**, **short leg** in **27e**    | the long leg (+) goes towards the chip |
|    3 | R2 680 Ω resistor |   –    | **27d** and top **blue** rail (−), near column 27    | either way round                       |
|    4 | jumper wire       |   12   | **19j** → **28h**                                    | signal RC1 (any colour)                |
|    5 | D2 LED            |   –    | **long leg** in **28f**, **short leg** in **28e**    | the long leg (+) goes towards the chip |
|    6 | R3 680 Ω resistor |   –    | **28d** and top **blue** rail (−), near column 28    | either way round                       |
|    7 | jumper wire       |   13   | **20j** → **26g**                                    | signal RC2 (any colour)                |
|    8 | D3 LED            |   –    | **long leg** in **26f**, **short leg** in **27f**    | the long leg (+) goes towards the chip |
|    9 | R4 680 Ω resistor |   –    | **27g** and bottom **blue** rail (−), near column 27 | either way round                       |
|   10 | jumper wire       |   15   | **21c** → **31d**                                    | signal RC4 (any colour)                |
|   11 | D5 LED            |   –    | **long leg** in **31e**, **short leg** in **32e**    | the long leg (+) goes towards the chip |
|   12 | R6 680 Ω resistor |   –    | **32d** and top **blue** rail (−), near column 32    | either way round                       |
|   13 | jumper wire       |   16   | **20c** → **30j**                                    | signal RC5 (any colour)                |
|   14 | D6 LED            |   –    | **long leg** in **30f**, **short leg** in **30e**    | the long leg (+) goes towards the chip |
|   15 | R7 680 Ω resistor |   –    | **30d** and top **blue** rail (−), near column 30    | either way round                       |
|   16 | jumper wire       |   17   | **19c** → **31g**                                    | signal RC6 (any colour)                |
|   17 | D7 LED            |   –    | **long leg** in **31f**, **short leg** in **32f**    | the long leg (+) goes towards the chip |
|   18 | R8 680 Ω resistor |   –    | **32g** and bottom **blue** rail (−), near column 32 | either way round                       |
<!-- /placement -->

Connections, as a list:

<!-- connections:pic:3 -->
| Starts at           | Then goes through                                       |
| ------------------- | ------------------------------------------------------- |
| U1 pin **11** (RC0) | D1 LED (long leg towards the chip) → R2 680 Ω → **GND** |
| U1 pin **12** (RC1) | D2 LED (long leg towards the chip) → R3 680 Ω → **GND** |
| U1 pin **13** (RC2) | D3 LED (long leg towards the chip) → R4 680 Ω → **GND** |
| U1 pin **15** (RC4) | D5 LED (long leg towards the chip) → R6 680 Ω → **GND** |
| U1 pin **16** (RC5) | D6 LED (long leg towards the chip) → R7 680 Ω → **GND** |
| U1 pin **17** (RC6) | D7 LED (long leg towards the chip) → R8 680 Ω → **GND** |
<!-- /connections -->

## 3. Check before you power it

1. No short between the +5 V and GND rails.
2. Check each LED unit in the picture: every LED's long leg faces the chip, and the red **+** marks it. That holds for the three single-column units (D2, D4 and D6) and for the four that stretch across two columns (D1, D3, D5 and D7).
3. Power on: nothing should light yet (the previous build's program may still be running; that is fine).

## 4. Program it

<!-- code:code/month-01-pic-build-3-dice/main.c -->
```c
/*
 * Month 1 - Build 3: Electronic dice
 *
 * Chip     : PIC16F18857-I/SP (28-pin SPDIP)
 * Compiler : MPLAB XC8
 * Supply   : 5 V
 * Clock    : 1 MHz internal oscillator
 * Button   : RA0 (pin 2) -> button -> GND
 *
 * Seven LEDs ("pips"), each with its own 680 ohm resistor, on RC0..RC6.
 * Think of them laid out like the dots on a real die:
 *
 *        TOP_LEFT   (RC0, pin 11)      TOP_RIGHT    (RC4, pin 15)
 *        MID_LEFT   (RC1, pin 12)  CENTRE (RC3, pin 14)  MID_RIGHT (RC5, pin 16)
 *        BOTTOM_LEFT(RC2, pin 13)      BOTTOM_RIGHT (RC6, pin 17)
 *
 * What it does: the centre LED flashes 3 times to say "ready". Press the
 * button and the dice "rolls" through several faces, then stops on one.
 *
 * Where does the randomness come from? While you wait, the chip counts
 * 0,1,2,3,4,5,0,1,2... thousands of times a second. The instant you press
 * the button is unpredictable, so the count at that instant is too.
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

#define BUTTON        0x01       /* RA0 */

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
    ANSELA = 0x00;
    ANSELC = 0x00;

    LATC   = 0x00;
    TRISC  = 0x80;               /* RC0..RC6 outputs, RC7 unused input */
    TRISA  = 0xFF;
    WPUA   = BUTTON;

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
```
<!-- /code -->

How it works:

* `faces[]` is a lookup table: `faces[4]` is the pattern of LEDs that make a "4". Changing a face means editing one line.
* `counter` counts 0 to 5 over and over, thousands of times a second, while you wait. When you press, the count is effectively random.
* `rollDice()` steps through the faces (quick, then slower) and stops. The last face stays lit.
* The 30 ms delays after a press stop contact "bounce" from being counted as extra presses.

## 5. Pass check

* [ ] On power-up the centre LED flashes three times, then shows a **1**.
* [ ] Pressing the button runs the animation and settles on a face, about 2 seconds later.
* [ ] Holding the button does not roll again until you release and press again.
* [ ] After 20 rolls you have seen every number at least once.
* [ ] Each face looks right: 2 is opposite corners, 4 is four corners, 6 is two columns of three.

## 6. If it does not work

| What you see                              | Most likely cause                 | What to do                                                                                             |
| ----------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------ |
| One LED never lights                      | LED backwards or a loose resistor | swap the LED; check both resistor legs and that column's wire                                          |
| Two LEDs light together                   | a wire in the wrong column        | compare with the placement table; each column has exactly one signal wire                              |
| Faces look wrong (a "2" looks like a "3") | LEDs in the wrong order           | the row order must be: top-left, mid-left, bottom-left, **centre**, top-right, mid-right, bottom-right |
| Rolls twice per press                     | contact bounce on a worn button   | lengthen the two 30 ms delays                                                                          |
| Never shows a 6 or some number            | wiring mistake, not randomness    | run the "lamp test": temporarily set `LATC = 0x7F;` after `readyFlash();` and every LED should light   |

## 7. Try this

* Add a second roll style: hold the button for a "high roll" (always 4, 5 or 6). (Hint: you can read `PORTA` for how long it stays down.)
* Make the centre LED flash on a six, as a celebration.

<details>
<summary>Answer: high roll + celebrate a six</summary>

The answer does both: a short press rolls 1 to 6 as usual, while a long press (checked by reading `PORTA`) rolls a "high roll" of 4, 5 or 6. A six also flashes its centre LED.

<!-- code:code/month-01-pic-build-3-dice/try-this-1/main.c -->

</details>

[← PIC Build 2](month-01-pic-build-2-button.md) · [Month 1](README.md)
