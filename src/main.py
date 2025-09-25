
import os
import asyncio
import click
import json
from tqdm import tqdm

from src.utils import pdf_to_image
from src.client import get_ocr_and_markdown
from src.processing import create_output_structure, draw_overlay, extract_images
from src.reconstruction import create_imposed_pdf, assemble_jsonl

async def process_page(pdf_path, page_num, output_dir, quality_check):
    """Processes a single page of a PDF."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Convert PDF page to image
            image = pdf_to_image(pdf_path, page_num)

            # Get structured OCR and markdown in a single call
            api_response = await get_ocr_and_markdown(image)
            
            if not api_response or 'choices' not in api_response or not api_response['choices']:
                raise ValueError("Invalid API response structure")

            content_string = api_response['choices'][0]['message']['content']
            
            if not content_string:
                raise ValueError("API returned empty content string")

            combined_data = json.loads(content_string)
            ocr_data = combined_data.get('elements')
            markdown = combined_data.get('markdown')

            if ocr_data is None or markdown is None:
                raise ValueError("Missing 'elements' or 'markdown' in JSON response")

            # Add page number for sorting later
            ocr_data_dict = {'elements': ocr_data, 'page_num': page_num}

            page_output_dir = os.path.join(output_dir, 'pages')
            
            # Save markdown
            with open(os.path.join(page_output_dir, f'page_{page_num + 1}.md'), 'w') as f:
                f.write(markdown)

            # Quality check: save overlay image
            if quality_check:
                overlay_image = draw_overlay(image, ocr_data_dict)
                overlay_image.save(os.path.join(page_output_dir, f'page_{page_num + 1}_overlay.png'))

            # Extract images
            pictures_output_dir = os.path.join(output_dir, 'pictures')
            extract_images(image, ocr_data_dict, pictures_output_dir)
            
            # Aggregate token usage
            usage = api_response.get('usage', {'prompt_tokens': 0, 'completion_tokens': 0})

            return ocr_data_dict, usage

        except (json.JSONDecodeError, ValueError, AttributeError) as e:
            click.echo(f"Attempt {attempt + 1}/{max_retries} failed for page {page_num + 1}: {e}", err=True)
            if attempt + 1 == max_retries:
                click.echo(f"Final attempt failed for page {page_num + 1}.", err=True)
                if 'api_response' in locals():
                    click.echo(f"Full API Response: {api_response}", err=True)
                return None, None
            await asyncio.sleep(2 ** attempt) # Exponential backoff

    return None, None

def display_cost_summary(total_tokens, num_pages):
    """Calculates and displays the estimated cost."""
    # TODO: Replace with up-to-date pricing for qwen/qwen3-vl-235b-a22b-instruct.
    cost_per_million_input = 0.25
    cost_per_million_output = 0.75

    input_tokens = total_tokens['prompt_tokens']
    output_tokens = total_tokens['completion_tokens']

    input_cost = (input_tokens / 1_000_000) * cost_per_million_input
    output_cost = (output_tokens / 1_000_000) * cost_per_million_output
    total_cost = input_cost + output_cost

    click.echo("\n--- Cost Estimation ---")
    click.echo(f"Model: qwen/qwen3-vl-235b-a22b-instruct")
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
