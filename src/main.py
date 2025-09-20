
import os
import asyncio
import click
import json
from tqdm import tqdm

from src.utils import pdf_to_image
from src.client import get_structured_ocr, get_markdown_from_ocr
from src.processing import create_output_structure, draw_overlay, extract_images
from src.reconstruction import create_imposed_pdf, assemble_jsonl

async def process_page(pdf_path, page_num, output_dir, quality_check):
    """Processes a single page of a PDF."""
    try:
        # Convert PDF page to image
        image = pdf_to_image(pdf_path, page_num)

        # Get structured OCR data
        api_response = await get_structured_ocr(image)
        
        # The JSON is in a string in the content, need to parse it
        content_string = api_response['choices'][0]['message']['content']
        # Clean up the string in case it's wrapped in markdown backticks
        if content_string.startswith("```json"):
            content_string = content_string[7:-4]
        
        ocr_data = json.loads(content_string)


        # Get markdown from OCR data
        markdown = await get_markdown_from_ocr(image, ocr_data)

        page_output_dir = os.path.join(output_dir, 'pages')
        
        # Save markdown
        with open(os.path.join(page_output_dir, f'page_{page_num + 1}.md'), 'w') as f:
            f.write(markdown)

        # Quality check: save overlay image
        if quality_check:
            overlay_image = draw_overlay(image, ocr_data)
            overlay_image.save(os.path.join(page_output_dir, f'page_{page_num + 1}_overlay.png'))

        # Extract images
        pictures_output_dir = os.path.join(output_dir, 'pictures')
        extract_images(image, ocr_data, pictures_output_dir)

        # Add page number for sorting later
        ocr_data['page_num'] = page_num
        return ocr_data
    except Exception as e:
        click.echo(f"Error processing page {page_num + 1}: {e}", err=True)
        return None

async def main_async(pdf_path, output_dir, quality_check):
    """Main async function to process the PDF."""
    if not output_dir:
        output_dir = os.path.join(os.getcwd(), 'output')
    
    pdf_output_dir = create_output_structure(output_dir, pdf_path)

    import fitz
    doc = fitz.open(pdf_path)
    num_pages = len(doc)
    doc.close()

    tasks = [process_page(pdf_path, i, pdf_output_dir, quality_check) for i in range(num_pages)]
    
    all_pages_ocr_data = []
    with tqdm(total=num_pages, desc="Processing pages") as pbar:
        for future in asyncio.as_completed(tasks):
            result = await future
            if result:
                all_pages_ocr_data.append(result)
            pbar.update(1)

    # Sort pages by page number
    all_pages_ocr_data.sort(key=lambda x: x.get('page_num', 0))

    # Assemble final JSONL
    assemble_jsonl(all_pages_ocr_data, os.path.join(pdf_output_dir, 'ocr-data.jsonl'))

    # Create searchable PDF
    create_imposed_pdf(pdf_path, all_pages_ocr_data, os.path.join(pdf_output_dir, 'imposed.pdf'))

    click.echo(f"Processing complete. Output saved to: {pdf_output_dir}")

@click.command()
@click.argument('pdf_path', type=click.Path(exists=True))
@click.option('--output-dir', '-o', type=click.Path(), help="The directory to save the output.")
@click.option('--quality-check', '-q', is_flag=True, help="Generate overlay images for quality checking.")
def cli(pdf_path, output_dir, quality_check):
    """Processes a PDF file with LLM-based OCR."""
    asyncio.run(main_async(pdf_path, output_dir, quality_check))

if __name__ == '__main__':
    cli()
