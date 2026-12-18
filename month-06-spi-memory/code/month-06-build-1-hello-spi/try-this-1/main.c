/*
 * Month 6 - Build 1: Hello, SPI (the EEPROM)  (Try this: WREN without WRDI)
 *
 * Chip     : PIC24FJ64GA002-I/SP with a 25LC1024 SPI EEPROM, using the PIC24's HARDWARE SPI
 * Compiler : MPLAB XC16
 * Supply   : 3.3 V
 * Clock    : internal 8 MHz oscillator
 *
 * One extra over the build: instead of sending WRDI, the program sends WREN
 * once and never disables the write latch. Then it WRITEs a single byte and
 * watches the status register change:
 *   - while the chip is storing, WIP (bit 0) reads 1 (value 0x03);
 *   - once it is done, WEL (bit 1) is still 1 (value 0x02), because WRDI
 *     was never sent, so LED 1 stays lit.
 *
 * The SPI setup and EEPROM helpers are unchanged from the build.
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
 * Heartbeat LED   : RA0 (pin 2)
 * Button          : RA1 (pin 3), with an external 10k pull-up to 3.3 V (Build 3)
 * SPI chip selects: RB3 (pin 7) = SRAM, RB4 (pin 11) = EEPROM
 * SPI clock       : RB5 (pin 14), which is "RP5"
 * SPI data out    : RB6 (pin 15), which is "RP6"
 * SPI data in     : RB7 (pin 16), which is "RP7"
 * Eight LEDs      : RB8 .. RB15 (pins 17, 18, 21 to 26)
 */
#define HEARTBEAT  0x0001
#define BUTTON     0x0002
#define CS_SRAM    0x0008
#define CS_EEPROM  0x0010
#define SCK_PIN    0x0020
#define SDO_PIN    0x0040
#define SDI_PIN    0x0080
#define LED_MASK   0xFF00

/* Show an 8-bit value on the eight LEDs (they are the top byte of port B). */
static void showLeds(unsigned char value)
{
    LATB = (unsigned int)((LATB & 0x00FF) | ((unsigned int)value << 8));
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
    LATB     = CS_SRAM | CS_EEPROM;       /* both chip selects HIGH: the memories are not listening */
    TRISA    = 0xFFFE;           /* RA0 (heartbeat) is an output, the rest inputs        */
    TRISB    = (unsigned int)~(CS_SRAM | CS_EEPROM | SCK_PIN | SDO_PIN | LED_MASK);
}

static void spiSetup(void)
{
    __builtin_write_OSCCONL(OSCCON & 0xBF);
    RPINR20 = 0x1F07;
    RPOR2   = (RPOR2 & 0x00FF) | (8u << 8);
    RPOR3   = (RPOR3 & 0xFF00) | 7u;
    __builtin_write_OSCCONL(OSCCON | 0x40);

    SPI1CON1 = 0x013E;
    SPI1CON2 = 0x0000;
    SPI1STAT = 0x8000;
}

/* Send one byte and receive one byte (SPI always does both at once). */
static unsigned char spiTransfer(unsigned char out)
{
    SPI1BUF = out;
    while (!(SPI1STAT & 0x0001)) { }
    return (unsigned char)SPI1BUF;
}

/* Both memories take a 24-bit address, top byte first. */
static void sendAddress(unsigned long address)
{
    spiTransfer((unsigned char)(address >> 16));
    spiTransfer((unsigned char)(address >> 8));
    spiTransfer((unsigned char)address);
}

/* ---- The 25LC1024 EEPROM (128 KB, chip select = RB4) ---------------------- */
#define EE_READ   0x03
#define EE_WRITE  0x02
#define EE_WRDI   0x04
#define EE_RDSR   0x05
#define EE_WREN   0x06

static void eeSelect(void)   { LATB &= ~CS_EEPROM; }
static void eeDeselect(void) { LATB |= CS_EEPROM;  }

static void eeCommand(unsigned char command)
{
    eeSelect();
    spiTransfer(command);
    eeDeselect();
}

static unsigned char eeStatus(void)
{
    unsigned char status;
    eeSelect();
    spiTransfer(EE_RDSR);
    status = spiTransfer(0x00);
    eeDeselect();
    return status;
}

/* Write one byte to a 24-bit address. The write latch must already be set (WREN). */
static void eeWriteByte(unsigned long address, unsigned char data)
{
    eeSelect();
    spiTransfer(EE_WRITE);
    sendAddress(address);
    spiTransfer(data);
    eeDeselect();                                /* the chip starts storing on CS going HIGH */
}

int main(void)
{
    setup();
    spiSetup();

    eeCommand(EE_WREN);                          /* set the write latch once                 */
    if (!(eeStatus() & 0x02)) fault(1);          /* WEL must now be 1                        */

    eeWriteByte(0x000000, 0xA5);                 /* write one byte, never send WRDI          */

    while (1)
    {
        /* Just after the write, WIP (bit 0) is 1, so the LEDs read 0x03. Once the
         * chip finishes, WEL (bit 1) is still 1, so they settle on 0x02. */
        showLeds(eeStatus());
        LATA ^= HEARTBEAT;
        __delay_ms(1000);
    }
}
