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
async def get_structured_ocr(image: Image.Image) -> dict:
    """Sends an image to Gemini for OCR and structure analysis."""
    
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    json_data = {
        "model": "google/gemini-2.5-pro",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": '''Analyze this page image and return a single JSON object containing a key "elements". 
                        The value should be an array of objects, where each object represents a distinct element on the page. 
                        Preserve the reading order.
                        - For text blocks, use `{"type": "text", "content": "...", "box_2d": [x1, y1, x2, y2]}`. 
                        - For mathematical formulas, use `{"type": "image", "description": "<LaTeX_representation>", "box_2d": [x1, y1, x2, y2]}`. The LaTeX must be precise.
                        - For figures or complex diagrams, use `{"type": "image", "description": "<Detailed_description_of_the_figure>", "box_2d": [x1, y1, x2, y2]}`. The description must be exhaustive, aiming to reproduce the information in the figure entirely. It must include transcription of all text and symbols contained within the figure.
                        The bounding box coordinates must be normalized from 0 to 1000.
                        IMPORTANT: The output MUST be a single, valid JSON object. Pay careful attention to escaping backslashes (e.g., `\\` for a single backslash in LaTeX) to avoid errors.'''
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_base64}"
                        }
                    }
                ]
            }
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "ocr_schema",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "elements": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "type": {
                                        "type": "string",
                                        "enum": ["text", "image"]
                                    },
                                    "box_2d": {
                                        "type": "array",
                                        "items": {"type": "number"}
                                    },
                                    "content": {"type": "string"},
                                    "description": {"type": "string"}
                                },
                                "required": ["type", "box_2d"]
                            }
                        }
                    },
                    "required": ["elements"]
                }
            }
        },
        "temperature": 0.1
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(API_URL, headers=headers, json=json_data)
        response.raise_for_status()
        return response.json()

@backoff.on_exception(backoff.expo, httpx.RequestError, max_tries=3)
async def get_markdown_from_ocr(image: Image.Image, ocr_data: dict) -> str:
    """Uses the initial OCR data and the image to generate a clean Markdown document."""
    
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

    # Prepare the OCR data as a string for the prompt
    ocr_text_elements = []
    for element in ocr_data.get('elements', []):
        if element.get('type') == 'text':
            ocr_text_elements.append(element.get('content', ''))
        elif element.get('type') == 'image':
            # Placeholder for images that will be extracted later
            ocr_text_elements.append(f"[Image: {element.get('description', 'No description')}]")
    
    ocr_content = "\n".join(ocr_text_elements)

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    json_data = {
        "model": "google/gemini-2.5-pro",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_base64}"
                        }
                    },
                    {
                        "type": "text",
                        "text": f'''The following text and image descriptions were extracted from the attached image. 
                        Please reconstruct the original page content in a clean, well-formatted Markdown document.
                        Preserve the original structure, headings, lists, and paragraphs.
                        Extracted Content:\n{ocr_content}'''
                    }
                ]
            }
        ],
        "temperature": 0.1,
        "max_tokens": 4096
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(API_URL, headers=headers, json=json_data)
        response.raise_for_status()
        
        # Extract the markdown content from the response
        return response.json()