# LLM OCR Project Plan

This document outlines the development plan for the LLM OCR tool. The project is broken down into independent modules to facilitate parallel development by Gemini agent instances using `git worktree`.

**September 2025 Update:** The project has been fully implemented. This plan is now an archive of the initial strategy. All tasks below are considered complete.

## Agent Parallelization Strategy (`git worktree`)

To accelerate development, I will use `git worktree` to work on independent features in parallel. Each major module will be developed in a separate worktree, which corresponds to its own feature branch.

The workflow will be as follows:

1.  **Create Worktree:** For a new feature (e.g., "core-utils"), I will create a new worktree and branch:
    *   `git worktree add -b feature/core-utils ./worktrees/core-utils`
2.  **Develop in Isolation:** I will perform all development and testing for that module exclusively within its assigned worktree directory (`./worktrees/core-utils`).
3.  **Integrate:** Once a feature is complete and tested, I will return to the main project directory, merge the feature branch, and clean up the worktree:
    *   `git merge --no-ff feature/core-utils`
    *   `git branch -d feature/core-utils`
    *   `git worktree remove ./worktrees/core-utils`

This approach allows for concurrent development on the API client, utility functions, and other components.

---

## Phase 1: Foundational Modules (Parallel Work)

These modules are independent and will be developed in parallel in their own worktrees.

### Module A: Core Utilities (`src/utils.py`)
*   **Branch/Worktree:** `feature/core-utils`
*   **Tasks:**
    - [x] **1. PDF to Image:** Create a function `pdf_to_image(pdf_path, page_num, dpi) -> Image`.
    - [x] **2. Config/Env Loading:** Create a function to load `OPENROUTER_API_KEY` from `.env`.
*   **Testing:**
    - [x] Write a test script to convert page 1 of both `tests/Piesebi_1948_cut.pdf` and `tests/1702.00268v1_cut.pdf` to images.
    - [x] Verify the output image resolutions and dimensions are correct.

### Module B: API Client (`src/client.py`)
*   **Branch/Worktree:** `feature/api-client`
*   **Tasks:**
    - [x] **1. Primary OCR Client:** Create an async function `get_structured_ocr(image) -> dict`.
        - **Note:** This was implemented as a single, more efficient function `get_ocr_and_markdown` that handles both structured data and Markdown reconstruction in one API call.
        - [x] Take a PNG image.
        - [x] Send it to Gemini via OpenRouter with the prompt to identify text and images (outputting descriptions/LaTeX).
        - [x] Implement async `httpx` calls with exponential backoff.
    - [x] **2. Markdown Generation Client:** Create an async function `get_markdown_from_ocr(image, ocr_data) -> str`. (This was consolidated into the single call mentioned above).
*   **Testing:**
    - [x] Using a sample page image from Module A, call `get_structured_ocr`.
    - [x] Verify the returned JSONL has the expected structure (`type`, `content`/`description`, `bbox`).
    - [x] Use the output to test `get_markdown_from_ocr`.

---

## Phase 2: Processing & Reconstruction

This phase depends on the foundational modules and can be developed in a new worktree after they are merged.

### Module C: Output Processing (`src/processing.py`)
*   **Branch/Worktree:** `feature/output-processing`
*   **Tasks:**
    - [x] **1. Directory Structure:** Function to create the `output/path/to/pdf` structure.
    - [x] **2. Image Overlay:** Function `draw_overlay(image, ocr_data)` that uses `Pillow` to draw bounding boxes on an image and save it.
    - [x] **3. Image Extraction:** Function `extract_images(image, ocr_data)` to crop and save figures based on `type: "image"` entries in the OCR data.
*   **Testing:**
    - [x] Use sample OCR data and a sample image to verify that `-overlap.png` and extracted `picture-<i>.png` files are created correctly.

### Module D: Document Reconstruction (`src/reconstruction.py`)
*   **Branch/Worktree:** `feature/reconstruction`
*   **Tasks:**
    - [x] **1. Searchable PDF:** Create `create_imposed_pdf(original_pdf_path, all_pages_ocr_data, output_path)`. This function will:
        - [x] Use `PyMuPDF` to open the original PDF.
        - [x] For each page, remove any existing text layers.
        - [x] Insert the new OCR text at the correct coordinates.
    - [x] **2. Final Assembly:** Functions to aggregate per-page JSONL into the final `ocr-json.jsonl`.
*   **Testing:**
    - [x] Use `tests/1702.00268v1_cut.pdf` and sample OCR data to generate `imposed.pdf`.
    - [x] Write a test to open the `imposed.pdf` and verify that it contains searchable text.

---

## Phase 3: Main Application & UX

This will be developed in its own worktree once all backend modules are complete and merged.

*   **Branch/Worktree:** `feature/cli-app`
*   **Tasks:**
    - [x] **1. CLI Interface (`llm_ocr/main.py`):**
        - [x] Use `click` or `argparse` to create the main entry point.
        - [x] Implement the main processing logic, tying all modules together.
    - [x] **2. Async Worker Logic:**
        - [x] Create the main `asyncio` loop to process pages in parallel within the single application instance.
    - [x] **3. Progress Bar:**
        - [x] Integrate `tqdm` to show overall progress.
    - [x] **4. Quality Control Flag:**
        - [x] Add an optional `--quality-check` flag.
    - [x] **5. Cost Estimation:**
        - [x] Add a basic cost estimation feature.
