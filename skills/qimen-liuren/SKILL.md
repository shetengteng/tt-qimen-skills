---
name: qimen-liuren
description: 小六壬 Skill —— 基于占问当下的农历月、日、时辰三步累加得位 6 宫之一（大安、留连、速喜、赤口、小吉、空亡），针对具体一件事给出此刻能量倾向。当用户说"现在能不能X"、"今天该不该X"、"算下当下"、"掐指一算"、"小六壬"、"问个事"时使用。
allowed-tools: Read, Bash
---

# 小六壬 Skill

## 何时使用

- "我现在该不该签合同 / 接 offer / 表白 / 出门"
- "今天能不能 X"（需要具体到一件事）
- "他什么时候回我消息"（等待事）
- "掐指一算"、"看看现在的能量"
- 用户提小六壬、六壬、六宫、大安、留连等关键词

## 不适用

| 场景 | 替代 |
|---|---|
| "我命格底色 / 五行偏向" | qimen-bazi |
| "今天整体黄道吉日" | qimen-huangli |
| "想抽个签看吉凶等级" | qimen-lingqian |

## 工作流（4 步）

### 1. 收集占问内容

```
请告诉我：
1. 你想问什么事？（自由文本，越具体越好）
2. 这件事属于哪类？（事业 / 感情 / 财富 / 健康 / 出行 / 总体 — 默认"总体"）
3. 用什么时刻起卦？（默认"此刻"，也可以指定农历月/日/时辰）
```

### 2. 确定起卦时刻

- 用户说"现在 / 此刻 / 今天 / 当下" → calculate.py `--now` 自动取当前农历月/日/时辰
- 用户说"用 X 月 Y 日 Z 时辰起卦" → 直接传 `--month X --day Y --hour Z`（hour 是序号 1-12）
- 子时跨日：23:00–01:00 都归 hour=1（与 tt-qimen 一致）

**自然语言识别**：

| 用户语 | 处理 |
|---|---|
| "凌晨"、"半夜" | 反问具体小时 |
| "上午 9 点" | clock 9 → 巳时（hour=6） |
| "下午 3 点" | clock 15 → 申时（hour=9） |
| "晚上 11 点" | clock 23 → 子时（hour=1） |

### 3. 调 calculate.py

```bash
python3 skills/qimen-liuren/scripts/calculate.py --now \
  --aspect career --question "现在该不该签合同"
```

输出 LiurenResult JSON：
- `palace.name` / `palace.tag` / `palace.element`：落宫
- `palace.jiXiong`：ji / xiong / neutral
- `palace.readings[aspect]`：该维度的预设解读
- `palace.suitable` / `palace.avoid`：宜忌列表
- `path`：三步落点（用于解读"路径走向"）
- `steps`：三个步数
- `aspect` / `question` / `lunarDateLabel` / `hourBranchLabel`：上下文

### 4. 调 interpret.py 让 LLM 解读

```bash
python3 skills/qimen-liuren/scripts/calculate.py --now --aspect career --question "..." \
  | python3 skills/qimen-liuren/scripts/interpret.py --stdin
```

输出五段：落宫速览 / 三步路径 / 针对你的事 / 宜与忌 / 可继续追问。

## 风险话术红线

- ❌ 绝不用"必赢必输"、"必发财"、"必离婚"
- ❌ 不预测具体金额、是否得病、是否离婚
- ✅ 用"此刻能量倾向"、"宜稍候"、"宜避正面冲突"
- 当用户问长期话题（命格、十年大运），礼貌引导到 qimen-bazi

## 多轮追问

第一次解读完，用户常追问：
- "这件事什么时候会有结果" → 用 `--question` 重调，引导解读时再次锚定
- "我应该现在做什么具体动作" → 同上
- "落宫【X】的能量怎么深入理解" → 同上
- "同样的事，过几个时辰再问会不会更好" → 提示 `--last-id` 避免连续相同

## 调试

- `--mock` 跳过 LLM 调用
- `--print-prompt` 仅打印 system + user 两段渲染后的内容

## 验收

- ✅ 算法测试 17/17（含 research/case-inputs 全量）
- ✅ design §2.3 例子（5/1/5 → 速喜）通过
- ✅ 子时跨日（23:00 → hour=1）正确
- ⏳ LLM 解读质量由人工评审
