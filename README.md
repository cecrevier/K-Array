# KA-DSP Manager

**KA-DSP Manager is an unofficial, independent utility for legacy K-array equipment.** It is designed to edit EQS presets over USB–RS-485 for original KA-series amplifiers and first-generation powered KMT systems. The project was started for older units that K-Framework 3 cannot manage and whose original K-Manager or eDSP tools are missing from K-array’s current downloads. [K-array software downloads](https://www.k-array.com/en/software)

**Compatibility.** KA10 firmware 2.6.0 has been tested. Read/write is enabled when the amplifier identifies as `EKA10` or `KA10` in DSP mode 0. Units returning `MXV` support bank and status reads. Other KA models and first-generation KMT units still need hardware verification model by model.

![KA-DSP Manager showing both channels and the EQ filter table](docs/ka-dsp-manager.jpg)

[Downloads](#downloads) · [Preset catalog](#preset-catalog) · [KA10 wiring](#wire-the-ka10-over-rs-485) · [Features](#features) · [Hardware limits](#hardware-limits)

## Downloads

| System | Package |
| --- | --- |
| macOS, Apple Silicon | ZIP with the KA-DSP Manager application |
| Windows x64 | Standalone executable |
| Windows with Python, including Windows on ARM | Source package and `Launch-KA-DSP-Manager.cmd` |

The application binaries are unsigned. The source package requires Python 3.9 or later and Tk 8.6 or later. [GitHub Releases](https://github.com/cecrevier/K-Array/releases) · [Python downloads](https://www.python.org/downloads/)

## Preset catalog

Browse **160 factory EQS files** from the archived K-array preset collection and the **KU210 4 Ω preset** for the KA10. Open a file and use **Download raw file** on GitHub to save the EQS. Match the amplifier model and preset revision before writing to hardware.

| KA10 setup | EQS files |
| --- | --- |
| KU210 at 4 Ω | [KU210 4 Ω EQS](presets/KA10/KU210/KU210-4ohm-KA10.EQS) |
| KK102, factory rev PD | [pdKK102.eqs](presets/KA10/Constructeur-revPD/pdKK102.eqs) |
| KL18, factory rev PB | [pbKL18.EQS](presets/KA10/Constructeur-revPB/pbKL18.EQS) |

### Original KA10 preset bank

The table lists the 16 preset slots and links to the archived KA10 factory EQS files.

| Slot | Preset | KA10 manufacturer preset |
| --- | --- | --- |
| 01 | KZ | [pdKZ10.eqs](presets/KA10/Constructeur-revPD/pdKZ10.eqs) |
| 02 | KZ+KU | [pdKZ+KU.eqs](presets/KA10/Constructeur-revPD/pdKZ+KU.eqs) |
| 03 | KV | [pdKV.eqs](presets/KA10/Constructeur-revPD/pdKV.eqs) |
| 04 | KV+KU | [pdKV+KU.eqs](presets/KA10/Constructeur-revPD/pdKV+KU.eqs) |
| 05 | KT20 | [pdKT.EQS](presets/KA10/Constructeur-revPD/pdKT.EQS) |
| 06 | KT22 | [pdKT22.EQS](presets/KA10/Constructeur-revPD/pdKT22.EQS) |
| 07 | KT+KS | [pdKT+KS.EQS](presets/KA10/Constructeur-revPD/pdKT+KS.EQS) |
| 08 | KT+KU | [pdKT+KU.eqs](presets/KA10/Constructeur-revPD/pdKT+KU.eqs) |
| 09 | KT2+KU | [pdKT2+KU.eqs](presets/KA10/Constructeur-revPD/pdKT2+KU.eqs) |
| 10 | KU36 | [pdKU36.eqs](presets/KA10/Constructeur-revPD/pdKU36.eqs) |
| 11 | KK52 | [pdKK52.eqs](presets/KA10/Constructeur-revPD/pdKK52.eqs) |
| 12 | KK102 | [pdKK102.eqs](presets/KA10/Constructeur-revPD/pdKK102.eqs) |
| 13 | KP52 | [pdKP52.eqs](presets/KA10/Constructeur-revPD/pdKP52.eqs) |
| 14 | K52+KU | [pdK52KU.eqs](presets/KA10/Constructeur-revPD/pdK52KU.eqs) |
| 15 | K52+KS | [pdK52KKS.eqs](presets/KA10/Constructeur-revPD/pdK52KKS.eqs) |
| 16 | K52+M2 | [pdK52M12.eqs](presets/KA10/Constructeur-revPD/pdK52M12.eqs) |

[Original inventory](presets/KA10/inventaire-avant-modifications.txt) · [Source notes](presets/KA10/)

<details>
<summary>KA10 · 54 factory files</summary>

**Rev PB · 28 files**

[pbK5+KS.EQS](presets/KA10/Constructeur-revPB/pbK5%2BKS.EQS) · [pbK5_K2.eqs](presets/KA10/Constructeur-revPB/pbK5_K2.eqs) · [pbK5solo.EQS](presets/KA10/Constructeur-revPB/pbK5solo.EQS) · [pbKK100.eqs](presets/KA10/Constructeur-revPB/pbKK100.eqs) · [pbKK200.EQS](presets/KA10/Constructeur-revPB/pbKK200.EQS) · [pbKK50.EQS](presets/KA10/Constructeur-revPB/pbKK50.EQS) · [pbKKS50.EQS](presets/KA10/Constructeur-revPB/pbKKS50.EQS) · [pbKKSz.eqs](presets/KA10/Constructeur-revPB/pbKKSz.eqs) · [pbKL18.EQS](presets/KA10/Constructeur-revPB/pbKL18.EQS) · [pbKM81F.EQS](presets/KA10/Constructeur-revPB/pbKM81F.EQS) · [pbKM83F.EQS](presets/KA10/Constructeur-revPB/pbKM83F.EQS) · [pbKT+KS.EQS](presets/KA10/Constructeur-revPB/pbKT%2BKS.EQS) · [pbKT+KU.eqs](presets/KA10/Constructeur-revPB/pbKT%2BKU.eqs) · [pbKT.EQS](presets/KA10/Constructeur-revPB/pbKT.EQS) · [pbKT2+KS.eqs](presets/KA10/Constructeur-revPB/pbKT2%2BKS.eqs) · [pbKT22.EQS](presets/KA10/Constructeur-revPB/pbKT22.EQS) · [pbKT32.EQS](presets/KA10/Constructeur-revPB/pbKT32.EQS) · [pbKTsolo.eqs](presets/KA10/Constructeur-revPB/pbKTsolo.eqs) · [pbKU36.eqs](presets/KA10/Constructeur-revPB/pbKU36.eqs) · [pbKU36_2.eqs](presets/KA10/Constructeur-revPB/pbKU36_2.eqs) · [pbKV+KS.eqs](presets/KA10/Constructeur-revPB/pbKV%2BKS.eqs) · [pbKV.eqs](presets/KA10/Constructeur-revPB/pbKV.eqs) · [pbKV2.eqs](presets/KA10/Constructeur-revPB/pbKV2.eqs) · [pbKVso12.eqs](presets/KA10/Constructeur-revPB/pbKVso12.eqs) · [pbKVsolo.EQS](presets/KA10/Constructeur-revPB/pbKVsolo.EQS) · [pbKZ+KS.eqs](presets/KA10/Constructeur-revPB/pbKZ%2BKS.eqs) · [pbKZ10.eqs](presets/KA10/Constructeur-revPB/pbKZ10.eqs) · [pbL12+K5.eqs](presets/KA10/Constructeur-revPB/pbL12%2BK5.eqs)

**Rev PD · 21 files**

[pdK12M12.eqs](presets/KA10/Constructeur-revPD/pdK12M12.eqs) · [pdK22M18.eqs](presets/KA10/Constructeur-revPD/pdK22M18.eqs) · [pdK5+KU.eqs](presets/KA10/Constructeur-revPD/pdK5%2BKU.eqs) · [pdK52KKS.eqs](presets/KA10/Constructeur-revPD/pdK52KKS.eqs) · [pdK52KU.eqs](presets/KA10/Constructeur-revPD/pdK52KU.eqs) · [pdK52M12.eqs](presets/KA10/Constructeur-revPD/pdK52M12.eqs) · [pdKK102.eqs](presets/KA10/Constructeur-revPD/pdKK102.eqs) · [pdKK2mt.eqs](presets/KA10/Constructeur-revPD/pdKK2mt.eqs) · [pdKK52.eqs](presets/KA10/Constructeur-revPD/pdKK52.eqs) · [pdKP52.eqs](presets/KA10/Constructeur-revPD/pdKP52.eqs) · [pdKT+KS.EQS](presets/KA10/Constructeur-revPD/pdKT%2BKS.EQS) · [pdKT+KU.eqs](presets/KA10/Constructeur-revPD/pdKT%2BKU.eqs) · [pdKT.EQS](presets/KA10/Constructeur-revPD/pdKT.EQS) · [pdKT2+KU.eqs](presets/KA10/Constructeur-revPD/pdKT2%2BKU.eqs) · [pdKT22.EQS](presets/KA10/Constructeur-revPD/pdKT22.EQS) · [pdKU36.eqs](presets/KA10/Constructeur-revPD/pdKU36.eqs) · [pdKV+KU.eqs](presets/KA10/Constructeur-revPD/pdKV%2BKU.eqs) · [pdKV.eqs](presets/KA10/Constructeur-revPD/pdKV.eqs) · [pdKZ+KU.eqs](presets/KA10/Constructeur-revPD/pdKZ%2BKU.eqs) · [pdKZ10.eqs](presets/KA10/Constructeur-revPD/pdKZ10.eqs) · [pdP52M12.eqs](presets/KA10/Constructeur-revPD/pdP52M12.eqs)

**Release E · 5 files**

[peKANf_rev01.eqs](presets/KA10/Constructeur-releaseE/peKANf_rev01.eqs) · [peKANhp_rev05.eqs](presets/KA10/Constructeur-releaseE/peKANhp_rev05.eqs) · [peKRM33.eqs](presets/KA10/Constructeur-releaseE/peKRM33.eqs) · [peKRM33B.eqs](presets/KA10/Constructeur-releaseE/peKRM33B.eqs) · [peM12+33.eqs](presets/KA10/Constructeur-releaseE/peM12%2B33.eqs)

</details>

<details>
<summary>KA10-10 · 62 factory files</summary>

**Rev OC · 43 files**

[K1+KL18/ocK1+L8+3.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8%2B3.eqs) · [K1+KL18/ocK1+L8-1.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-1.eqs) · [K1+KL18/ocK1+L8-10.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-10.eqs) · [K1+KL18/ocK1+L8-11.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-11.eqs) · [K1+KL18/ocK1+L8-12.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-12.eqs) · [K1+KL18/ocK1+L8-13.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-13.eqs) · [K1+KL18/ocK1+L8-14.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-14.eqs) · [K1+KL18/ocK1+L8-15.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-15.eqs) · [K1+KL18/ocK1+L8-2.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-2.eqs) · [K1+KL18/ocK1+L8-3.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-3.eqs) · [K1+KL18/ocK1+L8-4.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-4.eqs) · [K1+KL18/ocK1+L8-5.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-5.eqs) · [K1+KL18/ocK1+L8-6.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-6.eqs) · [K1+KL18/ocK1+L8-7.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-7.eqs) · [K1+KL18/ocK1+L8-8.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-8.eqs) · [K1+KL18/ocK1+L8-9.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8-9.eqs) · [K1+KL18/ocK1+L8.eqs](presets/KA10-10/Constructeur-revOC/K1%2BKL18/ocK1%2BL8.eqs) · [ocFLAT.eqs](presets/KA10-10/Constructeur-revOC/ocFLAT.eqs) · [ocK1+KS.eqs](presets/KA10-10/Constructeur-revOC/ocK1%2BKS.eqs) · [ocK1+L2.eqs](presets/KA10-10/Constructeur-revOC/ocK1%2BL2.eqs) · [ocK1+L8.eqs](presets/KA10-10/Constructeur-revOC/ocK1%2BL8.eqs) · [ocK2+K5.eqs](presets/KA10-10/Constructeur-revOC/ocK2%2BK5.eqs) · [ocK2+L2.eqs](presets/KA10-10/Constructeur-revOC/ocK2%2BL2.eqs) · [ocK2+L8.eqs](presets/KA10-10/Constructeur-revOC/ocK2%2BL8.eqs) · [ocK5+KS.eqs](presets/KA10-10/Constructeur-revOC/ocK5%2BKS.eqs) · [ocK5+L2.eqs](presets/KA10-10/Constructeur-revOC/ocK5%2BL2.eqs) · [ocK5solo.eqs](presets/KA10-10/Constructeur-revOC/ocK5solo.eqs) · [ocKK100.eqs](presets/KA10-10/Constructeur-revOC/ocKK100.eqs) · [ocKK200.eqs](presets/KA10-10/Constructeur-revOC/ocKK200.eqs) · [ocKK50_4.eqs](presets/KA10-10/Constructeur-revOC/ocKK50_4.eqs) · [ocKKS50.eqs](presets/KA10-10/Constructeur-revOC/ocKKS50.eqs) · [ocKN10S2.eqs](presets/KA10-10/Constructeur-revOC/ocKN10S2.eqs) · [ocKT+KS.eqs](presets/KA10-10/Constructeur-revOC/ocKT%2BKS.eqs) · [ocKT+KU.eqs](presets/KA10-10/Constructeur-revOC/ocKT%2BKU.eqs) · [ocKT+L2.eqs](presets/KA10-10/Constructeur-revOC/ocKT%2BL2.eqs) · [ocKT2+KU.eqs](presets/KA10-10/Constructeur-revOC/ocKT2%2BKU.eqs) · [ocKTsolo.eqs](presets/KA10-10/Constructeur-revOC/ocKTsolo.eqs) · [ocKV+KS.eqs](presets/KA10-10/Constructeur-revOC/ocKV%2BKS.eqs) · [ocKV+KU.eqs](presets/KA10-10/Constructeur-revOC/ocKV%2BKU.eqs) · [ocKV+L2.eqs](presets/KA10-10/Constructeur-revOC/ocKV%2BL2.eqs) · [ocKVsolo.eqs](presets/KA10-10/Constructeur-revOC/ocKVsolo.eqs) · [ocKZ+KS.eqs](presets/KA10-10/Constructeur-revOC/ocKZ%2BKS.eqs) · [ocKZ+KU.eqs](presets/KA10-10/Constructeur-revOC/ocKZ%2BKU.eqs)

**Rev OD · 18 files**

[odK12M12.eqs](presets/KA10-10/Constructeur-revOD/odK12M12.eqs) · [odK12M18.eqs](presets/KA10-10/Constructeur-revOD/odK12M18.eqs) · [odK22M18.eqs](presets/KA10-10/Constructeur-revOD/odK22M18.eqs) · [odK5+KU.eqs](presets/KA10-10/Constructeur-revOD/odK5%2BKU.eqs) · [odK52KSS.eqs](presets/KA10-10/Constructeur-revOD/odK52KSS.eqs) · [odK52KU.eqs](presets/KA10-10/Constructeur-revOD/odK52KU.eqs) · [odK52M12.eqs](presets/KA10-10/Constructeur-revOD/odK52M12.eqs) · [odKT+KS.eqs](presets/KA10-10/Constructeur-revOD/odKT%2BKS.eqs) · [odKT+KU.eqs](presets/KA10-10/Constructeur-revOD/odKT%2BKU.eqs) · [odKT2+KU.eqs](presets/KA10-10/Constructeur-revOD/odKT2%2BKU.eqs) · [odKU36.eqs](presets/KA10-10/Constructeur-revOD/odKU36.eqs) · [odKV+KS.eqs](presets/KA10-10/Constructeur-revOD/odKV%2BKS.eqs) · [odKV+KU.eqs](presets/KA10-10/Constructeur-revOD/odKV%2BKU.eqs) · [odKV+M2.eqs](presets/KA10-10/Constructeur-revOD/odKV%2BM2.eqs) · [odKZ+KS.eqs](presets/KA10-10/Constructeur-revOD/odKZ%2BKS.eqs) · [odKZ+KU.eqs](presets/KA10-10/Constructeur-revOD/odKZ%2BKU.eqs) · [odP52M12.eqs](presets/KA10-10/Constructeur-revOD/odP52M12.eqs) · [oeM12+33.eqs](presets/KA10-10/Constructeur-revOD/oeM12%2B33.eqs)

**Release E · 1 files**

[oeM12+33.eqs](presets/KA10-10/Constructeur-releaseE/oeM12%2B33.eqs)

</details>

<details>
<summary>KA40 · 44 factory files</summary>

**Rev RB · 26 files**

[rbFLAT+3.eqs](presets/KA40/Constructeur-revRB/rbFLAT%2B3.eqs) · [rbFLAT+5.eqs](presets/KA40/Constructeur-revRB/rbFLAT%2B5.eqs) · [rbFLAT.EQS](presets/KA40/Constructeur-revRB/rbFLAT.EQS) · [rbKK100.eqs](presets/KA40/Constructeur-revRB/rbKK100.eqs) · [rbKK200.EQS](presets/KA40/Constructeur-revRB/rbKK200.EQS) · [rbKK50.EQS](presets/KA40/Constructeur-revRB/rbKK50.EQS) · [rbKKS50.EQS](presets/KA40/Constructeur-revRB/rbKKS50.EQS) · [rbKL12.eqs](presets/KA40/Constructeur-revRB/rbKL12.eqs) · [rbKL18.EQS](presets/KA40/Constructeur-revRB/rbKL18.EQS) · [rbKL181d.eqs](presets/KA40/Constructeur-revRB/rbKL181d.eqs) · [rbKL182d.eqs](presets/KA40/Constructeur-revRB/rbKL182d.eqs) · [rbKL183d.eqs](presets/KA40/Constructeur-revRB/rbKL183d.eqs) · [rbKM81F.EQS](presets/KA40/Constructeur-revRB/rbKM81F.EQS) · [rbKM83F.EQS](presets/KA40/Constructeur-revRB/rbKM83F.EQS) · [rbKR200.eqs](presets/KA40/Constructeur-revRB/rbKR200.eqs) · [rbKS+KV.EQS](presets/KA40/Constructeur-revRB/rbKS%2BKV.EQS) · [rbKV.eqs](presets/KA40/Constructeur-revRB/rbKV.eqs) · [rbL12+K1.eqs](presets/KA40/Constructeur-revRB/rbL12%2BK1.eqs) · [rbL12+K2.eqs](presets/KA40/Constructeur-revRB/rbL12%2BK2.eqs) · [rbL18+K2.eqs](presets/KA40/Constructeur-revRB/rbL18%2BK2.eqs) · [rbMH150.EQS](presets/KA40/Constructeur-revRB/rbMH150.EQS) · [rbS+MH.eqs](presets/KA40/Constructeur-revRB/rbS%2BMH.eqs) · [rbS50+K2.eqs](presets/KA40/Constructeur-revRB/rbS50%2BK2.eqs) · [rbSUB150.EQS](presets/KA40/Constructeur-revRB/rbSUB150.EQS) · [rbSUB80.EQS](presets/KA40/Constructeur-revRB/rbSUB80.EQS) · [rcKR400.eqs](presets/KA40/Constructeur-revRB/rcKR400.eqs)

**Rev RD · 16 files**

[rdK12M12.eqs](presets/KA40/Constructeur-revRD/rdK12M12.eqs) · [rdK22M18.eqs](presets/KA40/Constructeur-revRD/rdK22M18.eqs) · [rdK22M21.eqs](presets/KA40/Constructeur-revRD/rdK22M21.eqs) · [rdK52M12.eqs](presets/KA40/Constructeur-revRD/rdK52M12.eqs) · [rdKK102.eqs](presets/KA40/Constructeur-revRD/rdKK102.eqs) · [rdKK2mt.eqs](presets/KA40/Constructeur-revRD/rdKK2mt.eqs) · [rdKK52.eqs](presets/KA40/Constructeur-revRD/rdKK52.eqs) · [rdKMT12P.eqs](presets/KA40/Constructeur-revRD/rdKMT12P.eqs) · [rdKMT18P.eqs](presets/KA40/Constructeur-revRD/rdKMT18P.eqs) · [rdKMT21P.eqs](presets/KA40/Constructeur-revRD/rdKMT21P.eqs) · [rdKP102.eqs](presets/KA40/Constructeur-revRD/rdKP102.eqs) · [rdKP2mt.eqs](presets/KA40/Constructeur-revRD/rdKP2mt.eqs) · [rdKP52.eqs](presets/KA40/Constructeur-revRD/rdKP52.eqs) · [rdKV.eqs](presets/KA40/Constructeur-revRD/rdKV.eqs) · [rdP22M18.eqs](presets/KA40/Constructeur-revRD/rdP22M18.eqs) · [rdP22M21.eqs](presets/KA40/Constructeur-revRD/rdP22M21.eqs)

**Release E · 2 files**

[reKANf_rev01.eqs](presets/KA40/Constructeur-releaseE/reKANf_rev01.eqs) · [reKANhp_rev01.eqs](presets/KA40/Constructeur-releaseE/reKANhp_rev01.eqs)

</details>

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
| **Select a slot** | Loads its matching local **Library EQS** if available. The library includes the original bank inventory, factory presets such as KK102 and KL18, and a KU210 preset for 4 Ω. |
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

### Four independent channels across two stereo EQS files

1. Select **Two EQS files · 4 channels** beside **Open EQS…** and open a two-channel EQS for **Channels 1 & 2**. Choose a second two-channel EQS for **Channels 3 & 4** when prompted. You can select the same file twice to start with matching settings.
2. Use the channel menu to view one channel, **Channels 1 & 2**, **Channels 3 & 4**, or **All channels**. Each channel has its own nine EQ sections. **Link selected pair** applies edits to the selected channel and its partner. **Copy channel** copies EQ sections between any two channels.
3. Use **Save as…** to save a single `.kadsp` project. Reopen it through **Open EQS…**. Use **Export EQS** to export either pair as a two-channel EQS for its own stereo destination. The project preserves the other DSP words from each source file.

### Four-output EQS editing for KA10-10

Open a [KA10-10 factory EQS file](presets/KA10-10/) and choose **All channels**, one of the two pairs, or a single channel. **Auto layout** recognizes the archived KA10-10 file naming convention. For other file names, select **KA10-10 · 4 outputs** before clicking **Open EQS…**. The legacy EQS file itself carries no model identifier.

Channels 1 and 2 each have nine editable EQ sections and can be linked or copied. Channels 3 and 4 show the same four-section EQ from the factory file layout for the summed outputs. An edit to either shared output appears on both. The response graph represents those editable sections. [KA10, KA40 and KA10-10 output wiring](https://www.fullcompass.com/common/files/16644-Manual.pdf#page=4)

**Save as…** exports the edited EQS locally. The 195-word file structure is preserved, including the original routing and protection data outside the editable sections. RS-485 upload for the KA10-10 still needs hardware verification.

## Hardware limits

The graph calculates the local EQS response at 48 kHz as you edit. DSP coefficient readback and continuous updates during playback remain unverified on KA10 firmware 2.6.0. **Write** sends a preset in a separate operation. An `MXV` response enables read-only operation, with editing and file saving available locally.

The KA10 manual describes clip and sustained-signal limiters. Editing limiter threshold, attack or release through EQS remains unverified, as do compressor, delay, Mid/Side, linear-phase EQ and remote mute on this hardware. [KA10 manual, pp. 13 and 15](https://public-files.k-array.com/downloads/user_guides/ka/KA10_manual_eng_revB.pdf#page=15)

Product imagery and branding are credited to K-array. [KA10 product page](https://www.k-array.com/en/product/ka10)

## Tests

```sh
python -m unittest discover -s tests -v
```
