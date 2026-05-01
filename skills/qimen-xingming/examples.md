# 姓名学 Skill 交互示例

> 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → 渲染后摘要。

---

## 示例 1：单姓单名（design §6 教科书 case）

### 用户原话

> 算下我名字，张伟。

### Skill 解析

```json
{ "surname": "张", "givenName": "伟" }
```

### CLI

```bash
python3 skills/qimen-xingming/scripts/calculate.py --surname 张 --given 伟 \
  | python3 skills/qimen-xingming/scripts/interpret.py --stdin
```

### calculate.py 输出（摘要）

```json
{
  "fullName": "张伟",
  "chars": [
    {"char": "张", "kangxi": 11, "simplified": 7, "element": "木"},
    {"char": "伟", "kangxi": 11, "simplified": 6, "element": "木"}
  ],
  "grids": {
    "tian": {"number": 12, "entry": {"level": "凶", "element": "木"}},
    "ren":  {"number": 22, "entry": {"level": "凶", "element": "木"}},
    "di":   {"number": 12, "entry": {"level": "凶", "element": "木"}},
    "wai":  {"number": 2,  "entry": {"level": "凶", "element": "木"}},
    "zong": {"number": 22, "entry": {"level": "凶", "element": "木"}}
  },
  "sancai": {"combo": ["木", "木", "木"], "level": "大吉", "summary": "三才相生 · 基业稳固"},
  "overallScore": 45,
  "overallBadge": "差"
}
```

> 注意：5 格全凶 → 综合评分 45 差；但三才（木-木-木 同行）反而是大吉。
> LLM 解读时需要平衡这两个看似矛盾的信号，给出"个性强但根基弱"的整体判断。

---

## 示例 2：复姓双名

### 用户原话

> 我儿子叫欧阳思齐，看下数理。

### Skill 解析

```json
{ "surname": "欧阳", "givenName": "思齐" }
```

### CLI

```bash
python3 skills/qimen-xingming/scripts/calculate.py \
  --surname 欧阳 --given 思齐 --gender female --birth-year 2020 \
  | python3 skills/qimen-xingming/scripts/interpret.py --stdin
```

### 输出（摘要）

- `chars`: 欧(8/8/金) 阳(17/6/金) 思(9/9/水) 齐(14/6/火)
- `grids`: 天 25(吉) / 人 26(凶) / 地 23(大吉) / 外 23(大吉) / 总 48(大吉)
- `sancai`: 土-土-火 中吉
- `overallScore`: 79 良

---

## 示例 3：拒绝非中文输入

### 用户原话

> 算下 John Smith 这个名字。

### Skill 行为

不调 calculate.py，直接拒绝并解释：

> 姓名学（五格剖象法）仅适用于中文姓名（CJK 汉字）。对于英文 / 拼音名，
> 没有等价的笔画体系。建议您：
> - 如果是华人请提供中文本名（哪怕是户口本上）
> - 如果只有英文名想看个体气质，建议跑 qimen-bazi（八字）—— 它基于出生时间，与名字无关

### CLI（如果强制调）

```bash
python3 skills/qimen-xingming/scripts/calculate.py --surname John --given Smith
```

会返回：

```json
{"error": {"module": "xingming", "code": "invalid-input",
           "message": "姓氏须为中文（CJK 汉字）",
           "details": {"field": "surname", "reason": "non-cjk", "raw": "John"}}}
```

---

## 示例 4：拒绝超长名

### 用户原话

> 我朋友姓欧阳，叫修远兮，三个字的名。

### Skill 行为

拒绝 + 解释：

> 五格剖象法的传统口径仅支持 1-2 字名。您朋友的名字"修远兮"是 3 字，
> 暂不支持。可以只取前 2 字"修远"作为参考，或建议跑 qimen-bazi（八字）看整体格局。

---

## 示例 5：未收录字

### 用户原话

> 我女儿叫王𬱖（注：𬱖 是个生僻字）。

### Skill 行为

调用 calculate.py 时会抛 `strokes-not-found` 错误：

```json
{
  "error": {
    "module": "xingming",
    "code": "strokes-not-found",
    "message": "未收录字：𬱖",
    "details": {"char": "𬱖"}
  }
}
```

LLM 反问：

> "𬱖" 这个字暂未在我们的笔画字典里（康熙修正表 295 字 + 简化字典 20976 字）。
> 如果您方便的话，请告诉我这个字的康熙笔画数，或者用同音字替代再算一遍参考。

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 单姓单名 | `--surname 张 --given 伟` |
| 复姓双名 | `--surname 欧阳 --given 思齐` |
| 联动八字 | 加 `--gender male/female --birth-year 1990` |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| Mock 全流程 | `interpret.py --mock` |
| 输入支持范围 | 1-2 字 CJK 姓 + 1-2 字 CJK 名 |
