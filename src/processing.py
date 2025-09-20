import os
from PIL import Image, ImageDraw, ImageFont

def create_output_structure(output_dir: str, pdf_path: str) -> str:
    """Creates the output directory structure for a given PDF.

    Args:
        output_dir: The root output directory.
        pdf_path: The path to the input PDF.

    Returns:
        The path to the specific output directory for the PDF.
    """
    pdf_filename = os.path.basename(pdf_path)
    pdf_name, _ = os.path.splitext(pdf_filename)
    pdf_output_dir = os.path.join(output_dir, pdf_name)
    os.makedirs(os.path.join(pdf_output_dir, 'pages'), exist_ok=True)
    os.makedirs(os.path.join(pdf_output_dir, 'pictures'), exist_ok=True)
    return pdf_output_dir

def draw_overlay(image: Image.Image, ocr_data: dict) -> Image.Image:
    """Draws bounding boxes from OCR data onto an image.

    Args:
        image: The original image.
        ocr_data: The structured OCR data.

    Returns:
        A new image with the bounding boxes drawn.
    """
    overlay_image = image.copy()
    draw = ImageDraw.Draw(overlay_image, 'RGBA')
    
    try:
        # Use a default font
        font = ImageFont.load_default()
    except IOError:
        # Fallback if default font is not found
        font = ImageFont.truetype("sans-serif.ttf", 10)


    for element in ocr_data.get('elements', []):
        bbox = element.get('bbox')
        if not bbox or len(bbox) != 4:
            continue

        # Denormalize bbox from 0-1000 to image dimensions
        x1 = (bbox[0] / 1000) * image.width
        y1 = (bbox[1] / 1000) * image.height
        x2 = (bbox[2] / 1000) * image.width
        y2 = (bbox[3] / 1000) * image.height

        element_type = element.get('type', 'text')
        color = (255, 0, 0, 128)  # Red for text
        label = "Type: text"
        if element_type == 'image':
            color = (0, 0, 255, 128)  # Blue for images
            description = element.get('description', 'No description')
            label = f"Type: image\nDesc: {description[:30]}..."


        draw.rectangle([x1, y1, x2, y2], outline=color, fill=color)
        # Add a label
        draw.text((x1 + 5, y1 + 5), label, fill="black", font=font)


    return overlay_image

def extract_images(image: Image.Image, ocr_data: dict, output_dir: str):
    """Extracts image elements from the page based on OCR data.

    Args:
        image: The original page image.
        ocr_data: The structured OCR data.
        output_dir: The directory to save the extracted images.
    """
    image_count = 0
    for element in ocr_data.get('elements', []):
        if element.get('type') == 'image':
            bbox = element.get('bbox')
            if not bbox or len(bbox) != 4:
                continue

            # Denormalize bbox
            x1 = (bbox[0] / 1000) * image.width
            y1 = (bbox[1] / 1000) * image.height
            x2 = (bbox[2] / 1000) * image.width
            y2 = (bbox[3] / 1000) * image.height

            # Crop and save the image
            cropped_image = image.crop((x1, y1, x2, y2))
            image_count += 1
            cropped_image.save(os.path.join(output_dir, f'picture-{image_count}.png'))
