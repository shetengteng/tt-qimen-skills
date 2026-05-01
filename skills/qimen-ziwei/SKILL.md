---
name: qimen-ziwei
description: 紫微斗数 Skill —— 基于 py-iztro（与 tt-qimen 同源 iztro 算法）排出 12 宫主星 + 副星（六吉六煞 + 红鸾天喜白名单），并由 LLM 以命理大师身份给出 6 段解读。当用户说"紫微斗数"、"我的命盘"、"我的事业宫怎么样"、"夫妻宫主星是什么"、"我命主什么星"时使用。PoC 范围：12 宫 + soul/body/fiveElementsClass，本命四化/大限/流年/三方四正/论命卡片为后续版本。
allowed-tools: Read, Bash
---

# 紫微斗数 Skill

## 何时使用

- "紫微斗数算下"
- "我的命宫主星是什么"
- "我的事业宫 / 夫妻宫怎么看"
- "我命主什么星，身主什么星"
- 八字看到"五行偏倚"，紫微看到"星耀照命的具体宫位"

## 不适用

| 场景 | 替代 |
|---|---|
| 五行调候 / 喜忌神 | qimen-bazi |
| 当前最佳行动 / 此刻吉凶 | qimen-liuren |
| 改运改名 | qimen-xingming |
| 单日吉凶 | qimen-huangli |
| 求签问事 | qimen-lingqian |

## 工作流（4 步）

### 1. 收集信息

必填：
1. 出生日期（YYYY-MM-DD 或自然语言）
2. 出生时间（HH:MM 或时辰）
3. 公历还是农历？
4. 性别？（男 / 女）

选填：
- 是否闰月（仅农历）
- 出生城市（自动校正真太阳时；用户无感）

### 2. 自然语言识别

| 用户输入 | 解析 |
|---|---|
| "1990 年农历四月廿七午时" | calendar=lunar, year=1990, month=4, day=27, hour=12 |
| "1990 年闰四月初十" | isLeapMonth=true |
| "晚上 11 点 30 分" | hour=23, minute=30 → time_index=12 (晚子时) |
| "凌晨 0 点 30 分" | hour=0, minute=30 → time_index=0 (早子时) |
| 用户只说生辰，没说性别 | 必须反问 |

子时归属（极重要）：
- 00:00-00:59 → 早子时（time_index=0）
- 23:00-23:59 → 晚子时（time_index=12）

### 3. 调 calculate.py

```bash
python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar lunar --year 1990 --month 4 --day 27 \
  --hour 12 --gender male

python3 skills/qimen-ziwei/scripts/calculate.py \
  --calendar solar --year 1985 --month 9 --day 12 \
  --hour 14 --minute 30 --gender female \
  --birth-city 上海
```

输出 ZiweiResult JSON：
- `soul` 命主、`body` 身主、`fiveElementsClass` 五行局
- `palaces[12]`：每宫 `{name, heavenlyStem, earthlyBranch, majorStars[], minorStars[]}`
  - majorStars：紫微十四主星（紫微、天府、太阳、太阴等）
  - minorStars：六吉六煞 + 红鸾天喜（白名单 16 星过滤后）
- `meta`：lunar_date, chinese_date（四柱），earthlyBranchOfSoulPalace 等

### 4. 调 interpret.py

```bash
python3 skills/qimen-ziwei/scripts/calculate.py [args] \
  | python3 skills/qimen-ziwei/scripts/interpret.py --stdin
```

LLM 严格 6 段：命盘速览 / 命宫主星 / 紫微所在 / 关键宫位速读 / 整体格局 / 可继续追问。

## 风险话术红线

- ❌ "您命宫坐七杀，命中犯刀光"
- ❌ "夫妻宫化忌注定离婚"
- ❌ "六煞汇聚必有大灾"
- ❌ 不预测寿命 / 健康具体数字
- ✅ 用"宫位倾向 / 星耀气场 / 易于触发的人生主题"
- ✅ 永远把紫微定位为"性格地图 / 人生潜能图谱"
- ✅ "事在人为"作为兜底

## 算法说明（PoC 范围）

底层：py-iztro（与 tt-divination 的 iztro 同源算法）。

**白名单过滤（与 tt-qimen 一致）**：
```python
IMPORTANT_AUX_STARS = {
    "左辅", "右弼", "文昌", "文曲", "天魁", "天钺",
    "禄存", "天马", "红鸾", "天喜",
}
MALEFIC_STARS = {
    "擎羊", "陀罗", "火星", "铃星", "地空", "地劫",
}
WHITELIST = IMPORTANT_AUX_STARS | MALEFIC_STARS  # 16 个

# minorStars = (py-iztro 的 minor_stars + adjective_stars) ∩ WHITELIST
```

**fixture 对齐说明**：
- 测试 10/10 通过（与 tt-qimen 的 ziwei-cases.json 完全对齐）
- 顺序差异：tt-qimen 内部用某种排序展示，本 PoC 用 set 语义比对
- 集合内容（major / minor 哪些星在哪个宫）**完全一致**

## PoC 不覆盖（后续版本）

| 字段 | 状态 |
|---|---|
| 12 宫主辅星 | ✅ |
| soul / body / fiveElementsClass | ✅ |
| 本命四化（lu/quan/ke/ji） | ⏳ |
| 大限 12 段 | ⏳ |
| 流年 10 段 + 流年四化 | ⏳ |
| 三方四正分析 | ⏳ |
| palaceMajorReadings 论命卡片 | ⏳ |
| minorStarReadings 副星分析 | ⏳ |

LLM 解读时，对未提供的字段（如大限、流年），引导用户后续追问"等紫微完整版上线再看"。

## 多轮追问

- "详解我命宫主星 X" → `interpret.py --question "详解 X 主星"`
- "我事业宫怎么看" → 重渲染时强调官禄宫
- "我跟我老婆/老公的合盘" → 引导跑两个独立 ZiweiResult，由 LLM 对比

## 调试

- `--pretty` 格式化
- `--mock` Mock LLM
- `--print-prompt` 仅打印 prompt

## 验收

- ✅ 与 tt-qimen fixture 对齐 10/10（含闰月、晚子时、历史年份）
- ✅ 真太阳时校正不丢精度（紫微对时辰极敏感，校正后跨时辰边界正常）
- ✅ 子时早晚区分（early=0 / late=12）
- ✅ 白名单过滤：minorStars 仅含 16 个白名单星
- ⏳ 本命四化 / 大限 / 流年 → 后续版本
- ⏳ LLM 解读质量由人工评审；红线措辞由 prompt 保证
