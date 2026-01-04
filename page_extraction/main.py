import asyncio
import os
from src.pipeline import Pipeline

async def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_dir = os.path.join(os.path.dirname(base_dir), "sample")
    output_dir = os.path.join(base_dir, "output")
    pipeline = Pipeline()
    await pipeline.run(input_dir, output_dir)

if __name__ == "__main__":
    asyncio.run(main())
