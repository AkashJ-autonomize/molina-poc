import base64
import io
from typing import List
from pdf2image import convert_from_path

def convert_pdf_to_base64_images(pdf_path: str) -> List[str]:
    """
    Converts a PDF file to a list of base64 encoded strings, one for each page.
    """
    images = convert_from_path(pdf_path, dpi=300)
    base64_images = []

    for img in images:
        buffered = io.BytesIO()
        img.save(buffered, format="JPEG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        base64_images.append(img_str)
    
    return base64_images
