# LLM OCR

This project uses a Large Language Model (LLM) to perform Optical Character Recognition (OCR) on PDF files. It extracts text and images, reconstructs the document in Markdown, and creates a searchable PDF with an invisible text layer.

## Features

-   **High-Quality OCR:** Leverages the power of Gemini 2.5 Pro via OpenRouter to accurately extract text, descriptions of figures, and LaTeX equations.
-   **Markdown Reconstruction:** Generates a clean, readable Markdown version of each page.
-   **Searchable PDF:** Creates a copy of the original PDF with an invisible, searchable text layer, so you can easily find and copy content.
-   **Image Extraction:** Automatically crops and saves all figures and images from the PDF.
-   **Quality Control:** An optional flag (`--quality-check`) generates images with bounding box overlays to visually inspect the OCR accuracy.
-   **Cost Estimation:** Provides a cost estimate for the LLM calls based on token usage.
-   **Async Processing:** Processes PDF pages in parallel for faster results.

## Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd llm_ocr
    ```

2.  **Create a virtual environment:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    uv pip install -r requirements.txt
    ```

4.  **Set up your API key:**
    -   Create a file named `.env` in the project root.
    -   Add your OpenRouter API key to the file:
        ```
        OPENROUTER_API_KEY="your_api_key_here"
        ```

## Usage

Run the tool from the command line, providing the path to your PDF file.

```bash
python src/main.py /path/to/your/document.pdf
```

### Options

-   `-o, --output-dir`: Specify a custom directory to save the output files. Defaults to `./output`.
-   `-q, --quality-check`: Generate overlay images with bounding boxes for each page to help you visually verify the OCR quality.

### Example

```bash
python src/main.py tests/Piesebi_1948_cut.pdf --quality-check
```

## Output Structure

The tool will create a directory structure like this:

```
output/
└───your_document_name/
    ├───imposed.pdf         # Searchable PDF
    ├───ocr-data.jsonl      # Raw structured data
    ├───pages/
    │   ├───page_1.md
    │   ├───page_1_overlay.png  # (if --quality-check is used)
    │   └───...
    └───pictures/
        ├───picture-1.png
        └───...
```
