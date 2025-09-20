
import os
import sys
import json
import fitz  # PyMuPDF

# Add src directory to path to import reconstruction
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from reconstruction import create_imposed_pdf, assemble_jsonl

# Mock OCR data for a single page
MOCK_OCR_DATA_PAGE_1 = {
    "elements": [
        {
            "type": "text",
            "content": "This is a test sentence.",
            "bbox": [100, 100, 400, 150]
        },
        {
            "type": "text",
            "content": "Another line of text.",
            "bbox": [100, 200, 350, 250]
        }
    ]
}

def test_create_imposed_pdf():
    """Tests the creation of a searchable PDF."""
    print("Testing searchable PDF creation...")
    
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    pdf_path = os.path.join(project_root, 'tests', '1702.00268v1_cut.pdf')
    output_path = "/tmp/imposed.pdf"

    assert os.path.exists(pdf_path), f"Test PDF not found at {pdf_path}"

    # For this test, we'll pretend the PDF has only one page and use the same mock data
    doc = fitz.open(pdf_path)
    num_pages = len(doc)
    doc.close()
    
    all_pages_data = [MOCK_OCR_DATA_PAGE_1] * num_pages

    create_imposed_pdf(pdf_path, all_pages_data, output_path)

    assert os.path.exists(output_path)

    # Verify that the output PDF contains the searchable text
    doc = fitz.open(output_path)
    page = doc.load_page(0)
    text = page.get_text("text")
    
    assert "This is a test sentence." in text
    assert "Another line of text." in text
    
    doc.close()
    print("Searchable PDF creation test passed.")

def test_assemble_jsonl():
    """Tests the aggregation of OCR data into a JSONL file."""
    print("\nTesting JSONL assembly...")
    output_path = "/tmp/ocr-output.jsonl"
    
    all_pages_data = [MOCK_OCR_DATA_PAGE_1, MOCK_OCR_DATA_PAGE_1] # 2 pages for testing

    assemble_jsonl(all_pages_data, output_path)

    assert os.path.exists(output_path)

    # Verify the contents of the JSONL file
    with open(output_path, 'r') as f:
        lines = f.readlines()
        assert len(lines) == 2
        
        line1_data = json.loads(lines[0])
        assert line1_data['page'] == 0
        assert len(line1_data['elements']) == 2

    print("JSONL assembly test passed.")

if __name__ == "__main__":
    test_create_imposed_pdf()
    test_assemble_jsonl()
