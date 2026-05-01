"""Python 端解梦 runner：用 rapidfuzz 跑同样的 case，与 fuse.js 输出对照。

注意：rapidfuzz 的 score 是 0-100（高分匹配），fuse.js 是 0-1（低分匹配）。
为了对齐，我们把 rapidfuzz 的 score 归一化为 0-1 的"距离"格式：rf_score = 1 - ratio/100
"""

from __future__ import annotations

from typing import Any, Dict, List

DEMO_DREAMS: List[Dict[str, str]] = [
    {"id": "d-001", "keyword": "水",     "interp": "梦见水：吉，预示财运"},
    {"id": "d-002", "keyword": "蛇",     "interp": "梦见蛇：变化或者女性象征"},
    {"id": "d-003", "keyword": "飞",     "interp": "梦见飞：自由感或追求愿望"},
    {"id": "d-004", "keyword": "死了",   "interp": "梦见死亡：象征转变与新生"},
    {"id": "d-005", "keyword": "老虎",   "interp": "梦见老虎：威权象征或挑战"},
    {"id": "d-006", "keyword": "结婚",   "interp": "梦见结婚：人际关系将有变化"},
    {"id": "d-007", "keyword": "牙齿",   "interp": "梦见牙齿：健康或近况担忧"},
    {"id": "d-008", "keyword": "飘",     "interp": "梦见漂浮：心情不安或顺势"},
    {"id": "d-009", "keyword": "老朋友", "interp": "梦见老朋友：怀旧或人脉机遇"},
    {"id": "d-010", "keyword": "新车",   "interp": "梦见新车：新阶段或新目标"},
    {"id": "d-011", "keyword": "磕头",   "interp": "梦见磕头：传统象征敬意或负担"},
    {"id": "d-012", "keyword": "狮子",   "interp": "梦见狮子：强势力量或贵人"},
]


def run(case_input: Dict[str, Any]) -> Dict[str, Any]:
    from rapidfuzz import fuzz, process

    query = case_input.get("query", "")
    if not query:
        return {"query": "", "top": []}

    keywords = [(d["keyword"], d) for d in DEMO_DREAMS]
    matches = process.extract(
        query,
        [k[0] for k in keywords],
        scorer=fuzz.partial_ratio,
        limit=5,
    )
    results = []
    for kw, ratio, idx in matches:
        d = keywords[idx][1]
        results.append({
            "id": d["id"],
            "keyword": kw,
            "score": round(1.0 - ratio / 100.0, 4),
        })

    return {"query": query, "top": results}
