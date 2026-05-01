# 紫微斗数 Skill 交互示例

> 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → calculate.py 输出节选 → 渲染 prompt 摘要。

---

## 示例 1：单姓命盘（农历午时）

### 用户原话

> 我 1990 年农历四月廿七午时出生，男的，紫微算下。

### Skill 解析

```json
{
  "calendar": "lunar",
  "year": 1990,
  "month": 4,
  "day": 27,
  "hour": 12,
  "minute": 0,
  "gender": "male"
}
```

### CLI

```bash
python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar lunar --year 1990 --month 4 --day 27 --hour 12 --gender male \
  | python3 skills/qimen-ziwei/scripts/interpret.py --stdin
```

### calculate.py 输出（摘要）

```json
{
  "soul": "巨门",
  "body": "火星",
  "fiveElementsClass": "土五局",
  "palaces": [
    {"name": "田宅", "heavenlyStem": "戊", "earthlyBranch": "寅", "majorStars": ["贪狼"], "minorStars": []},
    {"name": "命宫", "heavenlyStem": "丁", "earthlyBranch": "亥", "majorStars": ["天同"], "minorStars": []},
    {"name": "紫微所在=仆役", "majorStars": ["紫微", "天相"], "minorStars": ["文昌"]}
  ]
}
```

> 命宫坐天同（益寿之星，性格温和），紫微在仆役（朋友/下属宫，主"得人助"）—— LLM 据此展开六段。

---

## 示例 2：公历下午 + 真太阳时校正

### 用户原话

> 我老婆 1985 年 9 月 12 日下午 2 点半生在上海，紫微看下。

### Skill 解析

```json
{
  "calendar": "solar",
  "year": 1985,
  "month": 9,
  "day": 12,
  "hour": 14,
  "minute": 30,
  "gender": "female",
  "birthCity": "上海"
}
```

### CLI

```bash
python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar solar --year 1985 --month 9 --day 12 \
  --hour 14 --minute 30 --gender female \
  --birth-city 上海
```

`meta.trueSolarOffsetMinutes` 会出现非 0 值（上海经度 121.47 比北京时间 120 经度多约 +6 分钟），
但 14:30 + 6min = 14:36 仍在未时（13:00-14:59）—— 不跨时辰，命宫位置不变。

---

## 示例 3：早子时 vs 晚子时 边界

### 用户原话 A

> 1990 年 1 月 1 日凌晨 0 点 30 分。

→ time_index = 0（早子时），属于当日

### 用户原话 B

> 1990 年 1 月 1 日晚上 11 点 30 分。

→ time_index = 12（晚子时），属于当日

### Skill 行为

如果用户只说"晚上 11 点"，Skill 必须反问：
> 这是晚上 11 点（晚子时，今日）还是凌晨（早子时，明日）？两种情况命宫位置不同。

### CLI

```bash
python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar solar --year 1990 --month 1 --day 1 \
  --hour 23 --minute 30 --gender male
```

输出会显示 time_index 决定的命宫地支。

---

## 示例 4：闰月

### 用户原话

> 我儿子 2020 年闰四月初一申时生，男的。

### Skill 解析

```json
{
  "calendar": "lunar",
  "year": 2020,
  "month": 4,
  "day": 15,
  "hour": 16,
  "gender": "male",
  "isLeapMonth": true
}
```

### Skill 行为

py-iztro 的 `fix_leap=True` 默认行为：
- 闰月前半月算上月
- 闰月后半月算下月

如果用户说"闰四月初一"，归到农历四月；"闰四月廿"则归到五月。
我们的 fixture 中 ziwei-003 是 `2020-4-15 16:00` 男 → 测试通过。

### CLI

```bash
python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar lunar --year 2020 --month 4 --day 15 \
  --hour 16 --gender male --leap-month
```

---

## 示例 5：缺性别 → 反问

### 用户原话

> 1992 年农历六月初十巳时。

### Skill 行为

不调 calculate.py，反问：

> 性别？紫微的命主 / 身主与大限走向都是性别敏感的，男女命盘不同，
> 必须明确告诉我才能起盘。

### 后续

用户回答"女" → 调 calculate.py:

```bash
python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar lunar --year 1992 --month 6 --day 10 \
  --hour 10 --gender female
```

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 农历日期 | `--calendar lunar --year YYYY --month M --day D --hour H --gender G` |
| 公历日期 | `--calendar solar ...` |
| 农历闰月 | 加 `--leap-month` |
| 真太阳时校正 | 加 `--birth-city 上海` 或 `--longitude 121.47` |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| Mock 全流程 | `interpret.py --mock` |
| 子时早 | `--hour 0`（time_index=0 早子时） |
| 子时晚 | `--hour 23`（time_index=12 晚子时） |
