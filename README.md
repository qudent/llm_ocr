1. Takes a PDF (or folder) as command line argument
2. sends a screenshot of every page, with variable resolution, to gemini 2.5 pro via openrouter, with a command to output a jsonl with recognized text and bounding boxes. specifies a reasonable json schema and structured output. resolution is optional command line argument.

note gemini outputs bounding box coordinates in 0-100 
3. replicates the directory structure: path/to/input.pdf gets processed to

output/path/to/input.pdf/original.pdf
output/path/to/input.pdf/pages/<page_number>.png
output/path/to/input.pdf/pages/<page_number>.png
output/path/to/input.pdf/pages/<page_number>-overlap.png -- with the OCRed text overlapped transparently, boxes marked
output/path/to/input.pdf/pages/<page_number>-ocr.jsonl -- jsonl OCR of the text
output/path/to/input.pdf/pages/<page_number>-pictures/picture<i>.png -- extracted pictures for the worst case (if some part of the page can't be well-represented by text/markdown/mermaid...)
output/path/to/input.pdf/pages/<page_number>-ocr.md -- jsonl combined to a coherent text that replicates the page, should include latex, references to the <page_number>-pictures/picture<i>.png etc. diagrams etc if helpful, in the worst case links to pictures
 referred to by the md file -- jsonl combined to a coherent text that replicates the page, should include latex, mermaid diagrams etc if helpful, link to pictures
output/path/to/input.pdf/ocr-json.jsonl -- with page numbers
output/path/to/input.pdf/imposed.pdf <- with the PDF's original OCR deleted, and replaced by the generated OCR imposed.

- prompt contains instructions:
    - formulas should be turned into latex
    - formulas should be turned into 
- Unicode support (Georgian/Chinese should work fine)
- quality control stage by sending the recognized thing to gemini again and asking whether it sees any errors or uncertainties, should be logged if yes
- async openai client with backoff logic, progress bar (num queries fired, done, queue), rough token/cost estimation



- env var OPENROUTER_API_KEY, read from .env or from env var