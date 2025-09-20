import os
import sys
import asyncio

import json

# Add src directory to path to import client and utils
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from client import get_structured_ocr, get_markdown_from_ocr
from utils import pdf_to_image # Temporarily copied for testing

async def main():
    """Main function to run the async test."""
    print("Testing API client...")

    # Path to the math PDF
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    pdf_path = os.path.join(project_root, 'tests', '1702.00268v1_cut.pdf')

    assert os.path.exists(pdf_path), f"Test PDF not found at {pdf_path}"

    # Convert the first page to an image
    print(f"Converting page 0 of {os.path.basename(pdf_path)} to an image...")
    image = pdf_to_image(pdf_path, page_num=0, dpi=150)

    # Call the OCR function
    print("Sending image to Gemini for OCR... (This may take a moment)")
    try:
        api_response = await get_structured_ocr(image)
        
        assert isinstance(api_response, dict)
        # The JSON is now in a string in the content, need to parse it
        content_string = api_response['choices'][0]['message']['content']
        
        # When response_format is used, the content is the JSON object itself,
        # but it's returned as a string representation of the object.
        ocr_result = json.loads(content_string)

        assert 'elements' in ocr_result
        
        print("Successfully received and parsed structured OCR response.")

        # Now test the markdown generation
        print("Generating Markdown from OCR data...")
        markdown_response = await get_markdown_from_ocr(image, ocr_result)
        
        assert isinstance(markdown_response, dict)
        # The markdown content is in the 'content' of the first choice's message
        markdown_output = markdown_response['choices'][0]['message']['content']

        assert isinstance(markdown_output, str)
        assert len(markdown_output) > 0
        
        print("Successfully generated Markdown.")
        # Optional: Print the markdown for manual inspection
        # print("\n--- Generated Markdown ---\n")
        # print(markdown_output)
        # print("\n--------------------------\n")


    except Exception as e:
        print(f"An error occurred during the API call: {e}")
        if hasattr(e, 'response'):
            print("Response content:", e.response.text)
        assert False, "API call failed"

    print("\nAPI client test passed.")

if __name__ == "__main__":
    asyncio.run(main())
