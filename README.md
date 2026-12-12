# KA-DSP Manager

**KA-DSP Manager is an unofficial, independent utility for legacy K-array equipment.** It is designed to edit EQS presets over USB–RS-485 for original KA-series amplifiers and first-generation powered KMT systems. The project was started for older units that K-Framework 3 cannot manage and whose original K-Manager or eDSP tools are missing from K-array’s current downloads. [K-array software downloads](https://www.k-array.com/en/software)

**Compatibility.** KA10 firmware 2.6.0 has been tested. Read/write is enabled when the amplifier identifies as `EKA10` or `KA10` in DSP mode 0. Units returning `MXV` support bank and status reads. Other KA models and first-generation KMT units still need hardware verification model by model.

![KA-DSP Manager showing both channels and the EQ filter table](docs/ka-dsp-manager.jpg)

[Downloads](#downloads) · [KA10 wiring](#wire-the-ka10-over-rs-485) · [Features](#features) · [Preset library](presets/KA10/) · [Hardware limits](#hardware-limits)

## Downloads

| System | Package |
| --- | --- |
| macOS, Apple Silicon | ZIP with the KA-DSP Manager application |
| Windows x64 | Standalone executable |
| Windows with Python, including Windows on ARM | Source package and `Launch-KA-DSP-Manager.cmd` |

The application binaries are unsigned. The source package requires Python 3.9 or later and Tk 8.6 or later. [GitHub Releases](https://github.com/cecrevier/K-Array/releases) · [Python downloads](https://www.python.org/downloads/)

## Wire the KA10 over RS-485

| KA10 rear panel with RS-485 sockets | K-array K-USB, official adapter for reference |
| --- | --- |
| [![KA10 rear panel with the two RS-485 sockets labelled](docs/ka10-rear-panel.png)](docs/ka10-rear-panel.png) | [![K-array K-USB interface and RJ45 adapters](docs/k-array-k-usb.png)](docs/k-array-k-usb.png) |

The bench setup used an **FTDI USB-to-RS-485 adapter** with screw terminals and a separate T568B cable. The K-USB pictured above is K-array’s accessory. [KA10 manual, p. 9](https://public-files.k-array.com/downloads/user_guides/ka/KA10_manual_eng_revB.pdf#page=9) · [K-array K-USB photo](https://www.k-array.com/en/accessory/k-usb)

| RJ45 pins on the KA10 | T568B conductors | Connect to |
| --- | --- | --- |
| 1 and 8 | White/orange and brown | Signal GND |
| 3 and 6 | White/green and green | DATA− (KA10 DATA A−) |
| 4 and 5 | Blue and white/blue | DATA+ (KA10 DATA B+) |
| 2 and 7 | Orange and white/brown | Isolate each wire |

```mermaid
flowchart LR
    Mac["Mac or Windows"] ---|"USB"| FTDI["FTDI USB–RS-485"]
    FTDI ---|"GND → 1 and 8<br/>DATA− → 3 and 6<br/>DATA+ → 4 and 5"| KA10["KA10 RS-485 RJ45"]
```

1. Power off and unplug the amplifier and disconnect the USB adapter before wiring. Verify the T568B contacts with a continuity meter. At the terminal block, land the two wires for each signal together or splice each pair to a short pigtail. Isolate unused wires.
2. Verify DATA+ and DATA− against your adapter’s markings or datasheet. A/B labels vary by manufacturer. Check that the two data signals and signal ground are isolated from each other. Use the KA10’s rear **RS-485** jack and keep the cable away from Ethernet and PoE ports.
3. Reconnect and power up the KA10 in normal operating mode. Select its front-panel ID, such as **01**. The app uses **19,200 baud**. Pick the serial port as described below and click **Read**.

[Detailed wiring and troubleshooting guide](docs/ka10-rs485.md) · [KA10 manual wiring diagram, p. 14](https://public-files.k-array.com/downloads/user_guides/ka/KA10_manual_eng_revB.pdf#page=14)

## Start on macOS or Windows

### Windows

Run the standalone executable on Windows x64. With the source ZIP, extract the folder and double-click [Launch-KA-DSP-Manager.cmd](Launch-KA-DSP-Manager.cmd). It prepares the Python environment on first launch. To launch from PowerShell in the project folder, run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m ka_studio
```

Plug in your USB–RS-485 adapter and find it under **Device Manager → Ports (COM & LPT)**. Click **Refresh** in the app and choose the same number in **COM port**, such as `COM7`. In Parallels, assign the USB adapter to Windows. If the VM runs Windows on ARM, use ARM64 Python and the matching ARM64 FTDI VCP driver. [FTDI VCP drivers](https://ftdichip.com/drivers/vcp-drivers/)

### macOS

Extract the Apple Silicon ZIP and open **KA-DSP Manager**. To run from source, use these commands from the project folder.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m ka_studio
```

Select the adapter in **USB serial port**. Its name often starts with `/dev/cu.usbserial-`. Close any other application using that port before connecting.

## Features

### Preset bank and file workflow

| Control | What it does |
| --- | --- |
| **Read** | Reads the amplifier’s 16 slot names, active slot, firmware and protection status. |
| **Select a slot** | Loads its matching local **Library EQS** if available. The library includes the original bank inventory, factory presets such as KK102 and KL18, and custom KU210 presets for 4 Ω. KU210 opens the +10 dB bench variant. Other gain versions are available as files. |
| **Open EQS…** | Loads a local file with or without an amplifier connected. A manually opened file stays in the editor while you select a destination. Double-click a bank row to switch back to the matching library file. |
| **Save as…** | Saves an editable EQS file. The graph draws the last saved response as thin reference curves while you make changes. |
| **Edit name…** | Stages a new label of up to five ASCII characters for the selected slot. |
| **Write** | Sends an edited library preset, a manually opened EQS file, a staged name or both the file and the name. The dialog identifies the amplifier and destination slot before sending. The app checks the bank against the last read and verifies acknowledgements. Mute the audio input before writing. |
| **Recall** | Loads a stored preset on a supported amplifier. |
| **Export inventory** | Saves the model and status information and slot names as JSON. The EQS coefficients come from local files. |
| **Monitor status** | Polls the amplifier status and active slot about every two seconds. |

[Browse the KA10 preset library and original slot inventory](presets/KA10/)

### Interactive EQ and channel controls

- **Graph.** View Channel 1, Channel 2 or both. Hover over the plot to read the frequency and calculated response. Drag a filter point horizontally to adjust frequency and vertically to adjust gain where applicable. Double-click open space to add a parametric filter.
- **Filter table.** View nine recognized sections per channel, including empty rows. Double-click frequency in Hz, gain in dB, bandwidth in octaves or Q to edit that value. Double-click the filter type to change the type and its settings. **Enter** applies an edit and **Esc** cancels it. Drag the divider or use **Expand table** for more space.
- **Add, remove and undo.** **Add filter** uses an empty section. Click **×** on a row to clear its section. **Undo** and **Redo** also work for point edits and channel copies.
- **Edit or copy channels.** In both-channel view, select a row or point to choose its channel. **Edit both channels** applies the edit at the matching section number on each channel. **Copy channel** copies all nine sections, including the gain sections, in either direction. The editor treats Channel 1 and Channel 2 as EQS paths A and B. Check the preset’s physical routing before use.
- **DSP gain.** The editor shows the total of the recognized gain sections separately for each channel. **Adjust gain** opens an existing gain section or lets you add one to an empty section. The amplifier’s analog input PAD is on the rear panel. [KA10 manual, p. 9](https://public-files.k-array.com/downloads/user_guides/ka/KA10_manual_eng_revB.pdf#page=9)

### Filter types

| Type | Settings and behavior |
| --- | --- |
| Parametric bell | Center frequency, gain and bandwidth or Q. |
| Low shelf and high shelf | Boost or cut one end of the spectrum. Adjust frequency and gain. |
| High-pass and low-pass | Set the cutoff frequency and width. The crossover shortcuts offer 12 dB/oct Butterworth, 12 dB/oct Bessel and 24 dB/oct Linkwitz-Riley. The Linkwitz-Riley option uses two cascaded sections. |
| Notch | Set the center frequency and width of a narrow cut. |
| Tilt EQ | Set a pivot frequency and treble gain. The editor uses two opposing shelves. |
| Baxandall-style tone | Set separate bass and treble frequencies and gains. The editor uses two independently editable shelves. |
| Gain | Adjust the level in dB using a dedicated DSP section. |

[Biquad formulas](https://www.w3.org/TR/audio-eq-cookbook/) · [Linkwitz active filters](https://www.linkwitzlab.com/filters.htm)

## Hardware limits

The graph calculates the local EQS response at 48 kHz as you edit. DSP coefficient readback and continuous updates during playback remain unverified on KA10 firmware 2.6.0. **Write** sends a preset in a separate operation. An `MXV` response enables read-only operation, with editing and file saving available locally.

The KA10 manual describes clip and sustained-signal limiters. Editing limiter threshold, attack or release through EQS remains unverified, as do compressor, delay, Mid/Side, linear-phase EQ and remote mute on this hardware. [KA10 manual, pp. 13 and 15](https://public-files.k-array.com/downloads/user_guides/ka/KA10_manual_eng_revB.pdf#page=15)

Product imagery and branding are credited to K-array. [KA10 product page](https://www.k-array.com/en/product/ka10)

## Tests

```sh
python -m unittest discover -s tests -v
```
