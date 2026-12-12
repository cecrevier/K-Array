# KA-DSP Manager

**KA-DSP Manager is an unofficial, independent utility for legacy K-array equipment.** It is designed to edit EQS presets over USB–RS-485 for original KA-series amplifiers and first-generation powered KMT systems. The project was started for older units that K-Framework 3 cannot manage and whose original K-Manager or eDSP tools are missing from K-array’s current downloads. [K-array software downloads](https://www.k-array.com/en/software)

**Compatibility.** KA10 firmware 2.6.0 has been tested. Read/write is enabled when the amplifier identifies as `EKA10` or `KA10` in DSP mode 0. Units returning `MXV` support bank and status reads. Other KA models and first-generation KMT units still need hardware verification model by model.

The product mark and wordmark come from K-array. [K-array KA10 product page](https://www.k-array.com/en/product/ka10)

![KA-DSP Manager showing both channels and the EQ filter table](docs/ka-dsp-manager.jpg)

## Start on macOS or Windows

Download the macOS app for Apple Silicon or the Windows package with the Python launcher from [GitHub Releases](https://github.com/cecrevier/K-Array/releases). The build workflow also produces a Windows executable for x64 under **Actions → Build KA-DSP Manager → Artifacts**. The binaries are unsigned.

The same interface also runs from source with Python 3.9 or later and Tk 8.6 or later. [Official Python downloads](https://www.python.org/downloads/)

### Windows

Extract the source folder and double-click [Launch-KA-DSP-Manager.cmd](Launch-KA-DSP-Manager.cmd). It prepares the Python environment on first launch. You can also run these commands in PowerShell from the project folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m ka_studio
```

Plug in your USB–RS-485 adapter and select it in **COM port**. Click **Refresh** after plugging in the adapter, or type its port name, such as `COM7`. Windows Device Manager lists the number under **Ports (COM & LPT)** once the adapter driver recognizes the device. In Parallels, assign the USB adapter to the Windows VM. The source version also runs with ARM64 Python and a compatible ARM64 Windows driver.

### macOS

Run these commands in Terminal from the project folder.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m ka_studio
```

Select the adapter in **USB serial port**. Its name often starts with `/dev/cu.usbserial-`. Close any other application using that port before connecting.

[KA10 wiring guide with T568B pinout and FTDI setup](docs/ka10-rs485.md)

## Read and edit presets

1. Enter the amplifier ID, such as `01`, and click **Read** in the top bar. The app retrieves the 16 slot names, the active slot, the firmware version and protection status. **Export inventory** saves those details as JSON.
2. Select a slot to open its matching **Library EQS** if one is available. The preview is the archived file matched by name. For KU210 the library uses the latest requested +10 dB bench version. **Open EQS…** lets you choose another file and keeps it open while you select its destination slot. Double-click a bank row to return to its library file. **Edit name…** stages a label of up to five ASCII characters.
3. Choose **Channel 1**, **Channel 2** or **Both channels** to compare their responses. Drag a graph point or double-click **Frequency**, **Gain**, **Bandwidth** or **Q** to edit that cell. Press **Enter** to apply or **Esc** to cancel. Double-click the filter type to open all its settings.
4. Click **Write** in the top bar. Confirm the amplifier ID, slot and changes you want to send. Mute the input before writing DSP settings. **Write** can send an edited library EQS, a manually opened EQS, a staged name or both a file and a name. **Recall** separately loads a stored slot on the amplifier.

The uploader compares the preset names before transferring and checks the amplifier's acknowledgments. **Read** and the JSON inventory report names and status. Open an EQS file to edit coefficients. Keep copies of your original EQS files.

The model query can return `MXV` on the KA10. With no model name in that reply, the app displays the bank and status in **Read-only** mode.

[KA10 preset library and original slot inventory](presets/KA10/)

## Channels, filters and gain

- The table lists **nine recognized sections per channel**, including empty slots. Drag the divider to resize it or click **Expand table** to give it all the available space. In **Both channels** view, select a row or graph point to choose a channel. **Edit both channels** applies the same filter to the matching section number on each channel.
- **Add filter** uses an empty section. Double-click an empty area of the graph to add a parametric filter. Click **×** at the end of a filter row to clear its section. **Undo** and **Redo** cover changes to the file, including filter removal and channel copies.
- **Copy channel** copies the nine recognized sections and their gain settings in the selected direction. Other EQS words are preserved. Channel 1 and Channel 2 refer to EQS paths A and B in the editor. Verify the physical routing for the preset and wiring in use.
- Filter types include parametric, high-pass, low-pass, low shelf, high shelf and notch. Crossover presets include 12 dB/oct Butterworth and Bessel and 24 dB/oct Linkwitz-Riley. Linkwitz-Riley uses two cascaded Butterworth sections. [Biquad formulas](https://www.w3.org/TR/audio-eq-cookbook/) · [Linkwitz active filters](https://www.linkwitzlab.com/filters.htm)
- **Tilt EQ** uses two opposing shelves. **Baxandall-style tone** uses separately adjustable shelves to approximate that tone curve. Each uses two sections, which remain individually editable.
- **DSP gain** reports the sum of the recognized dedicated gain sections on each channel. A dash indicates that no dedicated gain section was found. **Adjust gain** opens an existing gain section or offers an empty one. The analog input PAD remains on the rear panel. [KA10 manual, p. 9](https://device.report/m/8329bcc2b8be9365296e83770151fe9c42699262d66b8a2ea5236ce0d8d59ba9.pdf#page=9)
- **Save as…** writes a new EQS file. The thin reference curves show the last saved response while you edit.

## Live status and hardware limits

The graph calculates the recognized EQS response at 48 kHz and updates as you edit locally. **Monitor status** reads the amplifier status and active slot about every two seconds.

DSP coefficient readback and continuous DSP updates during playback remain unverified on KA10 firmware 2.6.0. Changes are sent as a preset. Other models and firmware revisions use read-only mode when their replies are compatible.

The original KA10 manual lists a clip limiter and a sustained-signal limiter. The EQS fields for threshold, attack and release are unidentified on this firmware. A compressor, delay, Mid/Side and linear-phase EQ also remain unverified. K-Manager documents mute support. Its RS-485 command still needs validation in this app. [KA10 manual, pp. 13 and 15](https://device.report/m/8329bcc2b8be9365296e83770151fe9c42699262d66b8a2ea5236ce0d8d59ba9.pdf#page=15)

## Tests

```sh
python -m unittest discover -s tests -v
```
