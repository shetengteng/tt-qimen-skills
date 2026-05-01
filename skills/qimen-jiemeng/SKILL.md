---
name: qimen-jiemeng
description: 周公解梦 Skill —— 基于《周公解梦》古籍 + 现代心理学双视角，让用户用关键词或自由描述检索梦中元素，得到古籍原文 + 现代心理学释义 + 行动建议。词条数据 ~495 条，覆盖 8 大分类（动物/人物/自然/身体/生活/鬼神/建筑/其他）。当用户说"我梦到了 X"、"做了一个梦"、"周公解梦"、"梦见 X 是什么意思"时使用。
allowed-tools: Read, Bash
---

# 周公解梦 Skill

## 何时使用

- "我昨晚梦到了 X"
- "周公解梦中 X 代表什么"
- "梦中我在 X，请帮我解读"
- 用户描述一段梦境后想看古籍 + 心理学双视角

## 不适用

| 场景 | 替代 |
|---|---|
| "梦境是凶兆，未来会出事吗" | 不预测；引导到 qimen-bazi/ziwei 整体看 |
| 梦的具体心理诊疗 | 建议专业心理咨询师 |
| 看个人长期格局 | qimen-bazi / qimen-ziwei |

## 工作流（4 步）

### 1. 收集信息

```
请告诉我：
1. 您梦到了什么？（关键词、片段、整段描述都行）
2. 是否限定在某个分类？（默认全局；可选 8 类：animal/people/nature/body/life/ghost/building/other）
3. 想看几条结果？（默认 5）
4. 是否需要古文原文？（默认主字段是白话；可加 --show-raw）
```

### 2. 关键词提取

| 用户描述 | 解析 |
|---|---|
| "我梦到一条蛇" | query="蛇" |
| "梦里我在飞" | query="飞" |
| "我梦到去世的爷爷跟我说话" | query="逝者 说话"，category=ghost(可选) |
| 200+ 字长描述 | LLM 提炼关键词后反问"我抓到的关键词是 [蛇, 黑色, 追], 这些对吗？" |
| "凶 / 凶兆 / 不吉" | 安抚 + 提取实际梦境元素，不要直接搜情绪词 |

### 3. 调 calculate.py

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py --query "蛇" --limit 5
python3 skills/qimen-jiemeng/scripts/calculate.py --query "黑蛇 追" --category animal
python3 skills/qimen-jiemeng/scripts/calculate.py --query "梦见鬼" --show-raw
```

输出 JiemengResult JSON：
- `query`: 用户的搜索词
- `total`: 命中数
- `items[]`: 词条数组
  - `id, title, category, keywords[], summary`
  - `classical, classicalSource`: 古籍原文 + 出处
  - `modern[]`: 现代心理学解读（多段）
  - `advice`: 现代建议（可选）
  - `sensitive`: 是否含敏感词
  - `_score`: 模糊匹配得分（0-1）

### 4. 调 interpret.py

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py [args] \
  | python3 skills/qimen-jiemeng/scripts/interpret.py --stdin
```

LLM 输出严格 4 段：检索速览 / 最匹配条目（古籍 + 心理学双视角）/ 其他相关 / 可继续追问。
若 `items[0].sensitive=true`，主动加"温和提示"段。

## 风险话术红线

- ❌ "您梦到 X 必有大祸" — 任何"必"字预言不可
- ❌ 用梦境给医疗诊断
- ❌ 给"必离婚"、"必破财"等绝对结论
- ✅ "古籍口径上 / 现代心理学倾向于 / 可能反映您近期…"
- ✅ 涉及鬼神、死亡等敏感词时主动给"文化象征"柔性提示
- ✅ 古籍与现代心理学**并列**，不互相否定

## 8 大分类

| key | 中文 | 例子 |
|---|---|---|
| animal | 动物 | 蛇、狗、龙、虎、鸟 |
| people | 人物 | 死者、亲人、陌生人、孩子 |
| nature | 自然 | 火、水、树、山、雷电 |
| body | 身体 | 牙齿、头发、流血、伤口 |
| life | 生活 | 食物、衣服、钱、车、考试 |
| ghost | 鬼神 | 鬼、阎王、神明 |
| building | 建筑 | 房子、桥、坟墓 |
| other | 其他 | 飞、坠落、追逐 |

## 多轮追问

- "详解第 X 条" → 用 `--question` 重渲染，把 items[X] 设为主条目
- "这个梦反复出现意味什么" → LLM 通用心理学知识延伸，不重新搜索
- "想看古文原文" → 加 `--show-raw` 重新调 calculate.py
- "跟我的八字有联系吗" → 引导到 qimen-bazi 联动

## 调试

- `--mock` 跳过 LLM
- `--print-prompt` 仅渲染 prompt

## 验收

- ✅ 词条数据完整（~495 条，覆盖 8 大分类）
- ✅ 空 query 返回空结果（不报错）
- ✅ 模糊匹配能命中"蛇"等关键词
- ✅ 分类过滤正确（指定 animal 不返回 ghost）
- ✅ 敏感词命中时 sensitive=true，提示词触发柔性句
- ✅ 解读输出严格遵守 4 段结构
- ✅ 古籍与现代心理学并列展示
