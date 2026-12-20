.PHONY: test report eval chat serve
PY ?= python3
test:
	$(PY) -m unittest discover -s . -p "test_*.py"
eval:
	$(PY) -m yojana.evaluate
report:
	$(PY) report.py
chat:
	$(PY) -m yojana.cli en
serve:
	$(PY) -m yojana.server 8000
