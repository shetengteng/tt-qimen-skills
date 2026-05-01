---
name: qimen-chenggu
description: 称骨论命 Skill —— 基于袁天罡《称骨歌》，用四柱（年/月/日/时）分别赋予骨重，求和后查 51 首歌诀之一，得到一首四句诗 + 富贵等级（top/high/middle/low/bottom）。当用户说"称骨"、"称两"、"几两命"、"袁天罡"、"想看古诗版本的命理"、"短一点的命格速读"时使用。
allowed-tools: Read, Bash
---

# 称骨论命 Skill

## 何时使用

- "我几两命？"
- "用称骨歌看下我命格底色"
- "袁天罡那个 ××× 两 ××× 钱怎么解"
- 用户喜欢传统文化/古诗，想要叙事感强的速读
- 八字 / 紫微看得太累，想换个体感视角

## 不适用

| 场景 | 替代 |
|---|---|
| 详细五行 / 大运 / 流年 | qimen-bazi |
| 12 宫格细节 | qimen-ziwei |
| 当下吉凶 / 决策 | qimen-liuren |
| 单日宜忌 | qimen-huangli |

## 工作流（4 步）

### 1. 收集信息

```
请告诉我：
1. 你的出生年月日？（公历或农历都行）
2. 出生时辰？（HH:MM 或子/丑/寅/卯…）
3. 性别？（男 / 女 — 仅影响"乾造/坤造"称谓）
4. 出生城市？（可选；用于真太阳时校正，与八字保持口径一致）
```

> ⚠️ **称骨对时辰极敏感**（影响 0.5-1.6 两），不要跳过。

### 2. 自然语言解析

| 用户语 | 解析 |
|---|---|
| "1990 年 5 月 20 日午时" | calendar=solar, year=1990, month=5, day=20, hour=12 |
| "庚午年农历四月廿七子时" | 用户用干支提供年；calendar=lunar, year=1990, month=4, day=27, hour=0 |
| "1985 年某天，没说时辰" | 反问"具体几点出生？时辰对骨重有 0.5-1.6 两的影响" |

子时跨日（23:00 / 0:00）和节气交接日按 tyme4py 与八字保持一致，**不需要再问用户**。

### 3. 调 calculate.py

```bash
python3 skills/qimen-chenggu/scripts/calculate.py \
  --calendar lunar --year 1990 --month 4 --day 27 \
  --hour 12 --minute 0 --gender male
```

输出 ChengguResult JSON 关键字段：
- `totalWeight`: 3.5（数值）
- `displayWeight`: "三两五钱"
- `breakdown.{year/month/day/hour}.{label, weight}`: 四柱拆分
- `poem.{weight, weightNumber, level, poem[4 句], description}`: 命中的歌诀

### 4. 调 interpret.py

```bash
python3 skills/qimen-chenggu/scripts/calculate.py [args] \
  | python3 skills/qimen-chenggu/scripts/interpret.py --stdin
```

LLM 输出严格 5 段：骨重速览 / 歌诀原文 / 白话解读 / 节奏看点 / 可继续追问。

## 风险话术红线

- ❌ "您骨重二两二钱，命不长" — 禁用基于骨重直接定性命运短长
- ❌ "下下命不会翻身" — 剥夺希望
- ❌ 用骨重数字替代严肃命理（八字 / 紫微）
- ✅ "古韵命格写照"、"重在欣赏文学性 + 整体气质"
- ✅ bottom 级（≤3 两）必须加缓冲句"古时口径，今日不可定论；建议结合八字综合看"
- ✅ top 级（≥6 两）必须加"福分须惜，仁厚自养"

## 等级映射（语调参考）

| level | 中文 | 关键词 |
|---|---|---|
| top | 上等命（约 6-7 两） | 厚、显、贵 |
| high | 中上等命（约 5-6 两） | 进、达、稳 |
| middle | 中等命（约 4-5 两） | 平、立、积 |
| low | 中下等命（约 3-4 两） | 蓄、忍、晚 |
| bottom | 下下命（约 2-3 两） | 慎、综合 |

## 多轮追问

第一次解读完，用户常追问：
- "这首歌诀逐句详解" → 用 `--question` 重调
- "与八字 / 紫微对比" → 同上
- "x 级在古时是什么定位" → 同上
- "我父辈 / 子女若想称一下骨需要哪些信息" → 重启 Skill 流程

## 调试

- `--mock` 跳过 LLM 调用
- `--print-prompt` 仅打印 system + user 渲染后的两段内容

## 验收

- ✅ 算法对齐测试 12/12（与 fixtures-ttqimen 100% 对齐）
- ✅ 子时跨日（23/0）正确归入子时
- ✅ 节气交接日年柱与八字一致（tyme4py 立春切换）
- ✅ 51 首歌诀全覆盖（2.1, 2.2, ..., 7.1）
- ⏳ LLM 解读质量由人工评审；红线措辞由 prompt 保证
