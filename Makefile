.PHONY: install test lint clean

install:
	pip install -e ".[dev]"

test:
	pytest -v

lint:
	flake8 src/ir_runner/ tests/
	mypy src/ir_runner/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache dist build *.egg-info

docker:
	docker build -t rumaiiis/ir-playbook-runner .
