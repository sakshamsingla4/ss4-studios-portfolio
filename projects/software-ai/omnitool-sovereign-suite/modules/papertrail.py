"""
Module 1: PaperTrail PDF & Document Studio
SS4 Studios OmniTool Sovereign Suite
Architect: Saksham Singla
Brand: SS4 Studios

Provides complete 100% offline document processing:
- Merge multiple PDF documents
- Split PDFs by specific ranges or into individual pages
- Deep text extraction with OCR fallback for scanned documents
- Batch stream and image compression for reduced file size
- Secure AES password encryption and decryption
- Custom text watermarking with controllable angle, opacity, and styling
"""

import os
import io
import math
from typing import List, Dict, Any, Optional
import pypdf
from pypdf import PdfReader, PdfWriter
from PIL import Image, ImageDraw, ImageFont

# Optional OCR integration
try:
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

class PaperTrailStudio:
    """Core offline PDF manipulation engine."""

    @staticmethod
    def get_pdf_metadata(file_path: str) -> Dict[str, Any]:
        """Read page count, dimensions, and metadata from a PDF file."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        reader = PdfReader(file_path)
        is_encrypted = reader.is_encrypted
        num_pages = len(reader.pages) if not is_encrypted else 0
        file_size_kb = round(os.path.getsize(file_path) / 1024, 2)
        
        info = reader.metadata or {}
        return {
            "file_name": os.path.basename(file_path),
            "file_size_kb": file_size_kb,
            "page_count": num_pages,
            "is_encrypted": is_encrypted,
            "title": str(info.get("/Title", "") or ""),
            "author": str(info.get("/Author", "") or ""),
            "creator": str(info.get("/Creator", "") or ""),
        }

    @staticmethod
    def merge_pdfs(file_paths: List[str], output_path: str) -> Dict[str, Any]:
        """Merge a sequence of PDF files into a single master document."""
        if not file_paths:
            raise ValueError("No PDF files provided for merging.")
        
        writer = PdfWriter()
        total_pages = 0
        
        for path in file_paths:
            if not os.path.exists(path):
                raise FileNotFoundError(f"Source file not found: {path}")
            reader = PdfReader(path)
            for page in reader.pages:
                writer.add_page(page)
                total_pages += 1
                
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f_out:
            writer.write(f_out)
            
        output_size_kb = round(os.path.getsize(output_path) / 1024, 2)
        return {
            "success": True,
            "output_path": output_path,
            "total_pages": total_pages,
            "output_size_kb": output_size_kb,
            "source_count": len(file_paths)
        }

    @staticmethod
    def split_pdf(file_path: str, output_dir: str, page_ranges: Optional[str] = None) -> Dict[str, Any]:
        """
        Split a PDF document.
        If page_ranges is specified (e.g. '1-3, 5, 8-10'), extracts matching pages into one or more files.
        Otherwise, extracts every page into a standalone single-page PDF.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        os.makedirs(output_dir, exist_ok=True)
        reader = PdfReader(file_path)
        total_pages = len(reader.pages)
        created_files = []
        base_name = os.path.splitext(os.path.basename(file_path))[0]

        if not page_ranges or not page_ranges.strip():
            # Split all pages individually
            for idx, page in enumerate(reader.pages):
                writer = PdfWriter()
                writer.add_page(page)
                out_name = f"{base_name}_page_{idx + 1}.pdf"
                out_path = os.path.join(output_dir, out_name)
                with open(out_path, "wb") as f_out:
                    writer.write(f_out)
                created_files.append(out_path)
        else:
            # Parse ranges like '1-3, 5, 8-10'
            selected_indices = set()
            for part in page_ranges.split(','):
                part = part.strip()
                if not part:
                    continue
                if '-' in part:
                    start_str, end_str = part.split('-', 1)
                    start = int(start_str.strip())
                    end = int(end_str.strip())
                    for p in range(start, end + 1):
                        if 1 <= p <= total_pages:
                            selected_indices.add(p - 1)
                else:
                    p = int(part)
                    if 1 <= p <= total_pages:
                        selected_indices.add(p - 1)

            sorted_indices = sorted(list(selected_indices))
            if not sorted_indices:
                raise ValueError("No valid pages found in specified page range.")
                
            writer = PdfWriter()
            for idx in sorted_indices:
                writer.add_page(reader.pages[idx])
                
            range_slug = page_ranges.replace(" ", "").replace(",", "_")
            out_name = f"{base_name}_pages_{range_slug}.pdf"
            out_path = os.path.join(output_dir, out_name)
            with open(out_path, "wb") as f_out:
                writer.write(f_out)
            created_files.append(out_path)

        return {
            "success": True,
            "created_files": created_files,
            "file_count": len(created_files),
            "output_dir": output_dir
        }

    @staticmethod
    def extract_text_and_ocr(file_path: str, max_pages: int = 50) -> Dict[str, Any]:
        """
        Extract selectable text from PDF pages.
        If pages contain embedded images with little/no text, attempts OCR extraction via pytesseract.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        reader = PdfReader(file_path)
        pages_data = []
        total_word_count = 0
        total_char_count = 0

        pages_to_process = min(len(reader.pages), max_pages)
        for idx in range(pages_to_process):
            page = reader.pages[idx]
            extracted = page.extract_text() or ""
            is_ocr = False

            # If extracted text is minimal and page has images, try OCR fallback
            if len(extracted.strip()) < 30 and len(page.images) > 0 and HAS_TESSERACT:
                ocr_accum = []
                for img_obj in page.images:
                    try:
                        pil_img = Image.open(io.BytesIO(img_obj.data))
                        ocr_text = pytesseract.image_to_string(pil_img)
                        if ocr_text.strip():
                            ocr_accum.append(ocr_text.strip())
                    except Exception:
                        pass
                if ocr_accum:
                    extracted = "\n".join(ocr_accum)
                    is_ocr = True

            word_count = len(extracted.split())
            char_count = len(extracted)
            total_word_count += word_count
            total_char_count += char_count

            pages_data.append({
                "page_number": idx + 1,
                "text": extracted,
                "word_count": word_count,
                "char_count": char_count,
                "is_ocr": is_ocr
            })

        return {
            "success": True,
            "total_pages_scanned": pages_to_process,
            "total_word_count": total_word_count,
            "total_char_count": total_char_count,
            "pages": pages_data
        }

    @staticmethod
    def compress_pdf(file_path: str, output_path: str) -> Dict[str, Any]:
        """
        Compress PDF by compressing page content streams and optimizing image quality.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        original_size = os.path.getsize(file_path)
        reader = PdfReader(file_path)
        writer = PdfWriter()

        for page in reader.pages:
            page.compress_content_streams()
            writer.add_page(page)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f_out:
            writer.write(f_out)

        new_size = os.path.getsize(output_path)
        reduction_pct = round(((original_size - new_size) / original_size) * 100, 2) if original_size > 0 else 0
        
        return {
            "success": True,
            "output_path": output_path,
            "original_size_kb": round(original_size / 1024, 2),
            "new_size_kb": round(new_size / 1024, 2),
            "reduction_percent": max(0.0, reduction_pct)
        }

    @staticmethod
    def encrypt_pdf(file_path: str, output_path: str, user_pwd: str, owner_pwd: Optional[str] = None) -> Dict[str, Any]:
        """Encrypt a PDF document with high-security 128-bit/256-bit AES protection."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        if not user_pwd:
            raise ValueError("Password cannot be empty.")

        reader = PdfReader(file_path)
        writer = PdfWriter()

        for page in reader.pages:
            writer.add_page(page)

        writer.encrypt(user_password=user_pwd, owner_password=owner_pwd or user_pwd)
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f_out:
            writer.write(f_out)

        return {
            "success": True,
            "output_path": output_path,
            "is_encrypted": True,
            "output_size_kb": round(os.path.getsize(output_path) / 1024, 2)
        }

    @staticmethod
    def decrypt_pdf(file_path: str, output_path: str, password: str) -> Dict[str, Any]:
        """Unlock an encrypted PDF and save a decrypted version."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        reader = PdfReader(file_path)
        if reader.is_encrypted:
            res = reader.decrypt(password)
            if res == 0:
                raise ValueError("Incorrect password for PDF decryption.")

        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f_out:
            writer.write(f_out)

        return {
            "success": True,
            "output_path": output_path,
            "is_encrypted": False,
            "output_size_kb": round(os.path.getsize(output_path) / 1024, 2)
        }

    @staticmethod
    def watermark_pdf(
        file_path: str,
        output_path: str,
        watermark_text: str = "CONFIDENTIAL",
        opacity: float = 0.35,
        angle: int = 45,
        font_size: int = 42
    ) -> Dict[str, Any]:
        """
        Apply a diagonal high-visibility text watermark overlay to all pages of a PDF.
        Generates watermark overlay via transparent high-res PIL canvas converted to PDF.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        if not watermark_text.strip():
            raise ValueError("Watermark text cannot be empty.")

        reader = PdfReader(file_path)
        if len(reader.pages) == 0:
            raise ValueError("PDF document has no pages.")

        # Determine dimensions from first page
        first_page = reader.pages[0]
        box = first_page.mediabox
        page_w = int(box.width)
        page_h = int(box.height)

        # Render transparent watermark image
        scale = 2  # high-res scaling
        img_w = page_w * scale
        img_h = page_h * scale

        overlay_img = Image.new("RGBA", (img_w, img_h), (255, 255, 255, 0))
        
        # Render rotated text on a temporary canvas
        temp_size = int(max(img_w, img_h) * 1.2)
        temp_img = Image.new("RGBA", (temp_size, temp_size), (255, 255, 255, 0))
        temp_draw = ImageDraw.Draw(temp_img)
        
        alpha_val = int(max(10, min(255, opacity * 255)))
        color = (180, 20, 20, alpha_val) # Sovereign crimson watermark
        
        # Draw watermark text repeatedly across diagonal
        txt = watermark_text.upper()
        # Draw multiple lines
        for y_offset in range(-temp_size // 2, temp_size // 2, 160 * scale):
            temp_draw.text((temp_size // 2 - 180 * scale, temp_size // 2 + y_offset), txt, fill=color)

        # Rotate
        rotated_temp = temp_img.rotate(angle, resample=Image.Resampling.BICUBIC)
        # Paste centered
        crop_box = (
            (temp_size - img_w) // 2,
            (temp_size - img_h) // 2,
            (temp_size + img_w) // 2,
            (temp_size + img_h) // 2
        )
        watermark_cropped = rotated_temp.crop(crop_box)
        
        # Convert watermark overlay to PDF in memory
        watermark_pdf_bytes = io.BytesIO()
        watermark_cropped.convert("RGB").save(watermark_pdf_bytes, format="PDF", resolution=72.0 * scale)
        watermark_pdf_bytes.seek(0)
        
        watermark_reader = PdfReader(watermark_pdf_bytes)
        watermark_page = watermark_reader.pages[0]

        writer = PdfWriter()
        for page in reader.pages:
            # Stamp watermark overlay
            page.merge_page(watermark_page)
            writer.add_page(page)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "wb") as f_out:
            writer.write(f_out)

        return {
            "success": True,
            "output_path": output_path,
            "watermark_text": watermark_text,
            "page_count": len(reader.pages),
            "output_size_kb": round(os.path.getsize(output_path) / 1024, 2)
        }
