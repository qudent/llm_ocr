
import httpx
import backoff
import base64
import io
from PIL import Image

# Assuming load_api_key is available from a utils module once merged
# For now, we will define it here for isolated development
import os
from dotenv import load_dotenv

def load_api_key():
    """Loads the OPENROUTER_API_KEY from .env or environment variables."""
    # Go up three levels from src to the project root to find the .env file
    dotenv_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env')
    load_dotenv(dotenv_path=dotenv_path)
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not found. Make sure it's in your .env file.")
    return api_key

API_KEY = load_api_key()
API_URL = "https://openrouter.ai/api/v1/chat/completions"

@backoff.on_exception(backoff.expo, httpx.RequestError, max_tries=5)
async def get_ocr_and_markdown(image: Image.Image) -> dict:
    """
    Sends an image to Gemini for both OCR structure analysis and Markdown reconstruction
    in a single query.
    """
    
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = '''Analyze this page image and return a single JSON object with two keys: "elements" and "markdown".
- The "elements" key should contain an array of objects, where each object represents a distinct element on the page in reading order.
  - For text blocks, use `{"type": "text", "content": "...", "box_2d": [x1, y1, x2, y2]}`.
  - For figures or formulas, use `{"type": "image", "description": "<Detailed_description_or_LaTeX>", "box_2d": [x1, y1, x2, y2]}`. The description must be exhaustive.
  - Bounding box coordinates must be normalized from 0 to 1000.
- The "markdown" key should contain a single string with the full, reconstructed Markdown content of the page.
IMPORTANT: The output MUST be a single, valid JSON object conforming to the schema. Pay careful attention to escaping backslashes (e.g., `\\` for LaTeX).'''

    schema = {
        "name": "ocr_and_markdown_schema",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "elements": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {"type": "string", "enum": ["text", "image"]},
                            "box_2d": {"type": "array", "items": {"type": "number"}},
                            "content": {"type": "string"},
                            "description": {"type": "string"}
                        },
                        "required": ["type", "box_2d"]
                    }
                },
                "markdown": {
                    "type": "string",
                    "description": "Full reconstructed Markdown content of the page."
                }
            },
            "required": ["elements", "markdown"]
        }
    }

    json_data = {
        "model": "google/gemini-2.5-pro",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_base64}"}}
                ]
            }
        ],
        "response_format": {"type": "json_schema", "json_schema": schema},
        "temperature": 0.1
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(API_URL, headers=headers, json=json_data)
        response.raise_for_status()
        return response.json()
