# Project Nakamoto — common tasks.
# Run `make help` for the list.

.PHONY: help test verify analyze bench rust rust-test fieldbench visuals clean all

help:
	@echo "Project Nakamoto — make targets:"
	@echo "  make test        run the Python test suite (pytest)"
	@echo "  make verify      validate secp256k1 parameters (G,Q on curve; n*G=O)"
	@echo "  make analyze     structural screen of both challenge curves"
	@echo "  make bench       measure the rho scaling law + field throughput"
	@echo "  make rust-test   build and test the Rust core (nakamoto-core)"
	@echo "  make fieldbench  biguint vs fixed-limb field multiply speed-up"
	@echo "  make visuals     regenerate all README animations/charts"
	@echo "  make all         test + rust-test"
	@echo "  make clean       remove caches and build artifacts"

test:
	pytest -q

verify:
	python scripts/verify_points.py secp256k1 --check-order

analyze:
	python -m nakamoto analyze secp256k1
	python -m nakamoto analyze qsecp1024k1

bench:
	python benchmarks/bench_rho_scaling.py 60
	python benchmarks/bench_field.py

rust rust-test:
	cd nakamoto-core && cargo test --release

fieldbench:
	cd nakamoto-core && cargo run --release -- fieldbench

visuals:
	python scripts/animate.py
	python scripts/animate_grouplaw.py
	python scripts/animate_bsgs.py
	python scripts/animate_wall.py
	python scripts/terminal_cast.py
	python benchmarks/plot_scaling.py

all: test rust-test

clean:
	rm -rf .pytest_cache **/__pycache__ nakamoto-core/target
