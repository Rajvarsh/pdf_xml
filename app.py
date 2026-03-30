from __future__ import annotations

import io
import shutil
import tempfile
from dataclasses import asdict
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import streamlit as st

from pdf_ieee_xml.extractor import extract_pdf
from pdf_ieee_xml.parser import merge_overrides, parse_affiliations_text, parse_authors_text, parse_extraction
from pdf_ieee_xml.validator import validate_with_dtd
from pdf_ieee_xml.xml_builder import ConferenceMeta, build_ieee_conf_xml


st.set_page_config(page_title="PDF to IEEE XML", layout="wide")


DEFAULT_AUTHORS = """Given Names|Surname|email|aff1"""
DEFAULT_AFFILIATIONS = """aff1|Institution Name|City|Country"""


@st.cache_data(show_spinner=False)
def _load_help_text() -> str:
    return (
        "This app extracts text and images from PDF files, then generates IEEE conference-style XML "
        "with a `conf-article` root and a DOCTYPE pointing to `conferences.dtd`. "
        "If you upload the actual DTD file, the app can also validate the generated XML."
    )


def save_uploaded_file(uploaded_file, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / uploaded_file.name
    target.write_bytes(uploaded_file.getbuffer())
    return target


def create_zip_from_output(output_root: Path) -> bytes:
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as zf:
        for path in output_root.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(output_root))
    buffer.seek(0)
    return buffer.read()


def process_pdf(
    pdf_path: Path,
    output_root: Path,
    meta: ConferenceMeta,
    manual_title: str,
    manual_abstract: str,
    manual_keywords: str,
    manual_authors_raw: str,
    manual_affiliations_raw: str,
    dtd_path: Path | None,
) -> dict:
    extraction = extract_pdf(pdf_path, output_root)
    parsed = parse_extraction(extraction)

    authors = parse_authors_text(manual_authors_raw) if manual_authors_raw.strip() and manual_authors_raw.strip() != DEFAULT_AUTHORS else parsed.authors
    affiliations = (
        parse_affiliations_text(manual_affiliations_raw)
        if manual_affiliations_raw.strip() and manual_affiliations_raw.strip() != DEFAULT_AFFILIATIONS
        else parsed.affiliations
    )
    keywords = [k.strip() for k in manual_keywords.split(",") if k.strip()] if manual_keywords.strip() else parsed.keywords

    article = merge_overrides(
        parsed,
        title=manual_title,
        abstract=manual_abstract,
        keywords=keywords,
        authors=authors,
        affiliations=affiliations,
    )

    xml_dir = output_root / "xml"
    xml_path = xml_dir / f"{pdf_path.stem}.xml"
    build_ieee_conf_xml(article, meta, xml_path, xml_filename=xml_path.name)

    validation = None
    if dtd_path and dtd_path.exists():
        try:
            validation = validate_with_dtd(xml_path, dtd_path)
        except Exception as exc:
            validation = {"ok": False, "errors": [f"Validation failed: {exc}"]}

    return {
        "pdf_name": pdf_path.name,
        "title": article.title,
        "abstract": article.abstract,
        "keywords": article.keywords,
        "images": [asdict(i) for i in article.images],
        "sections": [asdict(s) for s in article.sections],
        "references": article.references,
        "xml_path": str(xml_path),
        "validation": validation,
    }


def collect_pdfs_from_folder(folder_path: str) -> list[Path]:
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        return []
    return sorted(folder.glob("*.pdf"))


st.title("PDF to IEEE Conference XML")
st.write(_load_help_text())

with st.sidebar:
    st.header("Conference metadata")
    conf_acronym = st.text_input("Conference acronym", value="CONF")
    conf_full_title = st.text_input("Conference full title", value="Conference Title")
    conf_normalized_title = st.text_input("Conference normalized title", value="Conference Title")
    conf_name = st.text_input("Conference display name", value="Conference Title")
    volume = st.text_input("Volume", value="00")
    isbn_electronic = st.text_input("Electronic ISBN", value="")
    col1, col2 = st.columns(2)
    conf_start_iso = col1.text_input("Conference start (YYYY-MM-DD)", value="")
    conf_end_iso = col2.text_input("Conference end (YYYY-MM-DD)", value="")
    col3, col4 = st.columns(2)
    conf_city = col3.text_input("Conference city", value="")
    conf_country = col4.text_input("Conference country", value="")

    st.header("Article metadata")
    doi = st.text_input("DOI", value="")
    xplore_article_id = st.text_input("Xplore article ID", value="")
    xplore_issue = st.text_input("Xplore issue ID", value="")
    xplore_pub_id = st.text_input("Xplore publication ID", value="")
    col5, col6, col7 = st.columns(3)
    pub_date_iso = col5.text_input("Publication date", value="")
    pub_month = col6.text_input("Pub month", value="")
    pub_year = col7.text_input("Pub year", value="")
    col8, col9 = st.columns(2)
    fpage = col8.text_input("First page", value="1")
    lpage = col9.text_input("Last page", value="1")

    st.header("Rights and pricing")
    copyright_statement = st.text_input("Copyright statement", value="")
    copyright_year = st.text_input("Copyright year", value="")
    license_type = st.text_input("License type", value="IEEE")
    license_ref = st.text_input("ALI license_ref", value="")
    price_usd = st.text_input("Price (USD)", value="")

    st.header("Optional overrides")
    manual_title = st.text_input("Override extracted title", value="")
    manual_keywords = st.text_input("Override keywords (comma-separated)", value="")
    manual_abstract = st.text_area("Override abstract", value="", height=120)
    manual_authors_raw = st.text_area(
        "Authors: one per line as Given Names|Surname|email|aff1",
        value=DEFAULT_AUTHORS,
        height=120,
    )
    manual_affiliations_raw = st.text_area(
        "Affiliations: one per line as aff1|Institution|City|Country",
        value=DEFAULT_AFFILIATIONS,
        height=120,
    )

