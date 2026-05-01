# 称骨论命 Skill 交互示例

> 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → calculate.py 输出摘要 → 渲染后的 user prompt。
>
> LLM 真实解读由模型实时生成，本示例不固化输出文案。

---

## 示例 1：标准农历命例（design §6 教科书 case）

### 用户原话

> 算下我的称骨，我是 1990 年农历四月廿七午时出生的男生。

### Skill 解析

```json
{
  "calendar": "lunar",
  "year": 1990, "month": 4, "day": 27,
  "hour": 12, "minute": 0,
  "gender": "male"
}
```

### CLI

```bash
python3 skills/qimen-chenggu/scripts/calculate.py \
  --calendar lunar --year 1990 --month 4 --day 27 \
  --hour 12 --minute 0 --gender male \
  | python3 skills/qimen-chenggu/scripts/interpret.py --stdin
```

### calculate.py 输出（摘要）

```json
{
  "totalWeight": 3.5,
  "displayWeight": "三两五钱",
  "breakdown": {
    "year":  {"label": "庚午年", "weight": 0.9},
    "month": {"label": "四月生", "weight": 0.9},
    "day":   {"label": "廿七日", "weight": 0.7},
    "hour":  {"label": "午时生", "weight": 1.0}
  },
  "poem": {
    "weight": "三两五钱",
    "level": "low",
    "poem": ["生平福量不周全", "祖业根基觉少传",
             "营事生涯宜守旧", "时来衣食胜从前"]
  }
}
```

---

## 示例 2：公历 + 出生城市（真太阳时校正）

### 用户原话

> 公历 1985 年 9 月 12 日下午 2 点 30 分出生的女生，出生在西安。

### Skill 解析

```json
{
  "calendar": "solar",
  "year": 1985, "month": 9, "day": 12,
  "hour": 14, "minute": 30,
  "gender": "female",
  "birthplace": "西安"
}
```

### CLI

```bash
python3 skills/qimen-chenggu/scripts/calculate.py \
  --calendar solar --year 1985 --month 9 --day 12 \
  --hour 14 --minute 30 --gender female --birthplace 西安 \
  | python3 skills/qimen-chenggu/scripts/interpret.py --stdin
```

> Skill 内部会按 CITY_LONGITUDE 查到西安的经度，自动做真太阳时校正。

---

## 示例 3：闰月（lunar 4-bis）

### 用户原话

> 1976 年 8 月 12 日辰时（农历），男生。

### Skill 解析

闰八月年份 → tyme4py 内部自动判定是闰月还是主月份；这里用户给的就是主八月。

```bash
python3 skills/qimen-chenggu/scripts/calculate.py \
  --calendar lunar --year 1976 --month 8 --day 12 \
  --hour 8 --minute 15 --gender male
```

闰月按主月份骨重查表（不额外加权）。

---

## 示例 4：子时跨日

### 用户原话

> 我是 2000 年 6 月 15 日晚上 11 点 30 分出生的。
> 然后另一个人是 2000 年 6 月 16 日凌晨 0 点 30 分出生的。

### Skill 解析

两人都属"子时" → hour=23 与 hour=0 都归入 hour_index=0。但**日柱不同**：

| 出生 | hour 入参 | 日柱 |
|---|---|---|
| 2000-06-15 23:30 | 23 | 2000-06-15 当天的日柱 |
| 2000-06-16 00:30 | 0 | 2000-06-16 当天的日柱 |

> 与八字保持口径一致（tyme4py 标准行为）。

---

## 示例 5：仅渲染 prompt（不调 LLM）

```bash
python3 skills/qimen-chenggu/scripts/calculate.py \
  --calendar solar --year 2024 --month 1 --day 15 --hour 10 --minute 0 --gender female \
  | python3 skills/qimen-chenggu/scripts/interpret.py --stdin --print-prompt
```

```
===== system =====
你是一位精研袁天罡《称骨歌》的命理大师……
（约 50 行）

===== user =====
<chenggu-result>
出生（公历）：2024年1月15日 10:00（农历…）
…
【骨重】
  年柱：…
  …
【歌诀】
  ……
</chenggu-result>
请按 system prompt 的五段格式输出。
```

或走 mock provider 完整跑一遍（不消费 token）：

```bash
... | python3 skills/qimen-chenggu/scripts/interpret.py --stdin --mock --pretty
```

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 公历 + 出生城市 | `--calendar solar --birthplace 北京` |
| 农历 + 闰月 | `--calendar lunar`（tyme4py 自动判定） |
| 自定义经度 | `--longitude 116.4`（优先级高于 birthplace） |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| Mock 全流程 | `interpret.py --mock` |
