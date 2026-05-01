---
name: qimen-xingming
description: 姓名学 Skill —— 基于熊崎健翁五格剖象法，对中文姓名计算天/人/地/外/总五格 + 三才配置 + 综合评分 + 字五行，并按 81 数理给出每格吉凶等级。仅适用单/复姓 + 1-2 字名的中文姓名。当用户说"算下我的名字"、"姓名学"、"五格"、"81 数理"、"取名参考"、"我儿子叫 X 数理如何"时使用。
allowed-tools: Read, Bash
---

# 姓名学 Skill

## 何时使用

- "算下我的名字数理"
- "我儿子要取名 X，看下数理如何"
- "我跟我老公的名字哪个更吉"
- "改名前先看一下五格"
- 与 qimen-bazi 联动看喜用神是否吻合

## 不适用

| 场景 | 替代 |
|---|---|
| 英文 / 拼音名 | 不在五格剖象法适用范围（直接拒绝） |
| 看个人长期命运 | qimen-bazi / qimen-ziwei |
| 看具体一件事的吉凶 | qimen-liuren / qimen-lingqian |
| 当下选黄道吉日改名 | qimen-huangli |
| 4+ 字名 / 三字以上名 | 拒绝 |

## 工作流（4 步）

### 1. 收集信息

```
请告诉我：
1. 姓氏？（1-2 个汉字；复姓如"欧阳"、"司马"）
2. 名字？（1-2 个汉字）
3. 性别？（可选；仅影响 LLM 解读称谓）
4. 出生年？（可选；用于联动 qimen-bazi）
```

### 2. 自然语言识别 + 拒绝边界

| 用户输入 | Skill 行为 |
|---|---|
| "我叫张伟" | surname="张", givenName="伟" |
| "我儿子叫欧阳思齐" | surname="欧阳"（复姓），givenName="思齐"（双名） |
| "John Smith" | 拒绝 + 解释"姓名学仅支持中文姓名（CJK 汉字）" |
| "张三李四"（4 字） | 拒绝 + 解释"暂不支持 4+ 字名" |
| 用户输入未收录字 | 提示该字未在笔画字典中，建议反馈 |

### 3. 调 calculate.py

```bash
python3 skills/qimen-xingming/scripts/calculate.py \
  --surname 张 --given 伟

python3 skills/qimen-xingming/scripts/calculate.py \
  --surname 欧阳 --given 思齐 --gender female --birth-year 2020
```

输出 XingmingResult JSON：
- `fullName, surnameLen, givenLen, isCompoundSurname`
- `chars[]`: 每字 `{char, kangxi, simplified, element}`
- `grids.{tian,ren,di,wai,zong}.{number, entry: {level, element, summary, description}}`
- `sancai.{combo, level, levelKey, summary, tianToRen, renToDi}`
- `overallScore (0-100), overallBadge (优/良/中/差), overallBadgeKey`

### 4. 调 interpret.py

```bash
python3 skills/qimen-xingming/scripts/calculate.py [args] \
  | python3 skills/qimen-xingming/scripts/interpret.py --stdin
```

LLM 输出严格 6 段：姓名速览 / 五格分析 / 三才配置 / 整体气质 / 八字配合 / 可继续追问。

## 风险话术红线

- ❌ "您必须改名" — 任何"必"字都不允许
- ❌ "您现在的名字会带来灾难"
- ❌ "改名后您的运势会立即变好"
- ❌ 暗示孩子"出生时取错名"导致家长焦虑
- ❌ 不预测寿命 / 健康 / 财富具体数字
- ✅ "数理偏弱"、"格局偏向于内向"、"建议作为参考之一"
- ✅ "若数理偏弱，可在颜色 / 方位 / 行业等软层面调和，不一定改名"
- ✅ 永远把姓名学定位为"参考之一"

## 81 数理速读（节选）

| 数 | 等级 | 关键词 |
|---|---|---|
| 1 | 大吉 | 万事开端 · 开天辟地之数 |
| 11 | 大吉 | 旱苗逢雨 · 挽回家运 |
| 13 | 大吉 | 春日牡丹 · 名扬四海 |
| 21 | 大吉 | 月升海面 · 万人指仰 |
| 24 | 大吉 | 锦绣长堤 · 财福双美 |
| 22 | 凶 | 秋草逢霜 · 中途挫败 |
| 28 | 凶 | 浮萍不定 · 劳而无功 |
| 34 | 大凶 | 破败之灵 · 灾难重重 |

## 五格计算公式（熊崎派）

```
strokes = [康熙笔画 of 每字]

tian (天格)：
  单姓：strokes[0] + 1
  复姓：strokes[0] + strokes[1]

ren (人格，主运)：
  单姓：strokes[0] + strokes[1]
  复姓：strokes[1] + strokes[2]

di (地格)：
  单名：strokes[S] + 1   # S = 姓的长度
  双名：strokes[S] + strokes[S+1]

zong (总格)：sum(strokes)

wai (外格)：
  单姓单名：固定 = 2
  其他：zong - ren + 1

折算：number > 81 → ((number - 1) % 81) + 1
字五行：康熙笔画末位 → {1,2:木 / 3,4:火 / 5,6:土 / 7,8:金 / 9,0:水}
```

## 综合评分

```
LEVEL_SCORE: 大吉=95, 吉=82, 中吉=72, 中平=60, 凶=45, 大凶=30
GRID_WEIGHT: 人格 0.30, 总格 0.25, 地格 0.20, 外格 0.15, 天格 0.10
score = round(sum(LEVEL_SCORE[level] * GRID_WEIGHT[grid]))

档位：>=90 优 / >=75 良 / >=60 中 / 否则 差
```

## 多轮追问

- "详解人格 X 的内涵" → 用 `--question` 重渲染
- "与我八字喜用神配合" → 引导联动 qimen-bazi（先跑八字得到 favorableElements，再回来对比 sancai.combo）
- "孩子取名避哪些数" → 给 22/28/34/40 等凶/大凶数清单
- "需不需要改名" → 引导"软层面调和"（颜色/方位/行业）

## 调试

- `--pretty` 格式化输出
- `--mock` 跳过 LLM
- `--print-prompt` 仅打印 prompt

## 验收

- ✅ 算法测试 18/18（含五格四分支、三才 5 档、字五行、关系判定、边界拒绝）
- ✅ 拒绝非 CJK 输入（pinyin/英文/数字）
- ✅ 拒绝 4+ 字名
- ✅ 未收录字给友好 strokes-not-found 错误
- ✅ 笔画字典：康熙修正表 295 字 + 简化字典 20976 字
- ✅ 综合评分 5 格加权计算正确
- ⏳ LLM 解读质量由人工评审；红线措辞由 prompt 保证
