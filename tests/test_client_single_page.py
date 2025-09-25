"""Qwen integration test that processes only page 0 of the math fixture PDF."""

import os
import sys
import asyncio
import json
from PIL import Image

# Add src directory to path to import client and utils
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from client import get_ocr_and_markdown
from utils import pdf_to_image

async def _run_single_page_test() -> None:
    """Run the single-page Qwen client integration check."""
    print("Testing API client with single-page Qwen query...")

    # Path to the math PDF
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    pdf_path = os.path.join(project_root, 'tests', '1702.00268v1_cut.pdf')

    assert os.path.exists(pdf_path), f"Test PDF not found at {pdf_path}"

    # Convert the first page to an image
    print(f"Converting page 0 of {os.path.basename(pdf_path)} to an image...")
    image = pdf_to_image(pdf_path, page_num=0, dpi=150)

    # Call the combined OCR and Markdown function
    print("Sending image to Qwen3 VL 235B A22B Instruct for combined OCR and Markdown... (This may take a moment)")
    max_retries = 3
    for attempt in range(max_retries):
        try:
            api_response = await get_ocr_and_markdown(image)
            
            assert isinstance(api_response, dict)
            
            content_string = api_response['choices'][0]['message']['content']
            if not content_string:
                raise ValueError("API returned empty content string")

            combined_result = json.loads(content_string)

            assert 'elements' in combined_result
            assert 'markdown' in combined_result
            
            assert isinstance(combined_result['elements'], list)
            assert isinstance(combined_result['markdown'], str)
            assert len(combined_result['markdown']) > 0
            
            print("Successfully received and parsed combined OCR and Markdown response.")
            # If successful, break the loop
            break

        except (AssertionError, json.JSONDecodeError, ValueError) as e:
            print(f"Attempt {attempt + 1}/{max_retries} failed: {e}")
            if attempt + 1 == max_retries:
                print(f"An error occurred during the API call: {e}")
                if 'api_response' in locals() and hasattr(api_response, 'text'):
                    print("Response content:", api_response.text)
                assert False, "API call failed after multiple retries"
            await asyncio.sleep(2 ** attempt) # Exponential backoff

    print("\nAPI client single-page test passed.")


def run_single_page_test() -> None:
    """Entry point used by the aggregated test suite."""
    asyncio.run(_run_single_page_test())


async def main():
    """Retained CLI entry point for direct execution."""
    await _run_single_page_test()

if __name__ == "__main__":
    asyncio.run(main())
