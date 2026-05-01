# Makefile for research/ - 算法库准确性评估
# 用法：在 research/ 目录下运行 make <target>

.PHONY: help setup setup-py setup-node \
        fixtures fixtures-native fixtures-ttqimen \
        test test-all test-bazi test-ziwei test-liuren test-chenggu \
        test-lingqian test-xingming test-huangli test-jiemeng \
        report clean

PY := python3
NODE := node
NPX := npx
PYTEST := pytest
TT_QIMEN := ../../tt-divination

help:
	@echo "可用命令："
	@echo "  make setup           安装 Python + Node 依赖"
	@echo "  make fixtures        生成两份 ground truth fixtures"
	@echo "  make test            跑全量 pytest 比对"
	@echo "  make report          生成 Markdown 总览报告"
	@echo "  make clean           清理临时产物"
	@echo ""
	@echo "细分子命令："
	@echo "  make fixtures-native     只生成原生 JS 库 fixtures"
	@echo "  make fixtures-ttqimen    只生成 tt-qimen 包装层 fixtures"
	@echo "  make test-bazi           只跑八字模块"
	@echo "  make test-ziwei          只跑紫微模块"
	@echo "  ...                      （其他 6 个模块同理）"

setup: setup-py setup-node
	@echo "[setup] 完成"

setup-py:
	$(PY) -m pip install -r requirements.txt

setup-node:
	npm install

fixtures: fixtures-native fixtures-ttqimen
	@echo "[fixtures] 双路 ground truth 生成完成"

fixtures-native:
	@echo "[fixtures-native] 调原生 tyme4ts/iztro/fuse.js 生成 fixtures-native/"
	$(NPX) tsx scripts/gen-fixtures-native.ts

fixtures-ttqimen:
	@echo "[fixtures-ttqimen] 在 tt-qimen 项目里生成 fixtures-ttqimen/"
	@echo "  - tt-qimen 路径：$(TT_QIMEN)"
	@if [ ! -d "$(TT_QIMEN)/node_modules" ]; then \
		echo "  - 检测到 $(TT_QIMEN) 未 npm install，先安装依赖..."; \
		(cd $(TT_QIMEN) && npm install); \
	fi
	@if [ ! -f "$(TT_QIMEN)/scripts/export-test-fixtures.ts" ]; then \
		echo "  - 错误：$(TT_QIMEN)/scripts/export-test-fixtures.ts 不存在；请先运行 fixtures generation setup"; \
		exit 1; \
	fi
	(cd $(TT_QIMEN) && $(NPX) tsx scripts/export-test-fixtures.ts \
		--input-dir ../tt-qimen-skills/research/case-inputs/ \
		--output-dir ../tt-qimen-skills/research/fixtures-ttqimen/)

test: test-all

test-all:
	$(PYTEST) -v --tb=short --json-report --json-report-file=reports/.pytest-results.json

test-bazi:
	$(PYTEST) -v tests/test_bazi.py --tb=short

test-ziwei:
	$(PYTEST) -v tests/test_ziwei.py --tb=short

test-liuren:
	$(PYTEST) -v tests/test_liuren.py --tb=short

test-chenggu:
	$(PYTEST) -v tests/test_chenggu.py --tb=short

test-lingqian:
	$(PYTEST) -v tests/test_lingqian.py --tb=short

test-xingming:
	$(PYTEST) -v tests/test_xingming.py --tb=short

test-huangli:
	$(PYTEST) -v tests/test_huangli.py --tb=short

test-jiemeng:
	$(PYTEST) -v tests/test_jiemeng.py --tb=short

report:
	$(PY) scripts/gen-report.py \
		--pytest-results reports/.pytest-results.json \
		--output reports/2026-04-30-coverage-summary.md

clean:
	rm -rf .pytest_cache __pycache__ */__pycache__ */*/__pycache__
	rm -f reports/.pytest-results.json
	@echo "[clean] 完成（fixtures-* 和 reports/*.md 保留）"
