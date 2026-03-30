# PDF to IEEE Conference XML (Streamlit)

This project is a practical starter app that:

- accepts one or more PDF files
- extracts text and embedded images with PyMuPDF
- builds IEEE conference-style XML with a `conf-article` root
- writes a DOCTYPE pointing to `conferences.dtd`
- optionally validates the generated XML if you provide the real `conferences.dtd`
- exposes the workflow in a Streamlit UI

## What this project is designed for

Use it when you want a working starting point for:

- extracting figures or algorithm images from conference PDFs
- generating draft XML in the IEEE conferences JATS-style family
- batch processing PDFs through a simple web UI
- validating generated XML against a local DTD file you already have

## Important limitation

The uploaded sample XML uses a **DTD**, not an XSD:

```xml
<!DOCTYPE conf-article PUBLIC "-//IEEE//DTD IEEE Conferences JATS-based DTD v1.7//EN" "conferences.dtd">
```

So this project generates XML in that style and validates against **DTD** when available.

Exact compliance depends on:

- the real `conferences.dtd`
- the quality and structure of the PDF
- the metadata you provide in the sidebar
- post-editing for difficult layouts, equations, tables, and publisher-specific rules

## Project structure

```text
ieee_pdf_to_xml_streamlit/
├── app.py
├── requirements.txt
├── README.md
└── pdf_ieee_xml/
    ├── __init__.py
    ├── extractor.py
    ├── parser.py
    ├── validator.py
    └── xml_builder.py
```

## Install

Create and activate your environment, then install dependencies.

### Windows PowerShell

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

## How to use

1. Start the app.
2. Choose either:
   - **Upload PDF files**, or
   - **Use local folder path**
3. Optionally upload `conferences.dtd` for validation.
4. Fill conference and article metadata in the sidebar.
5. Optionally override title, abstract, keywords, authors, and affiliations.
6. Click **Run extraction and generate XML**.
7. Download either:
   - individual XML files, or
   - one ZIP containing all XML and extracted images

## Author and affiliation input format

### Authors

One per line:

```text
Given Names|Surname|email|aff1
```

Example:

```text
Yoro|DIA|yoro2.dia@unchk.edu.sn|aff1
Mouhamadou Djimba|THIAM|mouhamadoudjimba.thiam@unchk.edu.sn|aff1
```

### Affiliations

One per line:

```text
aff1|Institution|City|Country
```

Example:

```text
aff1|Universite Numerique Cheikh Hamidou KANE|Dakar|SENEGAL
aff2|Universite Iba Der THIAM de Thies|Thies|SENEGAL
```

## What is extracted automatically

- full text from each page
- text blocks for title heuristics
- embedded images from each page
- a best-effort title
- a best-effort abstract
- best-effort keywords
- best-effort Roman numeral sections
- best-effort references split

## What usually still needs manual review

- author list
- affiliations
- DOI and Xplore IDs
- page ranges
- exact section boundaries
- math tagging
- captions and figure placement
- reference tagging quality
- algorithms represented as images

## Extending the project

Good next upgrades:

- OCR fallback for scanned PDFs
- table extraction
- equation parsing into MathML
- richer title/author extraction from block layout
- stricter DTD-aware element ordering
- XML editor preview in the UI
- batch folder recursion and logging
- export of per-PDF processing reports

## Notes on validation

If you upload `conferences.dtd`, the app uses `lxml` to validate the generated XML. If the DTD is missing or stricter than the generated draft, the XML will still be produced but may not validate until you refine metadata and structure.
