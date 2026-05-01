# 观音灵签 Skill 交互示例

> 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → 渲染后摘要。

---

## 示例 1：标准抽签（婚姻方向）

### 用户原话

> 求个签，我跟现任谈了 3 年，他还没主动求婚，我该不该自己提？

### Skill 解析

```json
{
  "question": "和现任谈 3 年是否该主动求婚",
  "topic": "marriage"
}
```

### CLI

```bash
python3 skills/qimen-lingqian/scripts/calculate.py \
  --question "和现任谈 3 年是否该主动求婚" --topic marriage \
  | python3 skills/qimen-lingqian/scripts/interpret.py --stdin
```

LLM 输出按 system prompt 6 段：签号速览 / 签诗原文 / 解曰 / 针对您的事 / 典故启示 / 可继续追问。

---

## 示例 2：用户说"求个签"但没提问题

### 用户原话

> 我想求个签。

### Skill 行为

**不要直接抽签**。反问：

> 灵签需要您先有心中所问。请告诉我您今天想问的事，比如"和某人的感情如何"、"这个 offer 接不接"、"今年搬不搬家"，越具体越准。

收到具体问题后再走示例 1 的流程。

---

## 示例 3：避开上次抽到的签

### 用户原话

> 我刚才抽到第 49 签，再抽一卦看看更细的。

### Skill 解析

虽然这个用法**不被强烈推荐**（频繁求签违背传统），但确实可以支持：

```bash
python3 skills/qimen-lingqian/scripts/calculate.py \
  --question "更细的指引" --topic marriage --last-id 49 \
  | python3 skills/qimen-lingqian/scripts/interpret.py --stdin
```

`--last-id 49` 会使本次抽签从 99 签的池子里抽（避开 49）。

> **更建议的做法**：用同一签换 topic 看（只重新渲染 prompt，不抽新签）。

---

## 示例 4：换 topic 重渲染（不抽新签）

### 用户原话

> 这首签换"事业"方向再看一下。

### Skill 行为

```bash
# 重新渲染 user prompt，复用同一签
python3 skills/qimen-lingqian/scripts/interpret.py \
  --chart-file /tmp/last-result.json --question "事业方向" \
  --print-prompt
```

实际上 LLM 知道 `topic` 字段，可以基于同一 chart 给出不同方向的解读。Skill 内部应该缓存上一次 `LingqianResult`。

---

## 示例 5：可重现抽签（CI / 测试用）

```bash
python3 skills/qimen-lingqian/scripts/calculate.py \
  --question "测试" --seed 42 --pretty
```

每次都返回相同的签（id=82, "火烧葫芦谷"）。

或走 mock 模式跳过 LLM：

```bash
python3 skills/qimen-lingqian/scripts/calculate.py --question "x" --seed 1 \
  | python3 skills/qimen-lingqian/scripts/interpret.py --stdin --mock --pretty
```

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 标准抽签 | `--question "..." --topic <topic>` |
| 避开上次签 | 加 `--last-id N` |
| 可重现 | 加 `--seed N` |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| Mock 全流程 | `interpret.py --mock` |
| 7 个 topic | overall, family, marriage, career, wealth, travel, health |
