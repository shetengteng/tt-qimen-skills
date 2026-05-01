# 起卦结果 — User Prompt 模板

```
<liuren-cast>
起卦时刻：{lunar_label} {hour_label}（农历月 {month}、日 {day}、时辰序号 {hour}）
占问方向：{aspect_cn}
问的事：{question_text}

【三步路径】 {path_str}
【最终落宫】 {palace_name}（{palace_tag}） · {palace_element}行 {palace_symbol}
【吉凶】 {jixiong_cn}

【该宫·{aspect_cn} 维度的解读参考】
{palace_reading}

【宜】
{suitable_lines}

【忌】
{avoid_lines}
</liuren-cast>

{user_question_section}
```

## 占位符说明

- `lunar_label` / `hour_label`：人类可读的农历日 + 时辰
- `aspect_cn`：维度中文标签（总体/事业/感情/财富/健康/出行）
- `question_text`：用户问的事；无则用"未明示"
- `path_str`：三步落点字符串，如 "大安 → 留连 → 速喜"
- `palace_*`：从 palaces.json 读取的宫位字段
- `jixiong_cn`：吉/凶/中性 → 中文（吉/凶/平）
- `palace_reading`：palaces.json 中该宫位 readings[aspect] 字段
- `suitable_lines` / `avoid_lines`：每行格式 "- {text}"
