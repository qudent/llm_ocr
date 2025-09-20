import os
import sys
import json
from PIL import Image

# Add src directory to path to import processing
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from processing import create_output_structure, draw_overlay, extract_images

# Mock OCR data for testing
MOCK_OCR_DATA = {
    "elements": [
        {
            "type": "text",
            "content": "This is a text block.",
            "bbox": [100, 100, 300, 150]
        },
        {
            "type": "image",
            "description": "A sample image.",
            "bbox": [400, 200, 600, 400]
        }
    ]
}

def test_output_structure():
    """Tests the creation of the output directory structure."""
    print("Testing output structure creation...")
    output_dir = "/tmp/llm_ocr_test_output"
    pdf_path = "/path/to/some/file.pdf"
    pdf_output_dir = create_output_structure(output_dir, pdf_path)
    
    assert os.path.exists(os.path.join(pdf_output_dir, 'pages'))
    assert os.path.exists(os.path.join(pdf_output_dir, 'pictures'))
    print("Output structure test passed.")

def test_draw_overlay():
    """Tests drawing the OCR overlay on an image."""
    print("\nTesting overlay drawing...")
    # Create a dummy image
    img = Image.new('RGB', (1000, 1000), color = 'white')
    overlay_img = draw_overlay(img, MOCK_OCR_DATA)
    
    # Check if the image has been modified (this is a simple check)
    assert overlay_img is not None
    assert overlay_img.size == img.size
    # A more robust test would check pixel colors, but this is a good start
    print("Overlay drawing test passed.")

def test_extract_images():
    """Tests extracting images from a page."""
    print("\nTesting image extraction...")
    img = Image.new('RGB', (1000, 1000), color = 'white')
    output_dir = "/tmp/llm_ocr_test_output/file/pictures"
    os.makedirs(output_dir, exist_ok=True)
    
    extract_images(img, MOCK_OCR_DATA, output_dir)
    
    extracted_file = os.path.join(output_dir, 'picture-1.png')
    assert os.path.exists(extracted_file)
    print("Image extraction test passed.")

if __name__ == "__main__":
    test_output_structure()
    test_draw_overlay()
    test_extract_images()
