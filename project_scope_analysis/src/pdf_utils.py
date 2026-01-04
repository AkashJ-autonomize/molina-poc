import base64
import io
from typing import List
from pdf2image import convert_from_path

def get_pdf_images(pdf_path: str, max_pages: int = 50) -> List[str]:
    """
    Convert first N pages of PDF to base64 encoded JPEGs.
    """
    images = convert_from_path(pdf_path, dpi=200) # 200 DPI is usually sufficient for Vision and saves tokens
    
    encoded_images = []
    for i, img in enumerate(images):
        if i >= max_pages:
            break
            
        buffered = io.BytesIO()
        img.save(buffered, format="JPEG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        encoded_images.append(img_str)
        
    return encoded_images
