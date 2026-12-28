# Bench validation sheet: Month 8, USB two ways (PIC16F1455 bridge, then PIC16F1454 device)

**Tools:** MPLAB X v6.20, XC8, MPLAB Code Configurator (MCC), PICkit 3, multimeter

Date: ____________   Photo of the breadboard taken: [ ]

Work through the builds **in order**. Tick what happened, and write down any message you saw (compiler, programmer, avrdude) exactly as it appeared.

## Assumptions to confirm this month

These were written from datasheets and published examples, not from a real build. Tick each when you have confirmed it, or note what differs.

|  #  | Assumption                                                                                                                                                                                                                      | Confirmed? |
| :-: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------: |
|  1  | The PICkit 3 supports the PIC16F1455 and PIC16F1454 in MPLAB X v6.20.                                                                                                                                                           |    [ ]     |
|  2  | Pin numbers for the PIC16F1455/1454 (14-pin PDIP) and the PIC18F47K42 (40-pin PDIP) were taken from recalled datasheet tables; check each against the datasheet.                                                                |    [ ]     |
|  3  | The bridge is programmed with MCC's USB CDC stack (no external crystal: the USB peripheral self-tunes from the host), VUSB3V3 needs its 470 nF capacitor, and USB needs VDD at 5 V (the -I/P parts are the 2.3-5.5 V versions). |    [ ]     |
|  4  | Only one PIC is wired to the PICkit header in any build: two chips sharing MCLR/PGD/PGC would both enter programming mode.                                                                                                      |    [ ]     |

## Summary

Overall: [ ] all builds passed   [ ] some failed.   Biggest problem: ______________________________
