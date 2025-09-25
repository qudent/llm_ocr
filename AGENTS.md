# Repository Guidelines

This repository implements an async, CLI-based LLM OCR pipeline for PDFs using OpenRouter (Gemini 2.5 Pro). Keep changes small, focused, and consistent with the current patterns.

## Project Structure & Module Organization
- `src/` – core code
  - `main.py` – Click CLI; orchestrates end-to-end flow
  - `client.py` – OpenRouter/Gemini API calls (async)
  - `processing.py` – output folders, overlays, image extraction
  - `reconstruction.py` – searchable PDF + JSONL assembly
  - `utils.py` – PDF → image, env loading
- `tests/` – sample PDFs and script-style tests
- `output/` – generated artifacts (imposed PDFs, markdown, JSONL, pictures)

## Build, Test, and Development Commands
- Create venv: `python -m venv .venv && source .venv/bin/activate`
- Install deps (preferred): `uv pip install -r requirements.txt`
  - Fallback: `pip install -r requirements.txt`
- Run CLI: `python src/main.py tests/Piesebi_1948_cut.pdf -q -o output`
- Run tests (script-style):
  - Single-page Qwen smoke test: `python tests/test_client_single_page.py`
  - Full suite runner: `python tests/test_suite.py --all`
  - Individual unit helpers:
    - `python tests/test_utils.py`
    - `python tests/test_processing.py`
    - `python tests/test_reconstruction.py`

## Coding Style & Naming Conventions
- Python 3; 4-space indentation; PEP 8 style.
- Filenames/modules: `snake_case.py`; functions/vars: `snake_case`; classes: `CapWords`.
- Prefer type hints and short, clear docstrings.
- Keep I/O and side effects in `main.py` or CLI entrypoints; keep helpers pure when possible.

## Testing Guidelines
- Tests live in `tests/`, named `test_*.py` with simple `assert`s.
- `test_client_single_page.py` only exercises page 0 of `tests/1702.00268v1_cut.pdf` and issues a single OpenRouter call.
- `test_processing.py` covers filesystem scaffolding, overlays, and image extraction with mocks; no network usage.
- `test_reconstruction.py` validates imposed PDF generation and JSONL assembly using fixture PDFs.
- `test_utils.py` checks PDF→image conversion and API key loading.
- Avoid network in tests by default; only the single-page client test requires `.env` with `OPENROUTER_API_KEY`.

## Commit & Pull Request Guidelines
- Follow Conventional Commits: `feat:`, `fix:`, `refactor:`, `docs:`, etc.
- PRs should include: purpose/summary, linked issues, highlights of changed modules, test notes, and example commands/output (e.g., overlay screenshot or CLI log).
- Ensure no secrets are committed; respect `.gitignore`.

## Security & Configuration Tips
- Create `.env` at repo root: `OPENROUTER_API_KEY=...` (never commit it).
- Networked tests and the CLI call external APIs—handle failures, backoff, and timeouts.
- Large PDFs and outputs should remain outside version control (`output/`).

## Agent-Specific Tips
- Keep edits surgical; avoid renames unless necessary.
- Mirror existing CLI patterns (Click, async) and file layout when adding features.
