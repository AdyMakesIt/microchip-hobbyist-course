# Logic tests

These tests run each build's **unmodified `main.c`** on a PC against a model of the chip's pins, the I2C bus, the SPI bus and the memory chips
(MCP23017, MCP3008, MCP4822, MCP7940N, 24LC512, 25LC1024, 23LC1024), each following its datasheet protocol. They need only `g++` (any recent version).

```sh
sh maintainer/sim/month_01_pic/run_tests.sh   # Month 1, PIC track
sh maintainer/sim/month_01_avr/run_tests.sh   # Month 1, ATmega328P track
sh maintainer/sim/month_02/run_tests.sh       # Month 2
sh maintainer/sim/month_03/run_tests.sh       # Month 3
sh maintainer/sim/month_04/run_tests.sh       # Month 4
sh maintainer/sim/month_05/run_tests.sh       # Month 5
sh maintainer/sim/month_06/run_tests.sh       # Month 6
```

One folder per month, named after the circuit entry in `tools/circuits/__init__.py`. `check_all.py` finds and runs them all.

## What they prove

* register values written to the MCP23017, read-back, address and register numbers
* the I2C sequence (START, address, register, repeated START, read, STOP) and **timing** against the standard-mode limits (4.7 µs / 4.0 µs)
* LED, button, mode, speed and piezo behaviour as described on each page, including contact bounce and long presses
* fault codes (1, 2 and 3 blinks) when the expander is missing, refuses a read, or reads back wrongly
* the dice show all six legal faces and roll **once** per press
* the SPI frames: command words, 16-bit addressing, page boundaries, and that only the chip whose CS is low answers
* the PIC24's peripheral pin select (the SPI signals mapped to the pins the pages say), and that the pin-map registers are not written while locked
* EEPROM behaviour: the write-enable latch, the busy time and status polling; SRAM behaviour: the mode register, and data read back exactly as written

## What they cannot prove

* that **XC8 accepts the code** (for example a `#pragma config` name): only the real compiler can say
* that the **configuration values** really give the clock speed the code assumes
* anything about **wiring, contacts, or chips** on a real breadboard
* real timing (the model counts the programmed delays, plus about 20 µs per pin read in Month 1)

## How they were checked

Each test was run against deliberately broken copies of the code (wrong address, missing pull-up, no edge detection, short I2C delays,
bad table values, off-by-one wraps). Every injected fault was caught, apart from one "equivalent" mutant where removing a start-of-roll debounce makes no difference,
because the roll animation takes much longer than any bounce.

The files `xc.h` (PIC) and `avr/io.h` (AVR) here are stand-ins for Microchip's and avr-libc's real headers; they are not used in a real build.
