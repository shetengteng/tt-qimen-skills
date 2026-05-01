# 算法库准确性评估工程（research/）

> 状态：进行中（2026-04-30）
> 目标：实测 Python / JS 算法库与 tt-qimen 项目的对齐情况，输出每个模块的通过率
> 设计依据：[../design/2026-04-30-11-算法库调研与准确性评估.md](../design/2026-04-30-11-算法库调研与准确性评估.md)

---

## 0. TL;DR — 一键跑评估

```bash
cd research

# 1) 安装 Python / Node 依赖
make setup

# 2) 生成两份 ground truth fixtures
make fixtures

# 3) 跑全量 pytest 比对
make test

# 4) 生成 Markdown 总览报告
make report
```

最终报告写在 `reports/2026-04-30-coverage-summary.md`。

---

## 1. 双路 ground truth 设计（用户决策 q1=C）

为了既验证"原生算法库自身的准确性"，也验证"tt-qimen 包装层的影响"，我们生成**两份 fixtures**：

| 来源 | 路径 | 谁产出 | 用途 |
|---|---|---|---|
| 原生 JS 库 | `fixtures-native/` | `scripts/gen-fixtures-native.ts` 调 tyme4ts/iztro/fuse.js 直接跑 | 锚定"原生算法本身"的真值 |
| tt-qimen 包装层 | `fixtures-ttqimen/` | `../../tt-qimen/scripts/export-test-fixtures.ts`（在 tt-qimen 项目里运行） | 锚定"tt-qimen 现有产品"的真值 |

Python 实现（`src/runners/<module>.py`）跑同样的 case，分别与两份 fixtures 比对：

```
Python tyme4py 实现 → 跑 case ──┬── 对齐 fixtures-native（理论上 ≥99%）
                                └── 对齐 fixtures-ttqimen（≥97%，差异来自 tt-qimen 包装层的逻辑）
```

---

## 2. 目录结构

```
research/
├── README.md                          # 本文件
├── Makefile                           # 一键跑全流程
├── pyproject.toml                     # Python 项目（poetry 风格）
├── requirements.txt                   # Python 依赖（不用 poetry 也能 pip install）
├── package.json                       # Node 依赖（仅 fixtures 生成阶段用）
├── tsconfig.json                      # TS 编译
├── conftest.py                        # pytest 全局 fixture
│
├── case-inputs/                       # 测试矩阵的输入定义（人工编排）
│   ├── bazi-inputs.json
│   ├── ziwei-inputs.json
│   ├── liuren-inputs.json
│   ├── chenggu-inputs.json
│   ├── lingqian-inputs.json
│   ├── xingming-inputs.json
│   ├── huangli-inputs.json
│   └── jiemeng-inputs.json
│
├── fixtures-native/                   # 由 Node 脚本生成的 expected JSON
│   └── <module>-cases.json
├── fixtures-ttqimen/                  # 由 tt-qimen 项目里的脚本生成的 expected JSON
│   └── <module>-cases.json
│
├── scripts/
│   ├── gen-fixtures-native.ts          # 调原生 JS 库生成 fixtures-native/
│   └── gen-report.py                   # 把 pytest 结果 + diff 详情聚合成 markdown
│
├── src/
│   └── runners/                       # Python 端的"被测"实现
│       ├── __init__.py
│       ├── bazi_runner.py              # 用 tyme4py 实现八字
│       ├── ziwei_runner.py             # 用 iztro-py 实现紫微
│       ├── liuren_runner.py
│       ├── chenggu_runner.py
│       ├── lingqian_runner.py
│       ├── xingming_runner.py
│       ├── huangli_runner.py
│       └── jiemeng_runner.py
│
├── tests/                             # pytest 测试
│   ├── __init__.py
│   ├── test_bazi.py
│   ├── test_ziwei.py
│   ├── test_liuren.py
│   ├── test_chenggu.py
│   ├── test_lingqian.py
│   ├── test_xingming.py
│   ├── test_huangli.py
│   └── test_jiemeng.py
│
└── reports/
    └── 2026-04-30-coverage-summary.md  # 最终报告（实跑后生成）
```

---

## 3. 命令分阶段

### setup

```bash
make setup
# 等价：
#   pip install -r requirements.txt
#   npm install
```

### fixtures

```bash
make fixtures-native        # 仅跑原生 Node 端
make fixtures-ttqimen       # 跑 tt-qimen 包装层（前置：tt-qimen 项目里的 npm install）
make fixtures               # 两个都跑
```

### test

```bash
make test                   # 跑 pytest 全量，输出 .pytest_cache + diff JSONs
make test-bazi              # 仅跑某个模块
```

### report

```bash
make report                 # 把所有 pytest 输出聚合到 reports/2026-04-30-coverage-summary.md
```

---

## 4. 验收门槛（来自调研报告 §7.3）

| 模块 | 通过率门槛 |
|---|---|
| 八字 / 称骨 / 黄历 / 小六壬 | ≥99% |
| 紫微 | ≥97%（iztro-py） |
| 灵签 / 姓名 | 100%（数据驱动） |
| 解梦 | Top-5 召回 ≥85% |

---

## 5. 实跑后输出

实跑结束后，`reports/2026-04-30-coverage-summary.md` 会包含：

| 模块 | Python 库 vs fixtures-native | Python 库 vs fixtures-ttqimen | 是否达标 | 主要失败 case |
|---|---|---|---|---|
| 八字 | x/40 | y/40 | ✓/✗ | ... |
| ... | ... | ... | ... | ... |

以及每个模块的"差异分析"附录（最多列出 5-10 个最差 case 的具体字段 diff）。
