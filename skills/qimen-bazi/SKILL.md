---
name: qimen-bazi
description: 八字命理 Skill —— 根据用户的出生年月日时分 + 性别（可选出生城市），先用 tyme4py 算法精确排盘（四柱、十神、五行权重、大运、喜忌神），再由命理大师 role 的 LLM 进行 600–900 字的解读。当用户提到八字、生辰八字、命盘、四柱、子平命理、看命格、推大运、问喜用神时使用。
allowed-tools: Read, Bash
---

# 八字 Skill

## 何时使用

当用户：
- 直接说"看八字 / 算八字 / 排个生辰八字"
- 给出一段含**生日 + 出生时间 + 性别**的自然语言（如"我是 1990 年 5 月 20 日中午出生的男生"）
- 问"我命格底色 / 五行偏向 / 这十年大运 / 我喜用神是什么"

**不**用于：
- "今天能不能做某事"（→ 老黄历 / 小六壬）
- "改个名字" （→ 姓名学）
- "我做的梦"（→ 周公解梦）

## 工作流（4 步）

### 1. 收集生辰

按这个顺序问，**所有信息一次问完，不分批挤牙膏**：

```
请告诉我以下信息：
1. 出生日期（公历或农历，告诉我哪种历法；写"1990 年 5 月 20 日"也可以）
2. 出生时间（具体到小时即可，"中午"、"凌晨"我会反问）
3. 性别（男 / 女）
4. 出生城市（可选；提供后会让排盘时柱更精准）
```

### 2. 解析为入参

把用户回答归一化为下述 JSON：

```json
{
  "calendar": "solar | lunar",
  "year": 1990,
  "month": 5,
  "day": 20,
  "hour": 12,
  "minute": 0,
  "gender": "male | female",
  "birthplace": "北京"
}
```

**自然语言识别表**（不必穷举，按需澄清）：

| 用户语 | 处理 |
|---|---|
| "凌晨"、"深夜"、"半夜" | 反问具体小时 |
| "中午"、"正午" | 默认 12:00（但反问一句"是 12:00 整还是 11:00–13:00 的午时中点？"） |
| "晚上 11 点" | 反问"算今天的晚子时还是明天的早子时？"（默认按时钟时间，hour=23） |
| "甲子年"、"庚午年" | 反问对应公历年（如 1924/1984/2044？） |
| 历法不明 | 必须澄清，**不能猜** |

**关于出生城市**：直接问"你出生在哪个城市？"，**不要**说"是否启用真太阳时校正"——这是专业概念，用户不懂。
- 用户回答了城市 → calculate.py 内部按 `city_longitude.get_city_longitude` 查表得经度，自动做真太阳时校正
- 用户跳过了 → 按时钟时间排盘
- 城市不在 35 个常见表内 → 友好提示一次"暂不支持自动校正，本次按时钟时间排盘"，不阻断

### 3. 调 calculate.py 拿 BaziChart

```bash
python3 skills/qimen-bazi/scripts/calculate.py --json '<JSON>'
# 或
echo '<JSON>' | python3 skills/qimen-bazi/scripts/calculate.py --stdin
```

输出 JSON 含：
- `meta`：人类可读时间（"1990年5月21日 午时"、"农历庚午年四月廿七"）
- `pillars`：四柱（含纳音、十神、藏干）
- `dayMaster`：日主天干 / 五行 / 阴阳
- `elements` + `strength`：五行权重 + 旺衰
- `favorableElements` / `unfavorableElements`：喜忌神
- `pattern`：命局格局
- `childLimit` + `decades`：起运 + 10 段大运

错误时返回 `{"error": {"module": "bazi", "code": "...", "user_message": "..."}}`，应当把 `user_message` 友好转述给用户。

### 4. 调 interpret.py 让 LLM 解读

把 calculate.py 的 JSON 通过管道喂给 interpret.py：

```bash
python3 skills/qimen-bazi/scripts/calculate.py --json '<JSON>' \
  | python3 skills/qimen-bazi/scripts/interpret.py --stdin
```

interpret.py 行为：
- 加载 `prompts/system.md`（命理大师 role）+ `prompts/user.md`（命盘模板）
- 调 LLM（默认 doubao；可 `--provider openai/deepseek/mock`）
- 输出 `{system, user, output, provider, model}` JSON

**展示给用户**：仅展示 `output` 字段，其余是 trace 用，不要展示。

## 完整对话示例

```
用户：帮我看个八字，我是 1990 年农历四月廿七午时出生的男生，出生在北京。

Skill 内部：
  - 解析为：{calendar:"lunar", year:1990, month:4, day:27, hour:12, minute:0,
            gender:"male", birthplace:"北京"}
  - 调 calculate.py → BaziChart JSON（自动做了真太阳时校正）
  - 调 interpret.py → 600–900 字解读

Skill 给用户：
  ## 命局总论
  ...（直接展示 LLM output）...
```

## 高级（多轮追问）

第一次解读后，用户常会追问：
- "今年事业怎么样" → 把 `chart.decades[currentDecadeIdx]` + 当年干支重新喂给 interpret.py，加 `--question "今年事业如何"`
- "我喜用神在生活中怎么落地" → 同上，`--question "喜用神 X 落地建议"`
- "建禄格意味着什么" → 同上

调用模板：
```bash
python3 skills/qimen-bazi/scripts/interpret.py \
  --chart-file /tmp/chart.json --question "今年事业如何"
```

## 风险话术红线（必须遵守）

LLM 已在 system prompt 中被告知，但你在引导阶段也要避免：

- ❌ 预测寿命、绝对疾病、具体死亡时间
- ❌ 下"必发财"、"必离婚"、"必生病"等绝对结论
- ❌ 替代专业医疗 / 法律 / 心理建议
- ✅ 用"倾向"、"易于"、"宜留意"、"客观看"等措辞

## 调试与降级

- LLM 不可用 / 调试模式：在 interpret.py 加 `--mock` 跳过远端调用，输出占位
- 仅 review prompt：`--print-prompt` 打印 system + user 渲染后的内容，不调 LLM
- LLM 报错：把 `error.user_message` 转述给用户，建议稍后再试，**不要把 stack trace 暴露**

## 验收标准（已实证）

- ✅ 与 `tt-divination` 包装层在 20 个边界 case（含真太阳时、跨日子时、闰月、立春换年）100% 对齐
- ✅ 共享层（真太阳时、城市经度、干支、五行）51 个单测 100% 通过
- ⏳ LLM 解读质量 — 由人工评审，不做自动断言
