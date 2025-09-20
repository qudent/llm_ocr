
import fitz  # PyMuPDF
import json

def create_imposed_pdf(original_pdf_path: str, all_pages_ocr_data: list, output_path: str):
    """Creates a searchable PDF with an invisible text layer.

    Args:
        original_pdf_path: The path to the original PDF file.
        all_pages_ocr_data: A list of OCR data for each page.
        output_path: The path to save the new searchable PDF.
    """
    doc = fitz.open(original_pdf_path)

    if len(all_pages_ocr_data) != len(doc):
        raise ValueError("OCR data must be provided for every page of the PDF.")

    for page_num, ocr_data in enumerate(all_pages_ocr_data):
        page = doc.load_page(page_num)
        
        # Remove any existing text layers to avoid conflicts
        # This is a simplified approach; a more robust solution might be needed
        # for complex PDFs. For now, we assume simple text removal is sufficient.
        page.clean_contents()

        for element in ocr_data.get('elements', []):
            if element.get('type') == 'text':
                bbox = element.get('bbox')
                content = element.get('content', '')
                if not bbox or len(bbox) != 4 or not content:
                    continue

                # Denormalize bbox from 0-1000 to page dimensions
                x1 = (bbox[0] / 1000) * page.rect.width
                y1 = (bbox[1] / 1000) * page.rect.height
                x2 = (bbox[2] / 1000) * page.rect.width
                y2 = (bbox[3] / 1000) * page.rect.height
                
                rect = fitz.Rect(x1, y1, x2, y2)
                
                # Insert text with an invisible font
                page.insert_text(
                    rect.bottom_left,
                    content,
                    fontsize=11,  # A default fontsize
                    fontname="helv",
                    render_mode=3,  # Makes text invisible but searchable
                    rotate=0
                )

    doc.save(output_path, garbage=4, deflate=True, clean=True)
    doc.close()

import json

def assemble_jsonl(all_pages_ocr_data: list, output_path: str):
    """Aggregates per-page OCR data into a single JSONL file."""
    with open(output_path, 'w') as f:
        for page_num, ocr_data in enumerate(all_pages_ocr_data):
            elements_json = json.dumps(ocr_data.get("elements", []))
            f.write(f'{{"page": {page_num}, "elements": {elements_json}}}\n')
