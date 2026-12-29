# Month 8 (PIC16F1455/PIC16F1454/PIC18F47K42) · Build 1 – USB serial echo (PIC16F1455)

[← Month 8](README.md) · [Next: Build 2 →](month-08-usb-build-2-console.md)

**Goal:** build a USB-serial bridge. The **PIC16F1455** enumerates as a USB CDC device (a virtual COM port), and echoes every character it receives back to the terminal.

**Status:** logic tested in simulation · compile and bench test pending

**Before you start:** power OFF. The PICkit 3 moves to the PIC16F1455 for this build.

## 1. What you are adding

![Schematic for build 1](images/month-08-usb-build-1-schematic.svg)

The **PIC16F1455** includes a full-speed USB 2.0 transceiver.

* **USB-A breakout:** provides VBUS (+5 V), GND, D+, and D−.
* **VUSB3V3:** the internal 3.3 V regulator for the USB transceiver requires a 470 nF capacitor on pin 14.
* **USB stack:** MCC generates the CDC stack (the USB module, descriptors, and the CDC class). The program below is the application layer on top of it, using the stack's own API (`getsUSBUSART`, `putUSBUSART`, `USBDeviceTasks`).

## 2. Build it

![Breadboard layout for build 1](images/month-08-usb-build-1-breadboard.svg)

<!-- placement:1 -->
<!-- /placement -->

Connections, as a list:

<!-- connections:1 -->
<!-- /connections -->

## 3. Check before you power it

1. +5 V to GND: no short.
2. PIC16F1455 pin 1 to +5 V, pin 8 to GND.
3. USB D+ and D- wires go directly to pins 13 and 12.
4. Pin 14 has a 470 nF capacitor (C2) to GND.

## 4. Program it

Follow [Software & programmer setup](../start-here/04-pic-setup.md#create-a-project) with device **PIC16F1455**. In MCC, set the clock to the internal 16 MHz oscillator with PLL x3 (48 MHz USB) and add a **USB CDC** peripheral, then paste this as the project's `main.c`:

<!-- code:code/month-08-usb-build-1-bridge/main.c -->
<!-- /code -->

How it works:

* `InitializeSystem()`: sets up the oscillator (16 MHz + PLL, 48 MHz USB clock) and the USB module.
* `USBDeviceAttach()`: tells the USB host that a device is plugged in.
* `while(1) { USBDeviceTasks(); ProcessIO(); }`: the main loop, called repeatedly to service USB transactions.
* `ProcessIO()`: checks if bytes are waiting in the CDC receive buffer (`getsUSBUSART`) and sends them straight back (`putUSBUSART`) to complete the echo.

## 5. Pass check

* [ ] Plugging the USB cable into your PC creates a new virtual COM port.
* [ ] Typing characters in a serial terminal (like PuTTY or Tera Term) returns them immediately. (A virtual COM port ignores the terminal's baud setting.)
* [ ] The green LED (D1) blinks to show the heartbeat.

## 6. If it does not work

| What you see | Most likely cause | What to do |
|---|---|---|
| PC says "device not recognized" | USB enumeration failed | check D+ (pin 13) and D- (pin 12) aren't swapped |
| COM port never appears | USB stack not running | ensure `VUSB3V3` capacitor (470 nF) is installed |
| The echo is garbled | a data wire is loose | firm up the D+/D- and ground wires; the baud setting is ignored on a virtual COM port |

## 7. Try this

* Add a second LED (red) that toggles whenever the bridge is *suspended* by the host.
* Change the bridge to output a "Hello!" string upon enumeration.

<details>
<summary>Answer: suspend indicator + Hello string</summary>

<!-- code:code/month-08-usb-build-1-bridge/try-this-1/main.c -->
</details>
