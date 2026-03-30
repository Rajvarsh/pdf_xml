from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Iterable

from .extractor import PDFExtraction, ExtractedImage


@dataclass
class Author:
    given_names: str
    surname: str
    email: str = ""
    affiliation_id: str = "aff1"


@dataclass
class Affiliation:
    id: str
    institution: str
    city: str = ""
    country: str = ""


@dataclass
class Section:
    id: str
    label: str
    title: str
    paragraphs: list[str] = field(default_factory=list)


@dataclass
class ParsedArticle:
    title: str
    abstract: str
    keywords: list[str]
    sections: list[Section]
    references: list[str]
    authors: list[Author]
    affiliations: list[Affiliation]
    images: list[ExtractedImage]
    page_count: int
    source_pdf_name: str


_HEADING_RE = re.compile(r"^([IVXLC]+\.)\s+(.+)$", re.MULTILINE)
_REF_HEADING_RE = re.compile(r"^references\s*$", re.IGNORECASE | re.MULTILINE)
_ABSTRACT_RE = re.compile(
    r"(?:^|\n)(abstract)\s*[:\-]?\s*(.+?)(?=\n(?:index terms|keywords|i\.\s+|1\.\s+|introduction)\b)",
    re.IGNORECASE | re.DOTALL,
)
_KEYWORD_RE = re.compile(r"(?:index terms|keywords)\s*[:\-—]\s*(.+)", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _pick_title(extraction: PDFExtraction) -> str:
    first_page_blocks = [b for b in extraction.text_blocks if b.page_number == 1]
    if first_page_blocks:
        sorted_blocks = sorted(first_page_blocks, key=lambda b: (-b.font_size, b.bbox[1], len(b.text)))
        for block in sorted_blocks[:10]:
            text = block.text.strip()
            if len(text) >= 20 and not text.lower().startswith(("abstract", "keywords", "index terms")):
                return text
    lines = [line.strip() for line in extraction.page_texts[0].splitlines() if line.strip()]
    for line in lines[:15]:
        if len(line) > 20:
            return line
    return Path(extraction.pdf_name).stem


def _extract_abstract(full_text: str) -> str:
    match = _ABSTRACT_RE.search(full_text)
    if match:
        return _normalize_whitespace(match.group(2))
    return ""


def _extract_keywords(full_text: str) -> list[str]:
    lines = full_text.splitlines()
    for line in lines[:200]:
        m = _KEYWORD_RE.search(line)
        if m:
            raw = m.group(1)
            parts = re.split(r"[,;]", raw)
            return [p.strip(" .") for p in parts if p.strip()]
    return []


def _split_sections(full_text: str) -> tuple[list[Section], list[str]]:
    clean = _normalize_whitespace(full_text)
    ref_split = _REF_HEADING_RE.split(clean, maxsplit=1)
    main_text = ref_split[0]
    refs_text = ref_split[1] if len(ref_split) > 1 else ""

    matches = list(_HEADING_RE.finditer(main_text))
    sections: list[Section] = []

    if not matches:
        paras = [p.strip() for p in main_text.split("\n\n") if len(p.strip()) > 30]
        return [Section(id="sec1", label="I.", title="Extracted Content", paragraphs=paras[:50])], _split_references(refs_text)

    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(main_text)
        label = match.group(1).strip()
        title = _normalize_whitespace(match.group(2))
        body = main_text[start:end].strip()
        paragraphs = [
            _normalize_whitespace(p)
            for p in re.split(r"\n\n+", body)
            if _normalize_whitespace(p) and len(_normalize_whitespace(p)) > 20
        ]
        sections.append(Section(id=f"sec{i + 1}", label=label, title=title, paragraphs=paragraphs))

    return sections, _split_references(refs_text)


def _split_references(refs_text: str) -> list[str]:
    refs_text = _normalize_whitespace(refs_text)
    if not refs_text:
        return []
    refs = re.split(r"\n(?=\[?\d+\]?|\d+\.)", refs_text)
    refs = [r.strip() for r in refs if r.strip()]
    return refs


def _guess_authors(extraction: PDFExtraction, title: str) -> list[Author]:
    first_page = extraction.page_texts[0]
    lines = [line.strip() for line in first_page.splitlines() if line.strip()]
    emails = _EMAIL_RE.findall(first_page)
    title_idx = 0
    for idx, line in enumerate(lines[:20]):
        if line == title:
            title_idx = idx
            break
    candidate_lines = lines[title_idx + 1 : min(title_idx + 8, len(lines))]
    authors: list[Author] = []
    for line in candidate_lines:
        if "@" in line or len(line) < 3:
            continue
        if any(word.lower() in line.lower() for word in ["abstract", "keywords", "index terms", "university", "department"]):
            continue
        parts = [p for p in re.split(r",| and ", line) if p.strip()]
        for part in parts:
            tokens = [t for t in part.split() if t]
            if len(tokens) >= 2 and all(any(ch.isalpha() for ch in t) for t in tokens):
                authors.append(Author(given_names=" ".join(tokens[:-1]), surname=tokens[-1]))
        if authors:
            break

    for idx, email in enumerate(emails[: len(authors)]):
        authors[idx].email = email

    return authors


def _default_affiliations() -> list[Affiliation]:
    return [Affiliation(id="aff1", institution="To be supplied", city="", country="")]


def parse_extraction(extraction: PDFExtraction) -> ParsedArticle:
    title = _pick_title(extraction)
    abstract = _extract_abstract(extraction.full_text)
    keywords = _extract_keywords(extraction.full_text)
    sections, references = _split_sections(extraction.full_text)
    authors = _guess_authors(extraction, title)
    affiliations = _default_affiliations()

    return ParsedArticle(
        title=title,
        abstract=abstract,
        keywords=keywords,
        sections=sections,
        references=references,
        authors=authors,
        affiliations=affiliations,
        images=extraction.images,
        page_count=extraction.page_count,
        source_pdf_name=extraction.pdf_name,
    )


def parse_authors_text(raw: str) -> list[Author]:
    authors: list[Author] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        # format: Given Names|Surname|email|aff1
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2:
            continue
        authors.append(
            Author(
                given_names=parts[0],
                surname=parts[1],
                email=parts[2] if len(parts) > 2 else "",
                affiliation_id=parts[3] if len(parts) > 3 and parts[3] else "aff1",
            )
        )
    return authors


def parse_affiliations_text(raw: str) -> list[Affiliation]:
    affiliations: list[Affiliation] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        # format: aff1|Institution|City|Country
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2:
            continue
        affiliations.append(
            Affiliation(
                id=parts[0],
                institution=parts[1],
                city=parts[2] if len(parts) > 2 else "",
                country=parts[3] if len(parts) > 3 else "",
            )
        )
    return affiliations


def merge_overrides(
    parsed: ParsedArticle,
    *,
    title: str | None = None,
    abstract: str | None = None,
    keywords: Iterable[str] | None = None,
    authors: list[Author] | None = None,
    affiliations: list[Affiliation] | None = None,
) -> ParsedArticle:
    return ParsedArticle(
        title=title.strip() if title and title.strip() else parsed.title,
        abstract=abstract.strip() if abstract and abstract.strip() else parsed.abstract,
        keywords=[k.strip() for k in (keywords or parsed.keywords) if str(k).strip()],
        sections=parsed.sections,
        references=parsed.references,
        authors=authors if authors else parsed.authors,
        affiliations=affiliations if affiliations else parsed.affiliations,
        images=parsed.images,
        page_count=parsed.page_count,
        source_pdf_name=parsed.source_pdf_name,
    )
