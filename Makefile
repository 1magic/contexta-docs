PY ?= python3
VENV ?= .venv
BIN := $(VENV)/bin
MKDOCS := $(BIN)/mkdocs

.PHONY: help venv serve build sync clean

help:            ## 打印可用命令
	@grep -E '^[a-zA-Z0-9_.-]+:.*## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*## "}; {printf "  %-10s %s\n", $$1, $$2}'

venv: $(MKDOCS)

$(MKDOCS):
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -U pip
	$(BIN)/pip install -r requirements.txt

serve: venv     ## 本地预览：http://127.0.0.1:8000
	$(MKDOCS) serve

build: venv     ## 严格构建到 site/
	$(MKDOCS) build --strict

sync: venv      ## 从源仓同步权威文档并重新生成参考页
	$(BIN)/python scripts/sync.py
	$(BIN)/python scripts/gen_make_targets.py
	$(BIN)/python scripts/gen_openapi.py

clean:          ## 清掉构建产物
	rm -rf site
