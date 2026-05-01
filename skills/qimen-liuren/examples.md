# 小六壬 Skill 交互示例

> 本文档展示 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → 渲染后的 user prompt（投喂给 LLM 的内容）。
>
> LLM 真实解读文本由模型实时生成，本示例不固化输出文案。

---

## 示例 1：design §2.3 教科书例子（5/1/5 → 速喜）

### 用户原话

> 用农历 5 月初 1 辰时起卦，问问我这趟出差顺不顺。

### Skill 解析

```json
{
  "month": 5,
  "day": 1,
  "hour": 5,
  "aspect": "travel",
  "question": "这趟出差顺不顺"
}
```

### CLI 调用

```bash
python3 skills/qimen-liuren/scripts/calculate.py \
  --month 5 --day 1 --hour 5 --aspect travel --question "这趟出差顺不顺" \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin
```

### calculate.py 输出（摘要）

```json
{
  "palace": {"id": 2, "name": "速喜", "jiXiong": "ji", "element": "fire"},
  "path": [{"step": 1, "from": 0, "to": 4}, {"step": 2, "from": 4, "to": 4}, {"step": 3, "from": 4, "to": 2}],
  "steps": [5, 1, 5]
}
```

### 渲染后 user prompt

```
<liuren-chart>
占问内容：这趟出差顺不顺
关注维度：travel
起卦时刻：农历五月初一辰时

【三步累加】
  第一步（月起）：从 大安 走 5 步 → 速喜
  第二步（日加）：从 速喜 走 1 步 → 速喜
  第三步（时加）：从 速喜 走 5 步 → 速喜

【落宫】速喜
  五行：fire
  吉凶：ji
  关键词：喜事临门 / 进展神速 / 阳光明朗
  此卦解读：speedy and joyful, things will move fast and bring positive news
  宜：sign contracts, propose, ask for promotion
  忌：delay, hesitation, overthink

</liuren-chart>

请按 system prompt 的五段格式输出。
```

---

## 示例 2：现在起卦（--now 自动取当下时辰）

### 用户原话

> 现在该不该回他消息？

### Skill 解析

- 时刻：默认"此刻" → 用 `--now`
- aspect：感情 → relationship
- question：现在该不该回他消息

### CLI 调用

```bash
python3 skills/qimen-liuren/scripts/calculate.py --now \
  --aspect relationship --question "现在该不该回他消息" \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin
```

### 行为说明

`--now` 会调用 tyme4py 把当前公历时间转农历月/日，并把当前小时转地支序号（1-12），然后传给核心 3 步算法。

---

## 示例 3：上午 9 点起卦（自然语言时间）

### 用户原话

> 我想用今天上午 9 点起卦，问下今天工作顺不顺。

### Skill 解析

- 上午 9 点 → 巳时 → hour=6
- 月日：用今天的农历（让 calculate.py 内部用 `--now` 然后覆盖 hour 不行；这里假设 LLM 已通过其他方式确定农历月/日，或者直接 `--now` 然后丢弃自动 hour）
- aspect：career
- 简化方案：让 calculate.py 支持 `--now-date --hour 6`（暂未实现），当前实现下 LLM 应直接给出月/日/小时三参数

```bash
python3 skills/qimen-liuren/scripts/calculate.py \
  --month 4 --day 12 --hour 6 \
  --aspect career --question "今天工作顺不顺" \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin
```

### 注意

时辰序号映射：

| 序号 | 时辰 | 公历时段 |
|---|---|---|
| 1 | 子 | 23:00–01:00 |
| 2 | 丑 | 01:00–03:00 |
| 3 | 寅 | 03:00–05:00 |
| 4 | 卯 | 05:00–07:00 |
| 5 | 辰 | 07:00–09:00 |
| 6 | 巳 | 09:00–11:00 |
| 7 | 午 | 11:00–13:00 |
| 8 | 未 | 13:00–15:00 |
| 9 | 申 | 15:00–17:00 |
| 10 | 酉 | 17:00–19:00 |
| 11 | 戌 | 19:00–21:00 |
| 12 | 亥 | 21:00–23:00 |

---

## 示例 4：避免连续相同结果（--last-id）

### 用户原话

> 刚才算了一卦是大安，这次再算一卦看看后续。

### Skill 解析

```bash
python3 skills/qimen-liuren/scripts/calculate.py --now \
  --aspect overall --question "后续走势" --last-id 0 \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin
```

`--last-id 0` 告诉算法：上次落"大安（id=0）"。如果当前 3 步累加恰好又落到大安，会自动 +1 得到留连，避免重复结果浪费占问。

---

## 示例 5：仅渲染 prompt（不调 LLM）

### 用途

调试 / 审核 / 离线评估时，想看完整投喂给 LLM 的两段 prompt。

```bash
python3 skills/qimen-liuren/scripts/calculate.py --now --aspect career --question "..." \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin --print-prompt
```

输出：

```
=== SYSTEM ===
你是一位精通【小六壬】的命理大师……
（约 60 行）

=== USER ===
<liuren-chart>
…（chart 字段填充）…
</liuren-chart>
请按 system prompt 的五段格式输出。
```

可同时配合 `--mock` 在不消费 token 的情况下走完完整流程：

```bash
python3 skills/qimen-liuren/scripts/calculate.py --now --aspect career --question "..." \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin --mock
```

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 现在起卦 | `--now` |
| 指定时刻 | `--month M --day D --hour H` |
| 避免连续相同结果 | 加 `--last-id <prev-id>` |
| 自定义关注维度 | `--aspect career\|relationship\|wealth\|health\|travel\|overall` |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| 不调 LLM 走 mock 全流程 | `interpret.py --mock` |
