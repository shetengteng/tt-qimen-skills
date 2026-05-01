"""观音灵签 Skill 计算器：LingqianInput → LingqianResult JSON。

算法：纯随机抽签（可指定 seed 用于可重现测试） + 100 签数据查表。
    - 数据：scripts/data/lingqian/guanyin.json（共 100 签）
    - 避开 last_id：避免连续抽到同一签
    - question 必填：迫使用户先入心，杜绝空抽

CLI：
    # 真实抽签
    python3 calculate.py --question "我跟他能不能结婚" --topic marriage

    # 可重现（CI / 测试用）
    python3 calculate.py --question "..." --seed 42

    # 指定避开上次签
    python3 calculate.py --question "..." --last-id 7
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from typing import Any

from data_loader import load_json
from errors import FortuneError


_ITEMS: list[dict[str, Any]] = load_json("guanyin.json")

_VALID_TOPICS = ("overall", "family", "marriage", "career", "wealth", "travel", "health")


def calculate(
    *,
    question: str,
    topic: str = "overall",
    last_id: int | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    if not question or not question.strip():
        raise FortuneError(
            module="lingqian",
            code="invalid-input",
            message="question 必填；灵签需要您先有心中所问",
        )
    if topic not in _VALID_TOPICS:
        raise FortuneError(
            module="lingqian",
            code="invalid-input",
            message=f"topic={topic} 不在 {_VALID_TOPICS}",
            details={"topic": topic, "valid": list(_VALID_TOPICS)},
        )

    pool = _ITEMS
    if last_id is not None:
        filtered = [x for x in _ITEMS if x["id"] != last_id]
        pool = filtered if filtered else _ITEMS

    rng = random.Random(seed) if seed is not None else random
    item = rng.choice(pool)

    return {
        "item": item,
        "drawnAt": int(time.time() * 1000),
        "question": question.strip(),
        "topic": topic,
    }


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qimen-lingqian.calculate",
        description="观音灵签抽签器：LingqianInput → LingqianResult JSON",
    )
    p.add_argument("--question", required=True, help="心中所问（必填）")
    p.add_argument("--topic", default="overall", choices=_VALID_TOPICS)
    p.add_argument("--last-id", type=int, help="上次抽到的签号；本次会避开")
    p.add_argument("--seed", type=int, help="可重现抽签（CI / 测试用）")
    p.add_argument("--pretty", action="store_true")
    return p


def main() -> int:
    args = _build_argparser().parse_args()
    try:
        result = calculate(
            question=args.question,
            topic=args.topic,
            last_id=args.last_id,
            seed=args.seed,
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
