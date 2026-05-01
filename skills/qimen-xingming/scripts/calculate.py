"""姓名学 Skill 计算器：XingmingInput → XingmingResult JSON。

算法（与 tt-divination/src/modules/xingming/core/xingming.ts 完全一致）：
    1. 仅支持 CJK 中文姓名（1-2 字姓 + 1-2 字名）
    2. 每字康熙笔画：
       - 优先查 kangxiCorrections.json（~295 字简繁差异修正）
       - 兜底查 strokes.json（~20976 字简化笔画字典）
       - 都未命中 → strokes-not-found
    3. 五格（熊崎派）：
       tian: 单姓 = strokes[0]+1; 复姓 = strokes[0]+strokes[1]
       ren:  单姓 = strokes[0]+strokes[1]; 复姓 = strokes[1]+strokes[2]
       di:   单名 = strokes[S]+1; 双名 = strokes[S]+strokes[S+1]
       zong: sum(strokes)
       wai:  单姓单名=2; 其他=zong-ren+1
    4. 五格 → 81 数理（normalize: ((n-1)%81)+1）→ {level, element, summary, description}
    5. 字五行：按康熙笔画末位 → 5 行
    6. 三才（天/人/地三格元素）：按相生相克算法判等级
    7. 综合评分：5 格加权（人 0.30, 总 0.25, 地 0.20, 外 0.15, 天 0.10）

CLI：
    python3 calculate.py --surname 张 --given 伟
    python3 calculate.py --surname 欧阳 --given 思齐 --gender female
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Literal

from data_loader import load_json
from errors import FortuneError


_STROKES = load_json("strokes.json")
_KANGXI_CORRECTIONS = load_json("kangxiCorrections.json")
_NUMEROLOGY = load_json("numerology.json")
_COMPOUND_SURNAMES = set(load_json("compoundSurnames.json"))


_NUM_BY_NUMBER = {int(it["number"]): it for it in _NUMEROLOGY}

_CJK_RE = re.compile(r"^[\u4e00-\u9fff]+$")


_LEVEL_SCORE = {"大吉": 95, "吉": 82, "中吉": 72, "中平": 60, "凶": 45, "大凶": 30}
_GRID_WEIGHT = {"tian": 0.10, "ren": 0.30, "zong": 0.25, "di": 0.20, "wai": 0.15}


_ELEMENT_BY_LAST_DIGIT = {
    1: "木", 2: "木",
    3: "火", 4: "火",
    5: "土", 6: "土",
    7: "金", 8: "金",
    9: "水", 0: "水",
}


_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def _kangxi_strokes(char: str) -> int:
    """康熙笔画：修正表优先，simplified 兜底。"""
    if char in _KANGXI_CORRECTIONS:
        return int(_KANGXI_CORRECTIONS[char])
    if char in _STROKES:
        return int(_STROKES[char])
    raise FortuneError(
        module="xingming",
        code="strokes-not-found",
        message=f"未收录字：{char}",
        details={"char": char},
    )


def _simplified_strokes(char: str) -> int:
    """简化笔画。"""
    if char in _STROKES:
        return int(_STROKES[char])
    if char in _KANGXI_CORRECTIONS:
        return int(_KANGXI_CORRECTIONS[char])
    raise FortuneError(
        module="xingming",
        code="strokes-not-found",
        message=f"未收录字：{char}",
        details={"char": char},
    )


def _element_by_strokes(strokes: int) -> str:
    last = strokes % 10
    return _ELEMENT_BY_LAST_DIGIT[last]


def _normalize_grid(n: int) -> int:
    if n < 1:
        return 1
    if n <= 81:
        return n
    return ((n - 1) % 81) + 1


def _make_grid_info(num: int) -> dict[str, Any]:
    normalized = _normalize_grid(num)
    entry = _NUM_BY_NUMBER.get(normalized)
    if entry is None:
        raise FortuneError(
            module="xingming",
            code="invariant",
            message=f"81 数理缺条目：{normalized}",
            details={"gridNumber": num, "normalized": normalized},
        )
    return {"number": num, "entry": entry}


def _compute_grid_numbers(
    strokes: list[int],
    surname_len: int,
    given_len: int,
) -> dict[str, int]:
    if surname_len == 1:
        tian = strokes[0] + 1
        ren = strokes[0] + strokes[1]
    else:
        tian = strokes[0] + strokes[1]
        ren = strokes[1] + strokes[2]

    s = surname_len
    if given_len == 1:
        di = strokes[s] + 1
    else:
        di = strokes[s] + strokes[s + 1]

    zong = sum(strokes)

    if surname_len == 1 and given_len == 1:
        wai = 2
    else:
        wai = zong - ren + 1

    return {"tian": tian, "ren": ren, "di": di, "wai": wai, "zong": zong}


def _relate(a: str, b: str) -> str:
    """五行 A → B 关系。"""
    if a == b:
        return "tongHe"
    if _SHENG[a] == b:
        return "sheng"
    if _KE[a] == b:
        return "ke"
    if _SHENG[b] == a:
        return "xie"
    return "hao"


def _judge_sancai_level(
    tian_to_ren: str,
    ren_to_di: str,
    combo: tuple[str, str, str],
) -> str:
    """5 档三才判定（与 tt-divination/data/sancai.ts 一致）。"""
    t, r, d = combo
    all_same = t == r == d

    def _is_neg(rel: str) -> bool:
        return rel in ("ke", "hao")

    def _is_pos(rel: str) -> bool:
        return rel in ("sheng", "tongHe")

    if all_same:
        return "大吉"
    if tian_to_ren == "sheng" and ren_to_di == "sheng":
        return "大吉"

    neg_count = (1 if _is_neg(tian_to_ren) else 0) + (1 if _is_neg(ren_to_di) else 0)
    if neg_count >= 2:
        return "大凶"

    pos_count = (1 if _is_pos(tian_to_ren) else 0) + (1 if _is_pos(ren_to_di) else 0)

    if neg_count == 1:
        return "凶"
    if pos_count == 2:
        if tian_to_ren == "sheng" or ren_to_di == "sheng":
            return "吉"
        return "中吉"
    return "中吉"


_SANCAI_LEVEL_KEY = {
    "大吉": "great",
    "吉": "good",
    "中吉": "mid",
    "凶": "bad",
    "大凶": "worst",
}

_SANCAI_LEVEL_SUMMARY = {
    "大吉": "三才相生 · 基业稳固",
    "吉": "生扶有力 · 顺势可成",
    "中吉": "不冲不悖 · 守成可安",
    "凶": "一处生克 · 须留意应对",
    "大凶": "层层相克 · 需慎防波折",
}


def _get_sancai_verdict(grids: dict[str, dict[str, Any]]) -> dict[str, Any]:
    t = grids["tian"]["entry"]["element"]
    r = grids["ren"]["entry"]["element"]
    d = grids["di"]["entry"]["element"]
    tian_to_ren = _relate(t, r)
    ren_to_di = _relate(r, d)
    level = _judge_sancai_level(tian_to_ren, ren_to_di, (t, r, d))

    return {
        "combo": [t, r, d],
        "level": level,
        "levelKey": _SANCAI_LEVEL_KEY[level],
        "summary": _SANCAI_LEVEL_SUMMARY[level],
        "tianToRen": tian_to_ren,
        "renToDi": ren_to_di,
    }


def _compute_overall_score(grids: dict[str, dict[str, Any]]) -> int:
    s = 0.0
    for name, weight in _GRID_WEIGHT.items():
        level = grids[name]["entry"]["level"]
        s += _LEVEL_SCORE[level] * weight
    return round(s)


def _score_to_badge(score: int) -> tuple[str, str]:
    if score >= 90:
        return "优", "excellent"
    if score >= 75:
        return "良", "good"
    if score >= 60:
        return "中", "fair"
    return "差", "poor"


def calculate(
    *,
    surname: str,
    given_name: str,
    gender: Literal["male", "female"] | None = None,
    birth_year: int | None = None,
) -> dict[str, Any]:
    surname = (surname or "").strip()
    given_name = (given_name or "").strip()

    if not surname:
        raise FortuneError(
            module="xingming",
            code="invalid-input",
            message="姓氏不能为空",
            details={"field": "surname", "reason": "empty"},
        )
    if not given_name:
        raise FortuneError(
            module="xingming",
            code="invalid-input",
            message="名字不能为空",
            details={"field": "givenName", "reason": "empty"},
        )

    if not _CJK_RE.match(surname):
        raise FortuneError(
            module="xingming",
            code="invalid-input",
            message="姓氏须为中文（CJK 汉字）",
            details={"field": "surname", "reason": "non-cjk", "raw": surname},
        )
    if not _CJK_RE.match(given_name):
        raise FortuneError(
            module="xingming",
            code="invalid-input",
            message="名字须为中文（CJK 汉字）",
            details={"field": "givenName", "reason": "non-cjk", "raw": given_name},
        )

    surname_len = len(surname)
    given_len = len(given_name)
    if surname_len not in (1, 2):
        raise FortuneError(
            module="xingming",
            code="invalid-input",
            message=f"姓氏长度 {surname_len} 不在 [1,2]",
            details={"field": "surname", "length": surname_len},
        )
    if given_len not in (1, 2):
        raise FortuneError(
            module="xingming",
            code="invalid-input",
            message=f"名字长度 {given_len} 不在 [1,2]",
            details={"field": "givenName", "length": given_len},
        )

    full_name = surname + given_name
    char_list = list(full_name)

    chars: list[dict[str, Any]] = []
    strokes_kangxi: list[int] = []
    for c in char_list:
        kangxi = _kangxi_strokes(c)
        simplified = _simplified_strokes(c)
        chars.append({
            "char": c,
            "kangxi": kangxi,
            "simplified": simplified,
            "element": _element_by_strokes(kangxi),
        })
        strokes_kangxi.append(kangxi)

    numbers = _compute_grid_numbers(strokes_kangxi, surname_len, given_len)

    grids = {
        "tian": _make_grid_info(numbers["tian"]),
        "ren": _make_grid_info(numbers["ren"]),
        "di": _make_grid_info(numbers["di"]),
        "wai": _make_grid_info(numbers["wai"]),
        "zong": _make_grid_info(numbers["zong"]),
    }

    sancai = _get_sancai_verdict(grids)
    overall_score = _compute_overall_score(grids)
    overall_badge, overall_badge_key = _score_to_badge(overall_score)

    is_compound = surname in _COMPOUND_SURNAMES

    return {
        "fullName": full_name,
        "surnameLen": surname_len,
        "givenLen": given_len,
        "isCompoundSurname": is_compound,
        "chars": chars,
        "grids": grids,
        "sancai": sancai,
        "overallScore": overall_score,
        "overallBadge": overall_badge,
        "overallBadgeKey": overall_badge_key,
        "input": {
            "surname": surname,
            "givenName": given_name,
            "gender": gender,
            "birthYear": birth_year,
        },
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-xingming.calculate",
        description="姓名学计算器：XingmingInput → XingmingResult JSON",
    )
    p.add_argument("--surname", required=True, help="中文姓氏（1-2 字 CJK 汉字）")
    p.add_argument("--given", required=True, dest="given_name", help="中文名字（1-2 字 CJK 汉字）")
    p.add_argument("--gender", choices=["male", "female"])
    p.add_argument("--birth-year", type=int)
    p.add_argument("--pretty", action="store_true")
    return p


def main() -> int:
    args = _build_argparser().parse_args()
    try:
        result = calculate(
            surname=args.surname,
            given_name=args.given_name,
            gender=args.gender,
            birth_year=args.birth_year,
        )
    except FortuneError as e:
        json.dump({"error": e.to_dict()}, sys.stdout, ensure_ascii=False,
                  indent=2 if args.pretty else None)
        sys.stdout.write("\n")
        return 1

    json.dump(result, sys.stdout, ensure_ascii=False,
              indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
