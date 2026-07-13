import base64
import io
import warnings
from pypdf import PdfReader

# DESIGN INTENT: This module safely converts binary document formats (like PDF) into 
# clean text before it hits the LLM. 
# Why separate it? The LLM API charges by the token. Pushing raw binary or images 
# directly into the multimodal LLM is expensive and prone to OCR hallucinations. 
# Standardizing to text here makes the extraction agent faster, cheaper, and more predictable.

def parse_document(base64_content: str, filename: str) -> str:
    """
    Parses a document from base64 content based on its file extension.
    Returns the extracted text.
    """
    try:
        file_bytes = base64.b64decode(base64_content)
    except Exception as e:
        raise ValueError(f"Failed to decode base64 content: {e}")

    ext = filename.lower().split('.')[-1]
    
    if ext == 'pdf':
        return _parse_pdf(file_bytes, filename)
    elif ext in ['txt', 'md', 'csv']:
        try:
            return file_bytes.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError(f"Could not decode {filename} as UTF-8 text.")
    else:
        raise ValueError(f"Unsupported file extension: .{ext}")

def _parse_pdf(file_bytes: bytes, filename: str) -> str:
    # Use io.BytesIO to treat the bytes as a file object
    pdf_file = io.BytesIO(file_bytes)
    
    try:
        reader = PdfReader(pdf_file)
        text_pages = []
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_pages.append(page_text.strip())
        
        full_text = "\n\n--- Page Break ---\n\n".join(text_pages).strip()
        
        # CRITICAL BEHAVIOR: Graceful visible failure if the PDF has no extractable text.
        # If we silently returned empty string "", the Assessor would legally see "no evidence"
        # and rule UNSUBSTANTIATED. By returning a loud error string, the Assessor sees the 
        # explicit failure and the Reviewer can flag it. (OCR is out of scope).
        if not full_text:
            return f"[ERROR: No extractable text found in '{filename}' — possibly a scanned document or image-based PDF. OCR is out of scope for this pipeline.]"
            
        return full_text
    except Exception as e:
        raise ValueError(f"Failed to parse PDF {filename}: {e}")
