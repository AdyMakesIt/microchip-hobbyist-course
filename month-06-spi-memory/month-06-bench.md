# Bench validation sheet: Month 6 (PIC24FJ64GA002 + 25LC1024 + 23LC1024)

**Tools:** MPLAB X v6.20, XC16, PICkit 3, multimeter

Date: ____________   Photo of the breadboard taken: [ ]

Work through the builds **in order**. Tick what happened, and write down any message you saw (compiler, programmer, avrdude) exactly as it appeared.

## Assumptions to confirm this month

These were written from datasheets and published examples, not from a real build. Tick each when you have confirmed it, or note what differs.

|  #  | Assumption                                                                                                                                                                                                                          | Confirmed? |
| :-: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------: |
|  1  | The **PICkit 3 supports** the PIC18F47K42, PIC16F18446 and PIC24FJ64GA002 in MPLAB X v6.20                                                                                                                                          |    [ ]     |
|  2  | Pin numbers for the PIC18F47K42 (40-pin PDIP), MCP23017, MCP3008, 24LC512, ATmega328P and PIC24FJ64GA002 (28-pin SPDIP) were taken from recalled datasheet tables; the PIC16F18857 pins are bench-proven for RC0 and the power pins |    [ ]     |
| 11  | `__TIME__` is supported by XC8 and returns "hh:mm:ss"                                                                                                                                                                               |    [ ]     |

## Summary

Overall: [ ] all builds passed   [ ] some failed.   Biggest problem: ______________________________
