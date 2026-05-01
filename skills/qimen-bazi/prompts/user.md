# 命主信息 — User Prompt 模板

```
<bazi-chart>
出生（公历）：{solar} （{lunar}）
性别：{gender_title}
{birthplace_line}

【四柱】
  年柱：{year_pillar}（{year_meaning}）
  月柱：{month_pillar}（{month_meaning}）
  日柱：{day_pillar}（{day_meaning}）
  时柱：{hour_pillar}（{hour_meaning}）

【日主】{day_master_stem} {day_master_yinyang}{day_master_element}（{day_master_label}）
【格局】{pattern_name}（月令本气十神：{pattern_main_god}{pattern_through}）
【五行势力】{elements_summary}
【旺衰】{strength}
【喜用神】{favorable}
【忌神】{unfavorable}

【起运】{child_limit_start_age} 岁 {child_limit_start_months} 个月起运
【大运 10 步】
{decades_lines}
</bazi-chart>

{user_question_section}
```

## 占位符说明

- `solar` / `lunar`：人类可读时间（"1990年5月21日 午时" / "农历庚午年四月廿七"）
- `gender_title`：「乾造」/「坤造」
- `birthplace_line`：出生地（有则显示"出生地：北京（已应用真太阳时校正）"，无则空字符串整行省略）
- `year_pillar` 等：四柱（"庚午"）
- `*_meaning`：每柱一句话特征（如"金火相交，路旁土纳音"）
- `pattern_through`：透干信息（"，年柱透出" 或空字符串）
- `elements_summary`：五行强弱排序（如"木 1.0 / 火 4.7 / 土 0.6 / 金 1.2 / 水 0.0"）
- `decades_lines`：每行格式 `"  06–15 岁（1995–2004）壬午 七杀·劫财"`
- `user_question_section`：用户在引导阶段提的具体问题块；无则为空
