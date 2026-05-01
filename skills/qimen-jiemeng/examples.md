# 周公解梦 Skill 交互示例

> 5 个典型交互。每个含：用户原话 → Skill 解析 → CLI → 渲染后摘要。

---

## 示例 1：单关键词检索（蛇）

### 用户原话

> 我昨晚梦到一条蛇，是什么意思？

### CLI

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py --query "蛇" --limit 5 \
  | python3 skills/qimen-jiemeng/scripts/interpret.py --stdin
```

### calculate.py 输出（摘要）

```json
{
  "query": "蛇",
  "total": 5,
  "items": [
    {"id": "animal-蛇咬自己", "title": "梦见蛇咬自己", "category": "animal",
     "classical": "蛇咬人，主得财...", "modern": [...], "sensitive": false},
    {"id": "animal-蛇吞物", ..., "sensitive": false},
    ...
  ]
}
```

LLM 输出按 4 段：检索速览 / 最匹配（古籍 + 心理学）/ 其他相关 / 可继续追问。

---

## 示例 2：含敏感词的梦（鬼）

### 用户原话

> 我梦到了一个鬼，会不会有什么不好的事？

### Skill 行为

calculate.py 命中含"鬼"敏感词的词条，sensitive=true。
Interpret 阶段 LLM 必须主动加"温和提示"段：

> **温和提示**：古籍中关于「鬼」有些较强烈的字眼，多是文化象征，
> 不必过度对号入座。建议结合现代心理学综合理解。

### CLI

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py --query "鬼" --limit 4 \
  | python3 skills/qimen-jiemeng/scripts/interpret.py --stdin
```

---

## 示例 3：分类限定（动物）

### 用户原话

> 我梦到的画面里有蛇有狗有龙，按动物类整体看一下。

### Skill 解析

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py \
  --query "蛇 狗 龙" --category animal --limit 6 \
  | python3 skills/qimen-jiemeng/scripts/interpret.py --stdin
```

仅返回 category=animal 的词条。

---

## 示例 4：长描述提取关键词（先反问确认）

### 用户原话

> 我昨晚做了一个很长的梦，梦里我在一个老房子里，到处都是黑色的水，然后有人在追我，我就从一个老桥上跳下去飞起来了……

### Skill 行为

**第一步：反问关键词**

> 我从描述里抓到这些关键元素：
> - 老房子（building）
> - 黑色水（nature）
> - 被追（other / 情绪）
> - 老桥（building）
> - 飞起来（other）
>
> 您想优先看哪几个？或者每个都查一下？

**第二步：用户确认后再调 calculate.py**

```bash
# 用户说"全都看一下" → 跑 5 次 search 或 拼接 query
python3 skills/qimen-jiemeng/scripts/calculate.py --query "老房子 黑水 被追 老桥 飞" --limit 8
```

> 注：calculate.py 是**单次搜索**逻辑。多关键词由 Skill 层多次调用，或由 LLM 在 prompt 中合并解读。

---

## 示例 5：showRaw 看古文原文

### 用户原话

> 上一个搜索结果，我想看古文原文。

### CLI

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py --query "蛇" --show-raw --limit 3 \
  | python3 skills/qimen-jiemeng/scripts/interpret.py --stdin
```

返回的 items 会保留 `raw` 字段（古文版的 jieyue/xianji/topics/diangu）。

或不调 LLM 直接看 prompt：

```bash
python3 skills/qimen-jiemeng/scripts/calculate.py --query "蛇" --show-raw --limit 3 \
  | python3 skills/qimen-jiemeng/scripts/interpret.py --stdin --print-prompt
```

---

## 调用约定速查

| 场景 | 命令 |
|---|---|
| 单关键词 | `--query "蛇"` |
| 多关键词 | `--query "蛇 追 黑色"`（空格分隔，模糊搜索取最高分） |
| 限定分类 | 加 `--category animal\|people\|nature\|body\|life\|ghost\|building\|other` |
| 看几条 | `--limit N`（1-20，默认 5） |
| 看古文 | `--show-raw` |
| 不调 LLM 仅看 prompt | `interpret.py --print-prompt` |
| Mock 全流程 | `interpret.py --mock` |
