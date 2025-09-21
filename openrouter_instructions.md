Awesome request. Here’s a tight, end-to-end recipe for using OpenRouter with Gemini 2.5 from Python via the async OpenAI client, forcing structured outputs and extracting bounding boxes from images.

⸻

1) Install + set up the async OpenAI client (pointed at OpenRouter)

pip install --upgrade openai pillow

# async_client.py
import os, base64, json, math
from pathlib import Path
from typing import List, TypedDict, Literal
from PIL import Image
from openai import AsyncOpenAI

OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

OpenRouter is OpenAI-SDK compatible; you just set base_url and your OpenRouter key.  ￼

⸻

2) Pick the model

On OpenRouter, Gemini 2.5 Pro’s slug is typically:

MODEL = "google/gemini-2.5-pro"

(You can confirm or choose other Gemini 2.5 variants on the model page.)  ￼

⸻

3) Send an image (URL or local file)

OpenRouter accepts “vision” inputs via messages[].content[] with type: "image_url" and either a public URL or a data: URL containing base64. It’s recommended to place your text prompt first, then the images.  ￼

def image_to_data_url(path: str) -> str:
    mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
    b64 = base64.b64encode(Path(path).read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{b64}"


⸻

4) Enforce structured outputs (JSON Schema)

OpenRouter supports OpenAI-style response_format: { type: "json_schema", json_schema: {...} } for compatible models. If a model doesn’t support it, the request will fail; you can set provider preferences to require this parameter.  ￼

We’ll ask for a strict JSON object containing an array of detections, where each detection includes:
	•	label (string)
	•	confidence (number 0–1)
	•	box_2d (array of four numbers [y0, x0, y1, x1]), normalized 0–1000 as per Google’s Gemini image-understanding docs (we’ll convert to pixels later).  ￼

⸻

5) Full async call that extracts boxes

class BoxResult(TypedDict):
    label: str
    confidence: float
    box_2d: List[float]  # [y0, x0, y1, x1] in 0..1000

class DetectionResult(TypedDict):
    detections: List[BoxResult]

bbox_schema = {
    "name": "bbox_schema",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "detections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string", "description": "Object class"},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "box_2d": {
                            "type": "array",
                            "minItems": 4, "maxItems": 4,
                            "items": {"type": "number"},
                            "description": "[y0, x0, y1, x1] normalized 0..1000"
                        },
                    },
                    "required": ["label", "box_2d"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["detections"],
        "additionalProperties": False,
    },
}

async def detect_bboxes_from_image(
    image_path: str,
    prompt: str = "Detect objects. Return boxes in the schema exactly."
) -> DetectionResult:
    # prepare local image as data URL
    data_url = image_to_data_url(image_path)

    # craft the messages: text first, image second (OpenRouter guidance)
    messages = [{
        "role": "user",
        "content": [
            {"type": "text", "text": (
                prompt
                + " Use normalized box_2d=[y0,x0,y1,x1] with 0..1000 coordinates. "
                + "Include a confidence in [0,1]. Respond ONLY per schema."
            )},
            {"type": "image_url", "image_url": {"url": data_url}},
        ],
    }]

    resp = await client.chat.completions.create(
        model=MODEL,
        messages=messages,
        # enforce structured outputs
        response_format={
            "type": "json_schema",
            "json_schema": bbox_schema,
        },
        # (optional) show up on OpenRouter leaderboards
        extra_headers={
            # these are optional attribution headers
            "HTTP-Referer": "https://your-app.example",
            "X-Title": "Your App Name",
        },
    )

    # OpenRouter returns Chat Completions-style responses
    content = resp.choices[0].message.content
    # content should already be validated JSON per schema
    return json.loads(content)

	•	Structured outputs parameter & usage: OpenRouter docs.  ￼
	•	Image payload shape & ordering: OpenRouter multimodal docs.  ￼

⸻

6) Convert normalized boxes → pixel coords

Gemini’s bounding boxes are [y0, x0, y1, x1] with each value in 0..1000. Convert to integer pixels using the original image size.  ￼

def normalized_to_pixels(box_2d: List[float], img_w: int, img_h: int):
    y0, x0, y1, x1 = box_2d
    # clamp defensively
    y0, x0, y1, x1 = [max(0, min(1000, v)) for v in (y0, x0, y1, x1)]
    # scale
    py0 = int(round(y0 / 1000 * img_h))
    px0 = int(round(x0 / 1000 * img_w))
    py1 = int(round(y1 / 1000 * img_h))
    px1 = int(round(x1 / 1000 * img_w))
    # ensure min<=max
    y0p, y1p = sorted((py0, py1))
    x0p, x1p = sorted((px0, px1))
    return (x0p, y0p, x1p, y1p)  # (left, top, right, bottom)


⸻

7) Put it together (run)

async def main():
    img_path = "example.jpg"
    detections = await detect_bboxes_from_image(img_path)

    w, h = Image.open(img_path).size
    pixel_boxes = []
    for det in detections["detections"]:
        (l, t, r, b) = normalized_to_pixels(det["box_2d"], w, h)
        pixel_boxes.append({**det, "box_pixels": [l, t, r, b]})

    print(json.dumps({"detections": pixel_boxes}, indent=2))

# If you're using asyncio directly:
# import asyncio; asyncio.run(main())


⸻

Notes, gotchas, and options
	•	Model support for structured outputs: OpenRouter supports response_format for some providers/models. If a provider on the route doesn’t support it, the call can fail. Check the model page and, if needed, enable provider preferences with require_parameters: true so your request only hits providers that honor response_format.  ￼
	•	Bounding boxes from Gemini: Google’s docs describe returning a list with box_2d normalized to 0..1000 (and sometimes masks). We used that convention here and enforced it with JSON Schema.  ￼
	•	Image ordering: Put text before images in the message content for the best parsing reliability on OpenRouter.  ￼
	•	Async client: AsyncOpenAI works with OpenRouter simply by setting base_url="https://openrouter.ai/api/v1".  ￼
	•	Alternative: Responses API. OpenRouter’s primary path is Chat Completions; they also list a “Responses API (alpha)”. If you prefer client.responses.create, check their Responses docs first—capabilities may differ per model/provider.  ￼

⸻

Quick test prompt you can try

When you call detect_bboxes_from_image(...), the prompt already instructs the model to detect objects and return only the schema. For narrow tasks (e.g., “only people and cars”), add that restriction to the prompt (the schema stays the same).

⸻

If you want, I can add a tiny helper to draw the pixel boxes back onto the image for visual verification.