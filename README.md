# darnit-testing-poc

Proof-of-Concept for the **LFX Winter 2027 Darnit Mentorship**: *Building a Unified, Standard-Independent Framework for Software Compliance* (aligned with **RFC-0001**).

## Why This POC Exists

Today in `darnitdevorg/darnit`:
- The adversarial fixture corpus runner (`tests/darnit_baseline/corpus/runner.py`) lives inside `darnit-baseline`'s test suite rather than as a shared toolkit for all plugin developers.
- Other plugins such as `darnit-amber` have to import directly from `tests.darnit_baseline.corpus.runner`, while plugins like `darnit-hello` and `darnit-csl` have no corpus gate at all.
- More than 20 core modules in `packages/darnit/src/darnit/` still retain references to `openssf-baseline` / `darnit-baseline`.

This standalone repository demonstrates two working building blocks for the mentorship:

1. **Shared Plugin Testing Toolkit (`darnit_testing_poc.corpus` + `standin`):**
   - Framework-neutral adversarial corpus runner decoupled from `darnit-baseline` and `tests/conftest_helpers.py`.
   - Single `assert_corpus_passes()` helper and CLI (`python -m darnit_testing_poc corpus ...`) for any plugin (`hello`, `community-spec`, `amber`, or a standalone `.toml` framework).
   - Catches false `PASS` outcomes on placeholder repositories (for example, `README.md` or `SECURITY.md` containing only `TODO`).
2. **Baseline Coupling Audit Tool (`darnit_testing_poc.coupling_audit`):**
   - Scans `packages/darnit/src/darnit/` and produces a module-by-module inventory of remaining Baseline-specific references to guide the framework-neutral core refactor.

## Quick Start

```bash
# Run standalone unit & corpus reliability tests
pytest -v

# Run the shared corpus gate on the bundled sample plugin
python -m darnit_testing_poc corpus \
  --toml examples/sample-plugin/sample_plugin.toml \
  --corpus examples/sample-plugin/corpus

# Run against installed Darnit plugins (when darnit is installed)
python -m darnit_testing_poc corpus --framework hello --corpus /path/to/hello/corpus
python -m darnit_testing_poc corpus --framework community-spec --corpus /path/to/csl/corpus

# Scan a Darnit core checkout for Baseline coupling
python -m darnit_testing_poc audit-coupling --core-path ../Darnit/packages/darnit/src/darnit
```

## Repository Layout

```text
darnit-testing-poc/
├── pyproject.toml
├── README.md
├── src/darnit_testing_poc/
│   ├── __init__.py
│   ├── __main__.py        # CLI: corpus | audit-coupling
│   ├── corpus.py          # Framework-neutral adversarial corpus runner & assertions
│   ├── standin.py         # Cross-platform stand-in executable generator
│   └── coupling_audit.py  # Core Baseline-coupling scanner
├── examples/sample-plugin/
│   ├── sample_plugin.toml # Minimal 2-control TOML plugin
│   └── corpus/            # empty, placeholder-docs, reference-good fixtures
└── tests/
    └── test_corpus_toolkit.py
```
