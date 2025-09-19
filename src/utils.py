import os
import fitz  # PyMuPDF
from dotenv import load_dotenv

def load_api_key():
    """Loads the OPENROUTER_API_KEY from .env or environment variables."""
    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not found in .env or environment variables.")
    return api_key

def pdf_to_image(pdf_path: str, page_num: int, dpi: int = 300):
    """Converts a specific page of a PDF to a PNG image.

    Args:
        pdf_path: The path to the PDF file.
        page_num: The page number to convert (0-indexed).
        dpi: The resolution to render the image at.

    Returns:
        A Pillow Image object.
    """
    doc = fitz.open(pdf_path)
    if page_num < 0 or page_num >= len(doc):
        raise ValueError(f"Invalid page number: {page_num}. PDF has {len(doc)} pages.")
    
    page = doc.load_page(page_num)
    pix = page.get_pixmap(dpi=dpi)
    doc.close()
    
    # Create a Pillow Image from the pixmap
    from PIL import Image
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    return img
