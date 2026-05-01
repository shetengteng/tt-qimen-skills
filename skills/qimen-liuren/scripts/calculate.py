"""小六壬 Skill 计算器：LiurenInput → LiurenResult JSON。

算法：三步累加
    起点 = 大安（index 0）
    第 1 步：pos = (0 + month - 1) % 6 → P1
    第 2 步：pos = (P1 + day - 1) % 6 → P2
    第 3 步：pos = (P2 + hour - 1) % 6 → P3
    P3 即最终落宫

输入：
    - month / day：农历月 / 日（1-based）
    - hour：时辰序号 1=子, 2=丑, ..., 12=亥
    - aspect：overall / career / love / wealth / health / travel
    - question：可选，用户心念
    - 当前时刻起卦：通过 --now 跳过 month/day/hour，自动取当前农历月/日/时辰

CLI：
    # 当下起卦
    python3 calculate.py --now --aspect career --question "该不该签合同"

    # 指定时刻
    python3 calculate.py --month 5 --day 1 --hour 5 --aspect love
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from typing import Any

from data_loader import load_json
from errors import FortuneError


_HOUR_BRANCH_NAMES = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")


def _clock_hour_to_branch_index(clock_hour: int) -> int:
    """clock 24h → 时辰序号 1-12（子=1, 亥=12）。"""
    if clock_hour == 23 or clock_hour == 0:
        return 1
    return ((clock_hour + 1) // 2) % 12 + 1


def _now_to_lunar_inputs() -> dict[str, Any]:
    """取当前时间，转换为农历月/日/时辰序号 + 标签。"""
    from tyme4py.solar import SolarDay
    now = datetime.now()
    sd = SolarDay.from_ymd(now.year, now.month, now.day)
    ld = sd.get_lunar_day()
    lunar_month = ld.get_lunar_month()
    month_num = abs(lunar_month.get_month())
    day_num = ld.get_day()
    hour_idx = _clock_hour_to_branch_index(now.hour)

    return {
        "month": month_num,
        "day": day_num,
        "hour": hour_idx,
        "lunarDateLabel": ld.__str__(),
        "hourBranchLabel": _HOUR_BRANCH_NAMES[hour_idx - 1] + "时",
    }


_VALID_ASPECTS = ("overall", "career", "love", "wealth", "health", "travel")


def calculate(
    *,
    month: int,
    day: int,
    hour: int,
    aspect: str = "overall",
    question: str | None = None,
    last_id: int | None = None,
    lunar_date_label: str = "",
    hour_branch_label: str = "",
) -> dict[str, Any]:
    if not (1 <= month <= 12):
        raise FortuneError(module="liuren", code="invalid-input",
                           message=f"month 必须在 [1,12]，got {month}")
    if not (1 <= day <= 30):
        raise FortuneError(module="liuren", code="invalid-input",
                           message=f"day 必须在 [1,30]，got {day}")
    if not (1 <= hour <= 12):
        raise FortuneError(module="liuren", code="invalid-input",
                           message=f"hour 必须在 [1,12]，got {hour}")
    if aspect not in _VALID_ASPECTS:
        raise FortuneError(module="liuren", code="invalid-input",
                           message=f"aspect 必须是 {_VALID_ASPECTS} 之一")

    palaces_data = load_json("palaces.json")
    order = palaces_data["PALACES_ORDER"]
    palaces = palaces_data["PALACES"]

    pos = 0
    path = []

    pos = (pos + month - 1) % 6
    path.append(order[pos])

    pos = (pos + day - 1) % 6
    path.append(order[pos])

    pos = (pos + hour - 1) % 6
    path.append(order[pos])

    final_name = order[pos]

    if last_id is not None and 0 <= last_id < 6 and order[last_id] == final_name:
        pos = (pos + 1) % 6
        path[-1] = order[pos]
        final_name = order[pos]

    palace = palaces[final_name]

    return {
        "palace": palace,
        "steps": {"month": month, "day": day, "hour": hour},
        "path": path,
        "aspect": aspect,
        "question": question,
        "lunarDateLabel": lunar_date_label,
        "hourBranchLabel": hour_branch_label or (_HOUR_BRANCH_NAMES[hour - 1] + "时"),
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="qimen-liuren.calculate",
                                description="小六壬：LiurenInput → LiurenResult JSON")
    p.add_argument("--now", action="store_true", help="用当前时刻起卦")
    p.add_argument("--month", type=int)
    p.add_argument("--day", type=int)
    p.add_argument("--hour", type=int, help="时辰序号 1=子...12=亥")
    p.add_argument("--aspect", choices=list(_VALID_ASPECTS), default="overall")
    p.add_argument("--question", help="占问心念")
    p.add_argument("--last-id", type=int, help="上次落宫 index，用于避免连续相同")
    p.add_argument("--json", help="完整 JSON 字符串")
    p.add_argument("--stdin", action="store_true")
    p.add_argument("--pretty", action="store_true")
    return p


def main() -> int:
    args = _build_argparser().parse_args()

    try:
        if args.json:
            data = json.loads(args.json)
        elif args.stdin:
            data = json.loads(sys.stdin.read())
        elif args.now:
            data = _now_to_lunar_inputs()
            data["aspect"] = args.aspect
            data["question"] = args.question
            data["last_id"] = args.last_id
        else:
            if args.month is None or args.day is None or args.hour is None:
                raise FortuneError(module="liuren", code="invalid-input",
                                   message="必须提供 --now 或 (--month/--day/--hour)")
            data = {
                "month": args.month,
                "day": args.day,
                "hour": args.hour,
                "aspect": args.aspect,
                "question": args.question,
                "last_id": args.last_id,
                "lunarDateLabel": "",
                "hourBranchLabel": "",
            }

        result = calculate(
            month=int(data["month"]),
            day=int(data["day"]),
            hour=int(data["hour"]),
            aspect=str(data.get("aspect", "overall")),
            question=data.get("question"),
            last_id=data.get("last_id") or data.get("lastId"),
            lunar_date_label=str(data.get("lunarDateLabel", "")),
            hour_branch_label=str(data.get("hourBranchLabel", "")),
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
