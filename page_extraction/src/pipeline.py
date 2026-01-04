import os
import asyncio
from .config import Config
from .pdf_utils import convert_pdf_to_base64_images
from .vision_client import VisionClient
from .models import PDFExtractionResult, PageContent

class Pipeline:
    def __init__(self):
        self.vision_client = VisionClient()
        self.semaphore = asyncio.Semaphore(Config.MAX_CONCURRENCY)

    async def analyze_page_safe(self, img: str, page_num: int) -> PageContent:
        async with self.semaphore:
            print(f"  Starting analysis for page {page_num}...")
            try:
                return await self.vision_client.analyze_image(img, page_num)
            except Exception as e:
                print(f"  ERROR on page {page_num}: {e}")
                # Return a basic error placeholder to avoid breaking the whole list
                return PageContent(
                    page_number=page_num, 
                    summary=f"Error processing page: {str(e)}", 
                    sections=[]
                )

    async def process_pdf(self, file_path: str) -> PDFExtractionResult:
        filename = os.path.basename(file_path)
        print(f"Processing {filename}...")
        base64_images = convert_pdf_to_base64_images(file_path)
        tasks = []
        for i, img in enumerate(base64_images):
            page_num = i + 1
            tasks.append(self.analyze_page_safe(img, page_num))
        # Run all pages in parallel
        pages_content = await asyncio.gather(*tasks)
        # Sort by page number just in case (though gather preserves order)
        pages_content.sort(key=lambda x: x.page_number)
        return PDFExtractionResult(filename=filename, pages=pages_content)

    async def run(self, input_dir: str, output_dir: str):
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        files = [f for f in os.listdir(input_dir) if f.lower().endswith('.pdf')]
        for f in files:
            file_path = os.path.join(input_dir, f)
            result = await self.process_pdf(file_path)
            output_path = os.path.join(output_dir, f"{f}.json")
            with open(output_path, "w") as out_f:
                # Custom serializer on FormField handles value presence
                out_f.write(result.model_dump_json(indent=2, exclude_none=True))
            print(f"Saved results to {output_path}")
