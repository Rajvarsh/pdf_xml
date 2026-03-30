from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import re

import fitz  # PyMuPDF


@dataclass
class ExtractedImage:
    page_number: int
    image_index: int
    path: str
    width: int | None = None
    height: int | None = None
    caption: str | None = None


@dataclass
class TextBlock:
    page_number: int
    text: str
    font_size: float
    bbox: tuple[float, float, float, float]


@dataclass
class PDFExtraction:
    pdf_name: str
    pdf_path: str
    page_count: int
    full_text: str
    page_texts: list[str] = field(default_factory=list)
    text_blocks: list[TextBlock] = field(default_factory=list)
    images: list[ExtractedImage] = field(default_factory=list)


def _clean_text(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_blocks(page: fitz.Page, page_number: int) -> list[TextBlock]:
    blocks_out: list[TextBlock] = []
    data: dict[str, Any] = page.get_text("dict")
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        lines = block.get("lines", [])
        block_text_parts: list[str] = []
        font_sizes: list[float] = []
        bbox = tuple(block.get("bbox", (0, 0, 0, 0)))
        for line in lines:
            spans = line.get("spans", [])
            line_text = "".join(span.get("text", "") for span in spans).strip()
            if line_text:
                block_text_parts.append(line_text)
                font_sizes.extend(float(span.get("size", 0)) for span in spans if span.get("text", "").strip())
        text = " ".join(block_text_parts).strip()
        if not text:
            continue
        blocks_out.append(
            TextBlock(
                page_number=page_number,
                text=text,
                font_size=max(font_sizes) if font_sizes else 0.0,
                bbox=bbox,
            )
        )
    return blocks_out


_CAPTION_RE = re.compile(r"^(Fig\.?|Figure|Algorithm)\s*\d+[.:]?\s*(.*)$", re.IGNORECASE)


def _find_captions(page_text: str) -> list[str]:
    captions: list[str] = []
    for line in page_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if _CAPTION_RE.match(line):
            captions.append(line)
    return captions


def extract_pdf(pdf_path: str | Path, output_dir: str | Path) -> PDFExtraction:
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    images_dir = output_dir / "images" / pdf_path.stem
    images_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    page_texts: list[str] = []
    text_blocks: list[TextBlock] = []
    images: list[ExtractedImage] = []

    for page_index in range(len(doc)):
        page = doc.load_page(page_index)
        text = _clean_text(page.get_text("text"))
        page_texts.append(text)
        text_blocks.extend(_extract_blocks(page, page_index + 1))

        captions = _find_captions(text)
        page_images = page.get_images(full=True)
        for img_index, img in enumerate(page_images, start=1):
            xref = img[0]
            try:
                base = doc.extract_image(xref)
            except Exception:
                continue
            image_bytes = base.get("image")
            ext = base.get("ext", "png")
            width = base.get("width")
            height = base.get("height")
            if not image_bytes:
                continue
            filename = f"{pdf_path.stem}-page-{page_index + 1:03d}-img-{img_index:02d}.{ext}"
            img_path = images_dir / filename
            img_path.write_bytes(image_bytes)
            caption = captions[img_index - 1] if img_index - 1 < len(captions) else None
            images.append(
                ExtractedImage(
                    page_number=page_index + 1,
                    image_index=img_index,
                    path=str(img_path),
                    width=width,
                    height=height,
                    caption=caption,
                )
            )

    doc.close()
    full_text = "\n\n".join(page_texts)
    return PDFExtraction(
        pdf_name=pdf_path.name,
        pdf_path=str(pdf_path),
        page_count=len(page_texts),
        full_text=full_text,
        page_texts=page_texts,
        text_blocks=text_blocks,
        images=images,
    )
