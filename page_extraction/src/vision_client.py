from openai import AsyncAzureOpenAI
import json
from .config import Config
from .models import PageContent

class VisionClient:
    def __init__(self):
        self.client = AsyncAzureOpenAI(
            api_key=Config.AZURE_OPENAI_API_KEY,
            api_version=Config.AZURE_OPENAI_API_VERSION,
            azure_endpoint=Config.AZURE_OPENAI_ENDPOINT
        )

    async def analyze_image(self, base64_image: str, page_number: int) -> PageContent:
        schema = PageContent.model_json_schema()
        
        response = await self.client.chat.completions.create(
            model=Config.AZURE_DEPLOYMENT_NAME,
            messages=[
                {
                    "role": "system",
                    "content": f"You are an AI assistant that extracts data from forms. \n"
                               f"CRITICAL: Extract textual input fields, checkboxes, radio buttons, tables, and signatures. \n"
                               f"Do NOT extract instructional text. \n\n"
                               f"RULES:\n"
                               f"1. **Always provide a value**: For every field, set `value` to the content or null if empty.\n"
                               f"2. **Group Options**: Group checkbox/radio options under their question.\n"
                               f"3. **Checkboxes**: Use `is_selected` (true/false).\n"
                               f"4. **Signatures**: Use `is_signature` (true).\n"
                               f"5. **Handling Blurry/Illegible Text (CRITICAL)**:\n"
                               f"   - If text is too blurry to read with certainty, do not guess. Set `value` to null.\n"
                               f"   - Do not hallucinate content for messy inputs.\n\n"
                               f"6. **Strict Table Detection (CRITICAL)**:\n"
                               f"   - Extract as a `Table` ONLY if it is a grid with clear headers and MULTIPLE rows of similar data.\n"
                               f"   - **Do NOT** label simple boxed sections or lists as Tables. Use `fields` for those.\n"
                               f"   - Row Structure: For each table row, create a `FormField`.\n"
                               f"     - **label**: The text content of the CURRENT ROW'S FIRST COLUMN (The Row Key).\n"
                               f"     - **value**: null.\n"
                               f"     - **options**: A list of `FormField`s for the REMAINING columns.\n"
                               f"       - sub-field `label`: The Column Header.\n"
                               f"       - sub-field `value`: The cell content.\n\n"
                               f"Return valid JSON matching this schema:\n"
                               f"{json.dumps(schema, indent=2)}"
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Analyze this image of page {page_number}. Extract form data strictly. Do not mistake boxed layout sections for tables. Handle blurry text by setting value to null."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=4096,
            temperature=0.0
        )

        content = response.choices[0].message.content
        return PageContent.model_validate_json(content)