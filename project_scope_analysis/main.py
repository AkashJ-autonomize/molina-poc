import asyncio
import os
import json
from src.client import VisionClient
from src.pdf_utils import get_pdf_images

async def process_file(client: VisionClient, pdf_path: str, output_dir: str):
    filename = os.path.basename(pdf_path)
    print(f"Processing {filename}...")

    try:
        # 1. Convert to images (All pages)
        images = get_pdf_images(pdf_path, max_pages=50)
        print(f"  - Converted {len(images)} pages.")

        # 2. Analyze
        document_analysis, token_usage, elapsed_time = await client.analyze_document_packet(images)
        print(f"  - Analysis completed in {elapsed_time:.2f} seconds")
        print(f"  - Token usage: {token_usage}")

        # 3. Save
        output_path = os.path.join(output_dir, f"{filename}.json")
        
        # Create a combined output with both the analysis and metadata
        output_data = {
            "document_analysis": document_analysis.model_dump(exclude_none=True),
            "metadata": {
                "token_usage": token_usage,
                "elapsed_time": elapsed_time,
                "page_count": len(images)
            }
        }
        
        with open(output_path, "w") as f:
            json.dump(output_data, f, indent=2, default=str)
        print(f"  - Saved to {output_path}")

    except Exception as e:
        print(f"  - Error processing {filename}: {e}")

async def main():
    # Setup paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    # Assuming samples are in the parent project's sample/ dir
    sample_dir = os.path.join(os.path.dirname(base_dir), "sample")
    output_dir = os.path.join(base_dir, "output")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    client = VisionClient()

    files = [f for f in os.listdir(sample_dir) if f.endswith(".pdf")]

    # Run sequentially to avoid rate limits with massive payloads
    for f in files:
        await process_file(client, os.path.join(sample_dir, f), output_dir)

if __name__ == "__main__":
    asyncio.run(main())
 