meta = ConferenceMeta(
    conf_acronym=conf_acronym,
    conf_full_title=conf_full_title,
    conf_normalized_title=conf_normalized_title,
    volume=volume,
    isbn_electronic=isbn_electronic,
    conf_name=conf_name,
    conf_start_iso=conf_start_iso,
    conf_end_iso=conf_end_iso,
    conf_city=conf_city,
    conf_country=conf_country,
    doi=doi,
    xplore_article_id=xplore_article_id,
    xplore_issue=xplore_issue,
    xplore_pub_id=xplore_pub_id,
    pub_date_iso=pub_date_iso,
    pub_month=pub_month,
    pub_year=pub_year,
    pub_day=pub_date_iso.split("-")[-1] if pub_date_iso else "",
    fpage=fpage,
    lpage=lpage,
    copyright_statement=copyright_statement,
    copyright_year=copyright_year,
    license_type=license_type,
    license_ref=license_ref,
    price_usd=price_usd,
)

mode = st.radio("Input mode", ["Upload PDF files", "Use local folder path"], horizontal=True)
dtd_file = st.file_uploader("Optional: upload conferences.dtd for validation", type=["dtd"])

uploaded_pdfs = []
folder_path = ""
if mode == "Upload PDF files":
    uploaded_pdfs = st.file_uploader("Upload one or more PDF files", type=["pdf"], accept_multiple_files=True)
else:
    folder_path = st.text_input("Local folder containing PDF files", value="")

run = st.button("Run extraction and generate XML", type="primary")

if run:
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        input_dir = tmp_root / "input"
        output_root = tmp_root / "output"
        dtd_path = None
        if dtd_file is not None:
            dtd_path = save_uploaded_file(dtd_file, tmp_root / "schema")

        pdf_paths: list[Path] = []
        if mode == "Upload PDF files":
            for up in uploaded_pdfs:
                pdf_paths.append(save_uploaded_file(up, input_dir))
        else:
            pdf_paths = collect_pdfs_from_folder(folder_path)
            if not pdf_paths:
                st.error("No PDF files found in the provided folder.")

        if pdf_paths:
            results = []
            progress = st.progress(0)
            for idx, pdf_path in enumerate(pdf_paths, start=1):
                try:
                    result = process_pdf(
                        pdf_path,
                        output_root,
                        meta,
                        manual_title,
                        manual_abstract,
                        manual_keywords,
                        manual_authors_raw,
                        manual_affiliations_raw,
                        dtd_path,
                    )
                    results.append(result)
                except Exception as exc:
                    results.append({"pdf_name": pdf_path.name, "error": str(exc)})
                progress.progress(int(idx / len(pdf_paths) * 100))

            st.success(f"Processed {len(pdf_paths)} PDF file(s).")

            summary_rows = []
            for result in results:
                if "error" in result:
                    summary_rows.append({"pdf": result["pdf_name"], "status": "error", "details": result["error"]})
                else:
                    validation = result.get("validation")
                    status = "valid" if validation and validation.get("ok") else "generated"
                    details = "; ".join(validation.get("errors", [])[:3]) if validation and validation.get("errors") else ""
                    summary_rows.append(
                        {
                            "pdf": result["pdf_name"],
                            "status": status,
                            "xml_file": Path(result["xml_path"]).name,
                            "images": len(result["images"]),
                            "sections": len(result["sections"]),
                            "details": details,
                        }
                    )
            st.dataframe(pd.DataFrame(summary_rows), use_container_width=True)

            for result in results:
                with st.expander(result["pdf_name"], expanded=False):
                    if "error" in result:
                        st.error(result["error"])
                        continue
                    st.subheader(result["title"])
                    st.write(f"XML file: `{Path(result['xml_path']).name}`")
                    if result.get("abstract"):
                        st.write(result["abstract"])
                    if result.get("keywords"):
                        st.caption("Keywords: " + ", ".join(result["keywords"]))
                    validation = result.get("validation")
                    if validation:
                        if validation.get("ok"):
                            st.success("DTD validation passed.")
                        else:
                            st.warning("DTD validation did not pass.")
                            st.code("\n".join(validation.get("errors", [])))
                    xml_bytes = Path(result["xml_path"]).read_bytes()
                    st.download_button(
                        label=f"Download {Path(result['xml_path']).name}",
                        data=xml_bytes,
                        file_name=Path(result["xml_path"]).name,
                        mime="application/xml",
                        key=f"download-{result['pdf_name']}",
                    )
                    if result["images"]:
                        st.write("Extracted images")
                        cols = st.columns(3)
                        for idx, image_info in enumerate(result["images"][:9]):
                            img_path = output_root / "images" / Path(result["pdf_name"]).stem / Path(image_info["path"]).name
                            if img_path.exists():
                                cols[idx % 3].image(str(img_path), caption=Path(img_path).name, use_container_width=True)

            archive = create_zip_from_output(output_root)
            st.download_button(
                label="Download all outputs as ZIP",
                data=archive,
                file_name="ieee_pdf_to_xml_outputs.zip",
                mime="application/zip",
            )

st.markdown("---")
st.caption(
    "Notes: Exact IEEE DTD compliance depends on the completeness of the source PDF, the supplied metadata, "
    "and the actual `conferences.dtd` file. This starter app extracts images and text automatically, then builds a "
    "practical IEEE conference-style XML draft for review."
)
