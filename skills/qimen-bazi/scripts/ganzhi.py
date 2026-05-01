"""干支基础工具。

包含：
    - 10 天干 / 12 地支 / 60 甲子常量
    - 天干 → 五行 / 阴阳
    - 地支 → 五行 / 生肖
    - 60 甲子的下标运算

设计：纯静态查表，零依赖（不调 tyme4py）。
       让上层算法在拿到 tyme4ts 字符串结果后能快速反查属性。
"""

from __future__ import annotations

from typing import Final


HEAVEN_STEMS: Final[tuple[str, ...]] = (
    "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸",
)

EARTH_BRANCHES: Final[tuple[str, ...]] = (
    "子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥",
)

ZODIAC: Final[tuple[str, ...]] = (
    "鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪",
)


_STEM_ELEMENT: Final[dict[str, str]] = {
    "甲": "木", "乙": "木",
    "丙": "火", "丁": "火",
    "戊": "土", "己": "土",
    "庚": "金", "辛": "金",
    "壬": "水", "癸": "水",
}


_BRANCH_ELEMENT: Final[dict[str, str]] = {
    "寅": "木", "卯": "木",
    "巳": "火", "午": "火",
    "辰": "土", "丑": "土", "戌": "土", "未": "土",
    "申": "金", "酉": "金",
    "亥": "水", "子": "水",
}


_STEM_YINYANG: Final[dict[str, str]] = {
    s: ("阳" if i % 2 == 0 else "阴") for i, s in enumerate(HEAVEN_STEMS)
}


_BRANCH_YINYANG: Final[dict[str, str]] = {
    b: ("阳" if i % 2 == 0 else "阴") for i, b in enumerate(EARTH_BRANCHES)
}


def _build_sixty_cycle() -> tuple[str, ...]:
    out: list[str] = []
    for i in range(60):
        out.append(HEAVEN_STEMS[i % 10] + EARTH_BRANCHES[i % 12])
    return tuple(out)


SIXTY_CYCLE: Final[tuple[str, ...]] = _build_sixty_cycle()


def stem_element(stem: str) -> str:
    if stem not in _STEM_ELEMENT:
        raise ValueError(f"未知天干: {stem!r}")
    return _STEM_ELEMENT[stem]


def branch_element(branch: str) -> str:
    if branch not in _BRANCH_ELEMENT:
        raise ValueError(f"未知地支: {branch!r}")
    return _BRANCH_ELEMENT[branch]


def stem_yinyang(stem: str) -> str:
    if stem not in _STEM_YINYANG:
        raise ValueError(f"未知天干: {stem!r}")
    return _STEM_YINYANG[stem]


def branch_yinyang(branch: str) -> str:
    if branch not in _BRANCH_YINYANG:
        raise ValueError(f"未知地支: {branch!r}")
    return _BRANCH_YINYANG[branch]


def branch_zodiac(branch: str) -> str:
    if branch not in EARTH_BRANCHES:
        raise ValueError(f"未知地支: {branch!r}")
    return ZODIAC[EARTH_BRANCHES.index(branch)]


def sixty_cycle_index(ganzhi: str) -> int:
    if ganzhi not in SIXTY_CYCLE:
        raise ValueError(f"非合法甲子: {ganzhi!r}")
    return SIXTY_CYCLE.index(ganzhi)
