# KA10 presets

## Preset files used with the KA10

| Loudspeaker | Files | Source |
| --- | --- | --- |
| KU210 at 4 Ω | [Initial bench preset](KU210/KU210-4ohm-KA10-ESSAI-BANC.EQS), [+2 dB](KU210/KU210-4ohm-KA10-plus2dB.EQS), [+6 dB](KU210/KU210-4ohm-KA10-plus6dB-ESSAI-BANC.EQS), [+9 dB](KU210/KU210-4ohm-KA10-plus9dB-ESSAI-BANC.EQS), [+10 dB](KU210/KU210-4ohm-KA10-plus10dB-ESSAI-BANC.EQS), [+12 dB](KU210/KU210-4ohm-KA10-plus12dB-ESSAI-BANC.EQS) | Custom bench presets. +10 dB was the last setting requested. Gain suffixes match the original filenames. |
| KK102 | [pdKK102.eqs](Constructeur-revPD/pdKK102.eqs) | Manufacturer preset for KA10 revPD and KK102 at 8 Ω. The file used on the Mac matches the vendor archive. |
| KL18 | [pbKL18.EQS](Constructeur-revPB/pbKL18.EQS) | Manufacturer preset for KA10 revPB. The file used on the Mac matches the vendor archive. |

The KU210 gain variants are bench presets. Output power and the limiter threshold require a separate measurement.

## Original preset bank

The [original KA10 inventory](inventaire-avant-modifications.txt) records the names and locations of all 16 slots before editing. The table matches 15 names to manufacturer files in the KA10 revPD folder of `presets_amps_2013_03.zip` using its two-page KA10 revPD preset chart. Matches are based on the names and configurations. Exact DSP coefficient matches with the original amplifier memory remain unverified.

| Inventory slot | Name read from the amplifier | KA10 manufacturer preset |
| --- | --- | --- |
| 01 | KZ | [pdKZ10.eqs](Constructeur-revPD/pdKZ10.eqs) |
| 02 | KZ+KU | [pdKZ+KU.eqs](Constructeur-revPD/pdKZ+KU.eqs) |
| 03 | KV | [pdKV.eqs](Constructeur-revPD/pdKV.eqs) |
| 04 | KV+KU | [pdKV+KU.eqs](Constructeur-revPD/pdKV+KU.eqs) |
| 05 | KT20 | [pdKT.EQS](Constructeur-revPD/pdKT.EQS) |
| 06 | KT22 | [pdKT22.EQS](Constructeur-revPD/pdKT22.EQS) |
| 07 | KT+KS | [pdKT+KS.EQS](Constructeur-revPD/pdKT+KS.EQS) |
| 08 | KT+KU | [pdKT+KU.eqs](Constructeur-revPD/pdKT+KU.eqs) |
| 09 | KT2+KU | [pdKT2+KU.eqs](Constructeur-revPD/pdKT2+KU.eqs) |
| 10 | KU36 | [pdKU36.eqs](Constructeur-revPD/pdKU36.eqs) |
| 11 | KK52 | [pdKK52.eqs](Constructeur-revPD/pdKK52.eqs) |
| 12 | KK102 | [pdKK102.eqs](Constructeur-revPD/pdKK102.eqs) |
| 13 | KMT18P | No standalone KMT18P file for the KA10 was found. The vendor archive lists KP52 for this slot and includes a KMT18P file for the KA40. |
| 14 | K52+KU | [pdK52KU.eqs](Constructeur-revPD/pdK52KU.eqs) |
| 15 | K52+KS | [pdK52KKS.eqs](Constructeur-revPD/pdK52KKS.eqs) |
| 16 | K52+M2 | [pdK52M12.eqs](Constructeur-revPD/pdK52M12.eqs) |

The manufacturer presets retain their original format. KL18 comes from the KA10 revPB folder in the same archive. The original amplifier inventory captures preset names. The manual describes CLONER mode for copying a complete bank directly between devices. [KA10 manual, p. 10](https://www.fullcompass.com/common/files/16643-Manual.pdf#page=10)
