# 八字 Skill 交互示例

> 本文档展示 5 个常见交互场景，每个含：用户原话 → Skill 内部解析 → calculate.py 调用 → interpret.py 渲染后的 user prompt 预览。
>
> 真实运行时 LLM 的解读输出（`output` 字段）由模型实时生成，本示例不固化具体文案。

---

## 示例 1：标准农历 + 出生地

### 用户原话

> 帮我看个八字，我是 1990 年农历四月廿七午时出生的男生，出生在北京。

### Skill 解析

```json
{
  "calendar": "lunar",
  "year": 1990,
  "month": 4,
  "day": 27,
  "hour": 12,
  "minute": 0,
  "gender": "male",
  "birthplace": "北京"
}
```

### CLI 调用

```bash
python3 skills/qimen-bazi/scripts/calculate.py \
  --calendar lunar --year 1990 --month 4 --day 27 \
  --hour 12 --minute 0 --gender male --birthplace 北京 \
  | python3 skills/qimen-bazi/scripts/interpret.py --stdin
```

### 渲染后 user prompt（投喂给 LLM）

```
<bazi-chart>
出生（公历）：1990年5月21日 午时 （农历庚午年四月廿七）
性别：乾造
出生地：北京（已应用真太阳时校正）

【四柱】
  年柱：庚午（金·火相，纳音路旁土）
  月柱：辛巳（金·火相，纳音白蜡金）
  日柱：丙戌(火·土相，纳音屋上土）
  时柱：甲午（木·火相，纳音沙中金）

【日主】丙 阳火（日主极旺，自坐火局）
【格局】建禄格（月令本气十神：比肩）
【五行势力】木 1 / 火 4.8 / 土 1.2 / 金 2.4 / 水 0
【旺衰】极旺
【喜用神】水、土
【忌神】火、木

【起运】5 岁 3 个月起运
【大运 10 步】
    6–15 岁（1995–2004）壬午  七杀 · 劫财
   16–25 岁（2005–2014）癸未  正官 · 伤官
   26–35 岁（2015–2024）甲申  偏印 · 偏财
   36–45 岁（2025–2034）乙酉  正印 · 正财
   46–55 岁（2035–2044）丙戌  比肩 · 食神
   56–65 岁（2045–2054）丁亥  劫财 · 七杀
   66–75 岁（2055–2064）戊子  食神 · 正官
   76–85 岁（2065–2074）己丑  伤官 · 伤官
   86–95 岁（2075–2084）庚寅  偏财 · 偏印
   96–105岁（2085–2094）辛卯  正财 · 正印
</bazi-chart>
```

---

## 示例 2：公历 + 真太阳时极端经度

### 用户原话

> 1990 年 5 月 20 日下午 6 点出生，女生，老家在乌鲁木齐。

### Skill 解析

```json
{
  "calendar": "solar",
  "year": 1990,
  "month": 5,
  "day": 20,
  "hour": 18,
  "minute": 0,
  "gender": "female",
  "birthplace": "乌鲁木齐"
}
```

### 关键点

- 乌鲁木齐 87.62°E，与北京时间标准子午线 120°E 相差 32.38°
- 经度修正 ≈ -129.5 分钟 + 当日 EOT(140) ≈ +3.6 分钟 = **真太阳时 ≈ 时钟时间 - 2 小时 6 分**
- 时钟 18:00 → 真太阳时 ~15:54 → **申时**（15:00–17:00）→ 时柱 `甲申`
- 如果**不**做真太阳时校正，时钟 18:00 → 酉时（17:00–19:00）→ 时柱会算成 `乙酉`

这就是为什么"出生城市"是必要选项 —— 跨经度时柱会差一格。

### Skill 内部展示给用户的脚注

> 已按乌鲁木齐当地真实日影时间精算时柱（时钟 18:00 ≈ 当地真太阳时 15:54）。

---

## 示例 3：立春换年 + 晚子时

### 用户原话

> 2024 年 2 月 4 日深夜 11:30 出生的男生，广州。

### Skill 解析

```json
{
  "calendar": "solar",
  "year": 2024,
  "month": 2,
  "day": 4,
  "hour": 23,
  "minute": 30,
  "gender": "male",
  "birthplace": "广州"
}
```

### 关键点

- 2024 立春在 2 月 4 日 16:27 —— 这天 16:27 之后才进入"甲辰年"
- 23:30 已过立春 → **年柱 = 甲辰**（不是癸卯）
- 23:30 是晚子时，按 tt-qimen / tyme4ts 规则归当天的"子时" → 日柱仍是当天
- 命主：**甲辰 / 丙寅 / 戊戌 / 癸亥**（建禄格七杀格视具体计算）

这个 case 是 tyme4py 与 tt-qimen 的关键边界对齐 —— 包装层选择了"晚子时归当天"派别（与 Bazi 主流一致）。

---

## 示例 4：用户问具体问题 → 多轮追问

### 第一轮：基础解读

```
用户：帮我看下八字，1985 年 7 月 15 日上午 10:00 男的。
Skill: 出生地告诉我吗？
用户: 不用了。
Skill: [calc + interpret，输出 600-900 字基础解读]
```

### 第二轮：用户追问

```
用户：今年事业怎么样？
```

### Skill 处理

把基础排好的 BaziChart JSON 缓存起来，加 `--question` 重调 interpret：

```bash
python3 skills/qimen-bazi/scripts/interpret.py \
  --chart-file /tmp/chart-1985.json \
  --question "今年（2026 丙午）事业方向如何"
```

interpret.py 渲染时会在 user prompt 末尾追加：

```
用户提问：今年（2026 丙午）事业方向如何
```

LLM 会先简要重申命格，再针对当年大运 + 流年深入回答。

---

## 示例 5：Mock 模式（开发调试）

### 用途

无需真实 LLM key 时，验证 prompt 渲染：

```bash
python3 skills/qimen-bazi/scripts/calculate.py --calendar solar \
  --year 2000 --month 1 --day 1 --hour 0 --minute 0 --gender male \
  | python3 skills/qimen-bazi/scripts/interpret.py --stdin --mock --pretty
```

输出会包含：

```json
{
  "system": "# 八字解读 — System Prompt\n\n你是一位深耕传统子平命理的「命理大师」...",
  "user": "<bazi-chart>\n出生（公历）：2000年1月1日 子时 ...",
  "output": "## [MOCK 解读]\n\n（这是 --mock 模式的占位输出...）",
  "provider": "mock",
  "model": "mock-1.0"
}
```

便于：
- 验证 prompt 字符串格式
- 验证占位符全部填充
- 验证管道 calculate→interpret 是否衔接

### 仅打印 prompt（不调 LLM）

```bash
python3 skills/qimen-bazi/scripts/interpret.py \
  --chart-file /tmp/chart.json --print-prompt
```

直接 stdout 打印 system + user 两段 markdown，方便与命理朋友 review prompt 设计。
