.PHONY: help init data curriculum texts pdf serve test sources clean

PY ?= ./.venv/bin/python
PORT ?= 8000

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## //'

## init: create .venv and install the Python dependencies
init:
	python3 -m venv .venv
	./.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
	@echo "Ready. `make data` then `make serve`."

## data: rebuild every generated file in web/ from data/curated/ and essays/
data:
	$(PY) scripts/build_all.py

## curriculum: rebuild docs/curriculum.md from data/curated/curriculum.yaml (also part of `make data`)
curriculum:
	$(PY) scripts/build_curriculum.py

## texts: download the curriculum's public-domain texts into data/raw/texts/ (gitignored)
texts:
	$(PY) scripts/fetch_texts.py

## pdf: rebuild, and also render each essay to a print PDF in out/ (needs WeasyPrint)
pdf:
	$(PY) scripts/build_essays.py --pdf

## serve: static server for web/ (the views fetch JSON, so file:// will not work)
serve:
	@echo "http://localhost:$(PORT)/"
	@$(PY) scripts/serve.py $(PORT)

## test: contract tests -- what the views assume against what the build emits
test:
	$(PY) -m unittest discover -s tests -t . -q

## sources: list the third-party datasets and their licenses
sources:
	$(PY) scripts/fetch_sources.py --list

## fetch: download the third-party datasets into data/raw/ (gitignored)
fetch:
	$(PY) scripts/fetch_sources.py

## clean: remove generated output (data/raw/ is kept, so no re-downloading)
clean:
	rm -rf web/data web/essays out
