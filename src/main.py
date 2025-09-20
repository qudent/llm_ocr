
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
        api_response_ocr = await get_structured_ocr(image)
        
        if not api_response_ocr or 'choices' not in api_response_ocr or not api_response_ocr['choices']:
            click.echo(f"Error: Invalid API response for page {page_num + 1}", err=True)
            return None, None

        # The JSON is in a string in the content, need to parse it
        content_string = api_response_ocr['choices'][0]['message']['content']
        # Clean up the string in case it's wrapped in markdown backticks
        if content_string.startswith("```json"):
            content_string = content_string[7:-4]
        
        try:
            ocr_data = json.loads(content_string)
        except json.JSONDecodeError as e:
            click.echo(f"Error decoding JSON for page {page_num + 1}: {e}", err=True)
            click.echo(f"Problematic string: {content_string[:200]}...", err=True)
            return None, None


        # Get markdown from OCR data
        api_response_md = await get_markdown_from_ocr(image, ocr_data)
        markdown = api_response_md['choices'][0]['message']['content']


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
        
        # Aggregate token usage
        usage_ocr = api_response_ocr.get('usage', {'prompt_tokens': 0, 'completion_tokens': 0})
        usage_md = api_response_md.get('usage', {'prompt_tokens': 0, 'completion_tokens': 0})
        total_usage = {
            'prompt_tokens': usage_ocr['prompt_tokens'] + usage_md['prompt_tokens'],
            'completion_tokens': usage_ocr['completion_tokens'] + usage_md['completion_tokens']
        }

        return ocr_data, total_usage
    except Exception as e:
        click.echo(f"An unexpected error occurred processing page {page_num + 1}: {e}", err=True)
        return None, None

def display_cost_summary(total_tokens, num_pages):
    """Calculates and displays the estimated cost."""
    # Pricing for google/gemini-2.5-pro as of Sep 2025
    cost_per_million_input = 1.25
    cost_per_million_output = 10.00

    input_tokens = total_tokens['prompt_tokens']
    output_tokens = total_tokens['completion_tokens']

    input_cost = (input_tokens / 1_000_000) * cost_per_million_input
    output_cost = (output_tokens / 1_000_000) * cost_per_million_output
    total_cost = input_cost + output_cost

    click.echo("\n--- Cost Estimation ---")
    click.echo(f"Model: google/gemini-2.5-pro")
    click.echo(f"Pages processed: {num_pages}")
    click.echo(f"Total Input Tokens:  {input_tokens:,}")
    click.echo(f"Total Output Tokens: {output_tokens:,}")
    click.echo(f"Estimated Cost:      ${total_cost:.4f}")
    click.echo("-----------------------")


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
    total_tokens = {'prompt_tokens': 0, 'completion_tokens': 0}

    with tqdm(total=num_pages, desc="Processing pages") as pbar:
        for future in asyncio.as_completed(tasks):
            ocr_data, usage = await future
            if ocr_data and usage:
                all_pages_ocr_data.append(ocr_data)
                total_tokens['prompt_tokens'] += usage['prompt_tokens']
                total_tokens['completion_tokens'] += usage['completion_tokens']
            pbar.update(1)

    # Sort pages by page number
    all_pages_ocr_data.sort(key=lambda x: x.get('page_num', 0))

    # Assemble final JSONL
    assemble_jsonl(all_pages_ocr_data, os.path.join(pdf_output_dir, 'ocr-data.jsonl'))

    # Create searchable PDF if all pages were processed successfully
    if len(all_pages_ocr_data) == num_pages:
        create_imposed_pdf(pdf_path, all_pages_ocr_data, os.path.join(pdf_output_dir, 'imposed.pdf'))
    else:
        click.echo("\nWarning: Not all pages were processed successfully. The searchable PDF was not created.", err=True)


    click.echo(f"\nProcessing complete. Output saved to: {pdf_output_dir}")
    
    display_cost_summary(total_tokens, len(all_pages_ocr_data))

@click.command()
@click.argument('pdf_path', type=click.Path(exists=True))
@click.option('--output-dir', '-o', type=click.Path(), help="The directory to save the output.")
@click.option('--quality-check', '-q', is_flag=True, help="Generate overlay images for quality checking.")
def cli(pdf_path, output_dir, quality_check):
    """Processes a PDF file with LLM-based OCR."""
    asyncio.run(main_async(pdf_path, output_dir, quality_check))

if __name__ == '__main__':
    cli()
