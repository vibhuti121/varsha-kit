.PHONY: check graph specs links identity hooks installer secrets clean

check: graph specs links identity hooks installer
	@echo "all checks passed"

graph:
	python3 scripts/check_graph.py

specs:
	python3 -m py_compile agents/tools/install-agents.py
	python3 scripts/check_specs.py

links:
	python3 scripts/check_links.py

identity:
	bash scripts/check_identity.sh

hooks:
	shellcheck hooks/*.sh scripts/*.sh

installer:
	@mkdir -p /tmp/varsha-kit-scratch
	python3 agents/tools/install-agents.py /tmp/varsha-kit-scratch --dry-run

secrets:
	gitleaks detect --source . --redact --verbose --exit-code 1

clean:
	rm -rf /tmp/varsha-kit-scratch agents/tools/__pycache__ scripts/__pycache__
