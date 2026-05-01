# 老黄历 Skill 交互示例

> 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → 渲染后的 user prompt 摘要。

---

## 示例 1：默认单日 + 通用

### 用户原话

> 今天宜不宜？

### Skill 解析

```json
{ "mode": "day", "year": today.y, "month": today.m, "day": today.d, "matter": "general" }
```

### CLI

```bash
python3 skills/qimen-huangli/scripts/calculate.py \
  --year 2026 --month 4 --day 30 \
  | python3 skills/qimen-huangli/scripts/interpret.py --stdin
```

输出：单日完整黄历 + matter.verdict="ping"（通用模式不命中宜也不命中忌）。

---

## 示例 2：单日 + 出行事由

### 用户原话

> 明天出差行不行？

### Skill 解析

```json
{ "mode": "day", "year": tomorrow.y, ..., "matter": "chuxing" }
```

### CLI

```bash
python3 skills/qimen-huangli/scripts/calculate.py \
  --year 2026 --month 5 --day 1 --matter chuxing \
  | python3 skills/qimen-huangli/scripts/interpret.py --stdin
```

LLM 输出会按 system prompt mode=day 的 6 段格式（日期速览 / 宜忌 / 您问的事 / 黄道吉时 / 其他 / 可继续追问）。

---

## 示例 3：找未来 7 天最适合签合同

### 用户原话

> 未来一周哪天最适合签合同？

### Skill 解析

```json
{ "mode": "find-good-day", "year": today.y, ..., "matter": "qianyue", "rangeDays": 7 }
```

### CLI

```bash
python3 skills/qimen-huangli/scripts/calculate.py \
  --mode find-good-day --year 2026 --month 4 --day 30 \
  --matter qianyue --range-days 7 \
  | python3 skills/qimen-huangli/scripts/interpret.py --stdin
```

### calculate.py 输出（摘要）

```json
{
  "mode": "find-good-day",
  "matter": "qianyue",
  "rangeDays": 7,
  "from": "2026-04-30",
  "candidates": [
    { "dateIso": "2026-05-04", "duty": "开", "ecliptic": "黄道",
      "verdict": "yi", "luckyHourCount": 6, "score": 100 },
    { "dateIso": "2026-05-08", "duty": "除", "ecliptic": "黄道",
      "verdict": "yi", "luckyHourCount": 6, "score": 100 },
    ...
  ]
}
```

LLM 按 mode=find-good-day 的 4 段输出（推荐 TOP 3 表 / 最佳推荐 / 备选 / 可继续追问）。

---

## 示例 4：边界 — 不存在的日期

### 用户原话

> 帮我看一下 2026 年 2 月 30 日的黄历。

### CLI

```bash
python3 skills/qimen-huangli/scripts/calculate.py --year 2026 --month 2 --day 30
```

### 输出

```json
{
  "error": {
    "module": "huangli",
    "code": "invalid-input",
    "message": "2026-2-30 不是合法公历日期",
    "details": {"year": 2026, "month": 2, "day": 30, "error": "day is out of range for month"}
  }
}
```

Skill 应该礼貌反问用户："2026 年 2 月 30 日不存在，您想看的是 2 月 28 日还是 3 月 1 日？"

---

## 示例 5：仅渲染 prompt（不调 LLM）

```bash
python3 skills/qimen-huangli/scripts/calculate.py --year 2026 --month 4 --day 30 --matter ruzhai \
  | python3 skills/qimen-huangli/scripts/interpret.py --stdin --print-prompt
```

会打印：

```
===== system =====
你是一位精研老黄历择日术的命理大师……

===== user =====
<huangli-day>
日期：2026-04-30 周四 · 三月十四（丙午 年）
格局：黑道 · 破 日 · 白虎
…
【您问的事】入宅/搬家（ruzhai）→ 传统口径：忌
…
</huangli-day>

请按 system prompt 中【mode=day】对应的章节格式输出。
```

或走 mock：

```bash
... | python3 skills/qimen-huangli/scripts/interpret.py --stdin --mock --pretty
```

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 单日通用 | `calculate.py --year Y --month M --day D` |
| 单日 + 事由 | 加 `--matter chuxing\|qianyue\|...` |
| 找未来 N 天吉日 | 加 `--mode find-good-day --range-days N` |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| Mock 全流程 | `interpret.py --mock` |
