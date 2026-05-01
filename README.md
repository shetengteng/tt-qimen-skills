# tt-qimen-skills · 命理 Skill 套件

把 [tt-qimen 命理项目](https://github.com/your-org/tt-divination)（八字、紫微、小六壬等 8 个模块）拆成 8 个**高内聚、可独立部署的 LLM Skill**。每个 skill 都是「**算法 SDK 先出结果 → LLM 当命理大师解读**」的两段式架构。

---

## 8 个 Skill 一览

| Skill | 模块 | 核心算法库 | 测试覆盖 | 状态 |
|---|---|---|---|---|
| `qimen-bazi` | 八字（子平命理） | `tyme4py` + 自研模式识别 | 30 | ✅ |
| `qimen-ziwei` | 紫微斗数 | `py-iztro` | 10 | ✅ |
| `qimen-liuren` | 小六壬 | 自研空亡-生克算法 | 17 | ✅ |
| `qimen-chenggu` | 称骨论命 | `tyme4py` + 称骨表 | 12 | ✅ |
| `qimen-lingqian` | 观音灵签 | 100 签随机算法 | 7 | ✅ |
| `qimen-xingming` | 姓名学（五格剖象） | 康熙笔画 + 81 数 | 18 | ✅ |
| `qimen-huangli` | 老黄历（择日） | `tyme4py` + 宜忌表 | 11 | ✅ |
| `qimen-jiemeng` | 周公解梦 | `rapidfuzz` 模糊检索 | 10 | ✅ |
| **总计** | 8 个模块 | | **115 单测，0 失败** | |

> 进度详情：[`design/2026-05-01-01-PROGRESS.md`](design/2026-05-01-01-PROGRESS.md)

---

## 高内聚架构

每个 skill 完全自包含，**不依赖任何外部共享包**：

```
skills/qimen-bazi/
├─ SKILL.md                    # Skill 设计文档（输入/输出/红线）
├─ examples.md                 # 交互示例
├─ prompts/
│  ├─ system.md                # 命理大师角色定义
│  └─ user.md                  # str.format 模板
└─ scripts/                    # 全部 .py + data/ 完全扁平化，无嵌套
   ├─ calculate.py             # 算法 SDK：BirthInput → BaziChart JSON
   ├─ interpret.py             # 编排 LLM 解读：JSON + prompts → 文字
   ├─ errors.py                # FortuneError
   ├─ data_loader.py           # load_json('flowYearHints.json')
   ├─ city_longitude.py        # 出生城市 → 经度（仅 bazi/ziwei/chenggu）
   ├─ true_solar_time.py       # 真太阳时校正（仅 bazi/ziwei/chenggu）
   ├─ solar_lunar.py           # BirthInput / to_solar_time（仅 bazi/ziwei/chenggu）
   ├─ ganzhi.py                # 干支元素（仅 bazi）
   ├─ provider.py              # LLM Provider（OpenAI/Doubao/DeepSeek/Anthropic）
   ├─ skill_runner.py          # interpret 通用编排
   └─ data/                    # 该 skill 独占的 JSON 数据，文件直接放，无 module 子目录
      ├─ flowYearHints.json    # 75K
      ├─ nayin.json
      ├─ tenGods.json
      ├─ shenshaMeaning.json
      ├─ ...
      └─ city-longitude.json   # 922 字节，bazi/ziwei/chenggu 各持一份（成本可忽略）

test/                          # 仓库顶层统一测试目录
└─ qimen-bazi/
   ├─ conftest.py              # 注入 skill 的 scripts/ 到 sys.path + 清缓存
   ├─ test_calculate_alignment.py
   ├─ test_pattern.py
   └─ test_e2e.py              # subprocess 走完整 calc | interpret pipeline
```

> **不是过度复制。** 8 个 skill 之间几乎没有共用数据文件 —— 每个 skill 的 `data/` 都是该领域独占的数据（如 bazi 的 75K flow year hints、jiemeng 的 419K 解梦词典）。**真正"重复"的只有 922 字节的 `city-longitude.json`**（bazi/ziwei/chenggu 都需要）和 ~25KB 的 Python lib 工具代码。

每个 skill 的 `scripts/` 是一个**扁平 Python 包**（无 `__init__.py` 也没事，因为 scripts 直接被加到 `sys.path[0]`），所以 `calculate.py` 中可以直接 `from data_loader import load_json`、`from errors import FortuneError`，**没有 _qimen_lib/ 这种嵌套层**。

数据 JSON 也直接放在 `scripts/data/` 下，**没有按 module 二次嵌套**：
- 旧：`scripts/_qimen_lib/data/bazi/flowYearHints.json`
- 新：`scripts/data/flowYearHints.json`

---

## 快速开始

### 1. 安装依赖

```bash
cd /Users/TerrellShe/Documents/personal/tt-projects/tt-qimen-skills
python3 -m venv .venv
.venv/bin/pip install tyme4py py-iztro rapidfuzz pytest openai httpx
```

### 2. 跑一个 skill（例：八字）

```bash
# 步骤 1：算法层（calculate.py）只输出 JSON，不调 LLM
.venv/bin/python3 skills/qimen-bazi/scripts/calculate.py \
  --year 1990 --month 5 --day 20 --hour 12 --gender male

# 步骤 2：解读层（interpret.py）把 JSON + prompts 喂给 LLM
.venv/bin/python3 skills/qimen-bazi/scripts/calculate.py \
  --year 1990 --month 5 --day 20 --hour 12 --gender male \
  | .venv/bin/python3 skills/qimen-bazi/scripts/interpret.py --stdin --mock
```

`--mock` 表示用占位 Provider 验证 prompt 渲染；真实运行需要配 `OPENAI_API_KEY` / `DOUBAO_API_KEY` / `DEEPSEEK_API_KEY`。

### 3. 跑测试

测试在仓库顶层 `test/` 目录下，按 skill 分子目录：

```bash
# 跑全量（135 单测，4-5 秒）
.venv/bin/pytest -q

# 跑单 skill
.venv/bin/pytest test/qimen-bazi/ -q

# 跑单 test 文件
.venv/bin/pytest test/qimen-bazi/test_e2e.py -v
```

> `pyproject.toml` 配置了 `--import-mode=importlib`，避免不同 skill 的同名 test 文件 collection 冲突。
> 每个 `test/qimen-X/conftest.py` 负责把对应 skill 的 `scripts/` 加到 `sys.path` 并清缓存模块。

---

## 设计原则

1. **算法先行**：所有命理结果**必须从算法 SDK 出**，不让 LLM 编造干支、数字、笔画。LLM 只做"解读"。
2. **命理大师人设**：所有 system.md 都明确告诉 LLM「你是命理大师」，输出风格基于古籍传承 + 现代心理学并列。
3. **真太阳时**：直接问"出生城市"，内部查表自动算经度修正，不暴露技术细节给用户。
4. **风险红线**：8 个 skill 都明文禁止预言寿命、医疗诊断、绝对结论；涉及死亡/鬼神类敏感词主动给文化象征柔性提示。
5. **Skill 独立部署**：每个 skill 可单独打包发布，不需要把整个仓库带过去。

---

## 文档导航

- [`design/2026-04-30-00-技术栈选型评估.md`](design/2026-04-30-00-技术栈选型评估.md) - 技术栈选型
- [`design/2026-04-30-10-技术方案.md`](design/2026-04-30-10-技术方案.md) - 整体技术方案
- [`design/2026-04-30-11-算法库调研与准确性评估.md`](design/2026-04-30-11-算法库调研与准确性评估.md) - 算法库准确性评估
- [`design/2026-04-30-{02-09}-*.md`](design/) - 8 个 skill 各自的设计文档
- [`design/2026-05-01-01-PROGRESS.md`](design/2026-05-01-01-PROGRESS.md) - 进度追踪

---

## License

MIT
