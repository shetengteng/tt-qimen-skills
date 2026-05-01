---
name: qimen-huangli
description: 老黄历 Skill —— 根据公历日期计算当日黄历（宜忌、12 建星、神煞、彭祖百忌、黄道吉时、节气等），并按 9 类事由（祭祀/嫁娶/出行/签约/开市/动土/入宅/破土/通用）给出针对性建议。也支持在未来 N 天内找最适合做某事的吉日。当用户说"今天宜不宜"、"明天能不能 X"、"看下未来 7 天最适合签合同的日子"、"老黄历"、"宜忌"、"黄道吉时"、"节气"时使用。
allowed-tools: Read, Bash
---

# 老黄历 Skill

## 何时使用

- "今天宜不宜搬家 / 签合同 / 出行 / 动土"
- "明天能不能 X"
- "未来 7 天哪天最适合 X"
- "今天的黄道吉时是几点"
- "今天是什么节气 / 周几"
- 用户提"老黄历"、"宜忌"、"建星"、"神煞"

## 不适用

| 场景 | 替代 |
|---|---|
| 个人长期格局 | qimen-bazi / qimen-ziwei |
| 当下具体一事 | qimen-liuren |
| 求签问吉凶 | qimen-lingqian |
| 名字数理 | qimen-xingming |

## 工作流（4 步）

### 1. 收集信息

```
请告诉我：
1. 想看哪一天？（默认今天；自然语言"明天"/"5月20日"/"下周一"都行）
2. 看什么事由？（默认通用；可指定 9 类之一：祭祀/祈福/嫁娶/出行/签约/开市/动土/入宅/破土）
3. 是否需要"在未来 N 天里找最适合的日子"？（默认否，仅看单日）
```

### 2. 自然语言识别

| 用户语 | 解析 |
|---|---|
| "今天" / "今日" | date=today |
| "明天" / "tomorrow" | date=today + 1d |
| "5 月 20 号" | date=current_year-05-20 |
| "下周一" | date=下周一具体日期 |
| "签合同" | matter=qianyue |
| "找接下来一周最适合的日子" | mode=find-good-day, range_days=7 |
| "未来一个月内" | mode=find-good-day, range_days=30 |

日期范围：`[1901, 2099]`，超出报 `out-of-range`；`2 月 30 日` 等不存在的日期报 `invalid-input`。

### 3. 调 calculate.py

```bash
# 单日（默认）
python3 skills/qimen-huangli/scripts/calculate.py \
  --year 2026 --month 4 --day 30 --matter chuxing

# 找未来 7 天最适合签合同的日子
python3 skills/qimen-huangli/scripts/calculate.py \
  --mode find-good-day --year 2026 --month 4 --day 30 \
  --matter qianyue --range-days 7
```

输出 HuangliResult JSON：
- mode=day：完整 day 字段（宜忌/12 建星/神煞/黄道吉时/彭祖/方位/...） + matter 判定
- mode=find-good-day：候选吉日列表（按综合得分排序，TOP 7）

### 4. 调 interpret.py

```bash
python3 skills/qimen-huangli/scripts/calculate.py [args] \
  | python3 skills/qimen-huangli/scripts/interpret.py --stdin
```

LLM 按 mode 输出不同章节结构（详见 `prompts/system.md`）。

## 风险话术红线

- ❌ "今日大凶你最好别出门"等替代当事人决策的话
- ❌ "您今天动土必出事"等强烈预言
- ✅ "传统口径上属于...宜...的日子"
- ✅ "如重大决策建议综合八字 / 紫微 / 专业意见"
- ✅ 涉及婚丧动土等敏感事由必须含缓冲句

## 9 事由关键词映射

| key | 中文 | 关键词（来自共享数据） |
|---|---|---|
| jisi | 祭祀 | 祭祀、祭祖、设醮、祭海 |
| qifu | 祈福 | 祈福、还愿、酬神、谢土、开光 |
| jiaqu | 嫁娶 | 嫁娶、纳采、订盟、纳婿、合帐、结婚 |
| chuxing | 出行 | 出行、远行、上官赴任、启程 |
| qianyue | 签约/立券 | 立券、交易、签约、纳财 |
| kaishi | 开市/开业 | 开市、开业、开张、挂匾、开仓 |
| dongtu | 动土/修造 | 动土、修造、起基、兴造、筑堤、修墙 |
| ruzhai | 入宅/搬家 | 入宅、移徙、安床、安香、归宁、搬家 |
| potu | 破土/安葬 | 破土、启攒、修坟、安葬 |

事由判定：命中 recommends → "yi"；命中 avoids → "ji"；都不在 → "ping"。

## 工程不变量（packaging layer）

- **constellation** 用 12 黄道星座（金牛/双子/...），与 tt-qimen 一致；非 28 宿
- **lunarDate.year** 取自公历年的旁注（不严格按春节切分），仅当公历 1 月但农历仍在腊/冬月时减一年；与 fixtures-ttqimen 对齐

> 详见 [design/2026-04-30-11-算法库调研与准确性评估.md §12](../../design/2026-04-30-11-算法库调研与准确性评估.md)

## 多轮追问

- "看下个月这件事的最吉日" → mode=find-good-day, range=30
- "这一天的具体某个时辰适合吗" → 重渲染 system 5（黄道吉时）
- "节气 X 对今天的影响" → 用 `--question`
- "我跟今天的冲煞是冲我吗" → 引导到 qimen-bazi 联动

## 调试

- `--mock` 跳过 LLM 调用
- `--print-prompt` 仅打印 prompt 渲染结果

## 验收

- ✅ 算法对齐测试 11/11（与 fixtures-ttqimen 100% 对齐）
- ✅ 日期范围 `[1901, 2099]` 边界报错
- ✅ 不存在的日期（2 月 30）报错
- ✅ 9 事由关键词映射正确
- ✅ 黄道吉时与 tt-qimen 一致
- ✅ find-good-day 综合打分排序合理
- ⏳ LLM 解读质量由人工评审；红线措辞由 prompt 保证
