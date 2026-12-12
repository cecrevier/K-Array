"""Match bank display names to the archived KA10 EQS files."""

from __future__ import annotations

from pathlib import Path


FILES = {
    "KU210": "KU210/KU210-4ohm-KA10-plus10dB-ESSAI-BANC.EQS",
    "KL18": "Constructeur-revPB/pbKL18.EQS",
    **{
        name: f"Constructeur-revPD/{filename}"
        for name, filename in {
            "KZ": "pdKZ10.eqs",
            "KZ+KU": "pdKZ+KU.eqs",
            "KV": "pdKV.eqs",
            "KV+KU": "pdKV+KU.eqs",
            "KT20": "pdKT.EQS",
            "KT22": "pdKT22.EQS",
            "KT+KS": "pdKT+KS.EQS",
            "KT+KU": "pdKT+KU.eqs",
            "KT2+KU": "pdKT2+KU.eqs",
            "KU36": "pdKU36.eqs",
            "KK52": "pdKK52.eqs",
            "KK102": "pdKK102.eqs",
            "K52+KU": "pdK52KU.eqs",
            "K52+KS": "pdK52KKS.eqs",
            "K52+M2": "pdK52M12.eqs",
        }.items()
    },
}


def preset_path(name: str) -> Path | None:
    relative = FILES.get(name.strip().upper())
    if relative is None:
        return None
    package = Path(__file__).resolve().parent
    bundled = package / "preset_files"
    library = bundled if bundled.is_dir() else package.parent / "presets" / "KA10"
    return library / relative
