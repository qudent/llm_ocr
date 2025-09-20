import os
import sys

# Add src directory to path to import utils
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from utils import pdf_to_image, load_api_key


def test_pdf_conversion():
    """Tests conversion of both sample PDFs to images."""
    print("Testing PDF conversion...")
    
    # Correctly resolve the path to the main project's 'tests' directory
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
    pdf1_path = os.path.join(project_root, 'tests', 'Piesebi_1948_cut.pdf')
    pdf2_path = os.path.join(project_root, 'tests', '1702.00268v1_cut.pdf')

    assert os.path.exists(pdf1_path), f"Test PDF not found at {pdf1_path}"
    assert os.path.exists(pdf2_path), f"Test PDF not found at {pdf2_path}"

    # Test Georgian PDF
    img1 = pdf_to_image(pdf1_path, page_num=0, dpi=150)
    assert img1.width > 0
    assert img1.height > 0
    print(f"Georgian PDF page 0 converted to image with size {img1.size}")

    # Test Math PDF
    img2 = pdf_to_image(pdf2_path, page_num=0, dpi=150)
    assert img2.width > 0
    assert img2.height > 0
    print(f"Math PDF page 0 converted to image with size {img2.size}")
    
    print("PDF conversion test passed.")

def test_api_key_loading():
    """Tests loading the API key."""
    print("\nTesting API key loading...")
    try:
        api_key = load_api_key()
        assert api_key is not None
        assert len(api_key) > 0
        print("API key loaded successfully.")
    except ValueError as e:
        print(f"API key loading failed: {e}")
        # This is not a failing condition in CI/CD if .env is not present
        pass

if __name__ == "__main__":
    test_pdf_conversion()
    test_api_key_loading()