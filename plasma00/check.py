# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml>=6"]
# ///
"""plasma00: records.yaml / sources.yaml の不備を一覧表示する。

    uv run plasma00/check.py

不備があれば 1 行ずつ表示して終了コード 1、無ければ件数だけ表示して 0。ファイルは書き換えない。
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent

CONFIG = {"ball", "electrodes"}
COUPLING = {"internal", "external", "mixed", None}
V_UNIT = {"peak", "rms", "pp", "dc", "unknown"}
WAVEFORM = {"sine", "pulse", "square", "dc", "damped", "unknown"}
CONFIDENCE = {"high", "medium", "low"}
QUOTE_CHECK = {"matched", "unmatched", None}
KIND = {"paper", "patent", "datasheet", "textbook", "thesis", "hobby", "product", "appnote", "own"}
ACCESS = {"open", "paywalled", "partial", None}

RECORD_KEYS = [
    "id", "image", "source", "gas", "pressure_torr", "config", "coupling", "gap_mm", "freq_hz",
    "waveform", "v_ignite", "v_sustain", "v_unit", "current_ma", "power_w", "geometry",
    "appearance_ja", "evidence", "locator", "quote_check", "confidence", "note_ja",
]  # fmt: skip
RANGE_KEYS = ["pressure_torr", "gap_mm", "freq_hz", "v_ignite", "v_sustain", "current_ma", "power_w"]


def is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def is_range(x) -> bool:
    return x is None or is_num(x) or (isinstance(x, list) and len(x) == 2 and all(is_num(v) for v in x))


def validate(sources: list[dict], records: list[dict]) -> list[str]:
    errs: list[str] = []
    keys = [s.get("key") for s in sources]
    for k in {k for k in keys if keys.count(k) > 1}:
        errs.append(f"sources: key が重複: {k}")
    for s in sources:
        if s.get("kind") not in KIND:
            errs.append(f"sources[{s.get('key')}]: kind が不正: {s.get('kind')}")
        if s.get("access") not in ACCESS:
            errs.append(f"sources[{s.get('key')}]: access が不正: {s.get('access')}")
    ids = [r.get("id") for r in records]
    for i in {i for i in ids if ids.count(i) > 1}:
        errs.append(f"records: id が重複: {i}")
    for r in records:
        rid = r.get("id")
        for k in r:
            if k not in RECORD_KEYS:
                errs.append(f"{rid}: 未知の項目 {k}")
        if r.get("source") not in keys:
            errs.append(f"{rid}: source が sources.yaml に無い: {r.get('source')}")
        if r.get("config") not in CONFIG:
            errs.append(f"{rid}: config が不正: {r.get('config')}")
        if r.get("coupling") not in COUPLING:
            errs.append(f"{rid}: coupling が不正: {r.get('coupling')}")
        if r.get("v_unit") not in V_UNIT:
            errs.append(f"{rid}: v_unit が不正: {r.get('v_unit')}")
        if r.get("waveform") not in WAVEFORM:
            errs.append(f"{rid}: waveform が不正: {r.get('waveform')}")
        if r.get("confidence") not in CONFIDENCE:
            errs.append(f"{rid}: confidence が不正: {r.get('confidence')}")
        if r.get("quote_check") not in QUOTE_CHECK:
            errs.append(f"{rid}: quote_check が不正: {r.get('quote_check')}")
        if r.get("image") and not (HERE / "papers" / r["image"]).is_file():
            errs.append(f"{rid}: image のファイルが無い: papers/{r['image']}")
        if not r.get("gas"):
            errs.append(f"{rid}: gas が空")
        for k in RANGE_KEYS:
            if not is_range(r.get(k)):
                errs.append(f"{rid}: {k} は数値か [下限, 上限] か null: {r.get(k)!r}")
    return errs


def main() -> int:
    sources = yaml.safe_load((HERE / "sources.yaml").read_text(encoding="utf-8")) or []
    records = yaml.safe_load((HERE / "records.yaml").read_text(encoding="utf-8")) or []
    errs = validate(sources, records)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        print(f"\n{len(errs)} 件の不備。", file=sys.stderr)
        return 1
    print(f"不備なし。records {len(records)} / sources {len(sources)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
