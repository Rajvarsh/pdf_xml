from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from lxml import etree

from .parser import ParsedArticle


ALI_NS = "http://www.niso.org/schemas/ali/1.0/"
XLINK_NS = "http://www.w3.org/1999/xlink"
MML_NS = "http://www.w3.org/1998/Math/MathML"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
NSMAP = {"ali": ALI_NS, "xlink": XLINK_NS, "mml": MML_NS, "xsi": XSI_NS}

IEEE_DOCTYPE = '<!DOCTYPE conf-article PUBLIC "-//IEEE//DTD IEEE Conferences JATS-based DTD v1.7//EN" "conferences.dtd">'


@dataclass
class ConferenceMeta:
    conf_acronym: str = "CONF"
    conf_full_title: str = "Conference Title"
    conf_normalized_title: str = "Conference Title"
    volume: str = "00"
    isbn_electronic: str = ""
    conf_name: str = "Conference Title"
    conf_start_iso: str = ""
    conf_end_iso: str = ""
    conf_city: str = ""
    conf_country: str = ""
    doi: str = ""
    xplore_article_id: str = ""
    xplore_issue: str = ""
    xplore_pub_id: str = ""
    pub_date_iso: str = ""
    pub_day: str = ""
    pub_month: str = ""
    pub_year: str = ""
    fpage: str = "1"
    lpage: str = "1"
    copyright_statement: str = ""
    copyright_year: str = ""
    copyright_owner: str = "IEEE"
    license_type: str = "IEEE"
    license_ref: str = ""
    price_usd: str = ""
    article_type: str = "research"
    content_type: str = "orig-research"
    open_access: str = "no"
    lang: str = "eng"
    show_flag: str = "show"
    peer_reviewed: str = "yes"
    lifecycle: str = "final"


def _text(parent: etree._Element, tag: str, value: str | None) -> etree._Element:
    elem = etree.SubElement(parent, tag)
    if value is not None:
        elem.text = value
    return elem


def _append_date(parent: etree._Element, tag: str, iso_date: str, day: str, month: str, year: str) -> etree._Element:
    attrs = {}
    if iso_date:
        attrs["iso-8601-date"] = iso_date
    elem = etree.SubElement(parent, tag, **attrs)
    if day:
        _text(elem, "day", day)
    if month:
        _text(elem, "month", month)
    if year:
        _text(elem, "year", year)
    return elem


def build_ieee_conf_xml(
    article: ParsedArticle,
    meta: ConferenceMeta,
    output_path: str | Path,
    *,
    xml_filename: str | None = None,
    dtd_system: str = "conferences.dtd",
) -> Path:
    output_path = Path(output_path)
    root = etree.Element(
        "conf-article",
        nsmap=NSMAP,
        attrib={
            "article-type": meta.article_type,
            "content-type": meta.content_type,
            "dtd-version": "1.7",
            "open-access": meta.open_access,
            "{http://www.w3.org/XML/1998/namespace}lang": meta.lang,
            "show-flag": meta.show_flag,
            "peer-reviewed": meta.peer_reviewed,
            "lifecycle": meta.lifecycle,
        },
    )

    conf_front = etree.SubElement(root, "conf-front")
    conf_proc_meta = etree.SubElement(conf_front, "conf-proc-meta")
    conf_proc_id = _text(conf_proc_meta, "conf-proc-id", meta.conf_acronym)
    conf_proc_id.set("conf-proc-id-type", "conf-acronym")

    title_group = etree.SubElement(conf_proc_meta, "conf-proc-title-group")
    _text(title_group, "conf-full-title", meta.conf_full_title)
    _text(title_group, "conf-normalized-title", meta.conf_normalized_title)
    _text(conf_proc_meta, "volume", meta.volume)
    if meta.isbn_electronic:
        isbn = _text(conf_proc_meta, "isbn", meta.isbn_electronic)
        isbn.set("publication-format", "electronic")

    conf_meta = etree.SubElement(conf_front, "conf-meta")
    _text(conf_meta, "conf-name", meta.conf_name)
    if meta.conf_start_iso:
        parts = meta.conf_start_iso.split("-") if meta.conf_start_iso else ["", "", ""]
        _append_date(conf_meta, "conf-start", meta.conf_start_iso, parts[2] if len(parts) > 2 else "", parts[1] if len(parts) > 1 else "", parts[0] if parts else "")
    if meta.conf_end_iso:
        parts = meta.conf_end_iso.split("-") if meta.conf_end_iso else ["", "", ""]
        _append_date(conf_meta, "conf-end", meta.conf_end_iso, parts[2] if len(parts) > 2 else "", parts[1] if len(parts) > 1 else "", parts[0] if parts else "")
    if meta.conf_city or meta.conf_country:
        conf_loc = etree.SubElement(conf_meta, "conf-loc")
        if meta.conf_city:
            _text(conf_loc, "city", meta.conf_city)
        if meta.conf_country:
            _text(conf_loc, "country", meta.conf_country)

    article_meta = etree.SubElement(conf_front, "conf-article-meta")
    if meta.doi:
        article_id = _text(article_meta, "article-id", meta.doi)
        article_id.set("pub-id-type", "doi")
    if meta.xplore_article_id:
        _text(article_meta, "xplore-article-id", meta.xplore_article_id)
    if meta.xplore_issue:
        _text(article_meta, "xplore-issue", meta.xplore_issue)
    if meta.xplore_pub_id:
        _text(article_meta, "xplore-pub-id", meta.xplore_pub_id)

    title_group = etree.SubElement(article_meta, "title-group")
    _text(title_group, "article-title", article.title)

    if article.authors:
        contrib_group = etree.SubElement(article_meta, "contrib-group")
        for idx, author in enumerate(article.authors, start=1):
            contrib = etree.SubElement(contrib_group, "contrib", attrib={"contrib-type": "author", "id": f"contrib{idx}"})
            name_alts = etree.SubElement(contrib, "name-alternatives")
            display = etree.SubElement(name_alts, "string-name", attrib={"specific-use": "display"})
            _text(display, "given-names", author.given_names)
            _text(display, "surname", author.surname)
            index = etree.SubElement(name_alts, "string-name", attrib={"specific-use": "index"})
            _text(index, "given-names", author.given_names)
            _text(index, "surname", author.surname)
            etree.SubElement(contrib, "xref", attrib={"ref-type": "aff", "rid": author.affiliation_id or "aff1"})
            if author.email:
                _text(contrib, "email", author.email)

    for aff in article.affiliations:
        aff_el = etree.SubElement(article_meta, "aff", attrib={"id": aff.id})
        wrap = etree.SubElement(aff_el, "institution-wrap")
        inst = _text(wrap, "institution", aff.institution)
        inst.set("content-type", "institution")
        if aff.city:
            _text(aff_el, "city", aff.city)
        if aff.country:
            _text(aff_el, "country", aff.country)

    if meta.pub_date_iso or meta.pub_year:
        pub = _append_date(article_meta, "pub-date", meta.pub_date_iso, meta.pub_day, meta.pub_month, meta.pub_year)
        pub.set("date-type", "cover")
        pub.set("pub-type", "print")

    _text(article_meta, "fpage", meta.fpage)
    _text(article_meta, "lpage", meta.lpage)

    permissions = etree.SubElement(article_meta, "permissions")
    if meta.copyright_statement:
        _text(permissions, "copyright-statement", meta.copyright_statement)
    if meta.copyright_year:
        _text(permissions, "copyright-year", meta.copyright_year)
    holder = etree.SubElement(permissions, "copyright-holder")
    holder.set("copyright-owner", meta.copyright_owner)
    holder.text = ""
    license_el = etree.SubElement(permissions, "license", attrib={"license-type": meta.license_type})
    license_ref = etree.SubElement(license_el, f"{{{ALI_NS}}}license_ref")
    license_ref.text = meta.license_ref
    license_p = etree.SubElement(license_el, "license-p")
    if meta.price_usd:
        price = _text(license_p, "price", meta.price_usd)
        price.set("currency", "USD")

    if xml_filename:
        self_uri = _text(article_meta, "self-uri", xml_filename)
        self_uri.set("content-type", "xml")
    if article.source_pdf_name:
        pdf_uri = _text(article_meta, "self-uri", article.source_pdf_name)
        pdf_uri.set("content-type", "print")

    if article.abstract:
        abstract = etree.SubElement(article_meta, "abstract")
        abstract.set("{http://www.w3.org/XML/1998/namespace}lang", "en")
        _text(abstract, "p", article.abstract)

    if article.keywords:
        kwd_group = etree.SubElement(article_meta, "kwd-group")
        kwd_group.set("kwd-group-type", "AuthorFree")
        for kwd in article.keywords:
            _text(kwd_group, "kwd", kwd)

    counts = etree.SubElement(article_meta, "counts")
    fig_count = _text(counts, "fig-count", None)
    fig_count.set("count", str(len(article.images)))
    table_count = _text(counts, "table-count", None)
    table_count.set("count", "0")
    equation_count = _text(counts, "equation-count", None)
    equation_count.set("count", "0")
    ref_count = _text(counts, "ref-count", None)
    ref_count.set("count", str(len(article.references)))
    page_count = _text(counts, "page-count", None)
    page_count.set("count", str(article.page_count))

    body = etree.SubElement(root, "body")
    for section in article.sections:
        sec = etree.SubElement(body, "sec", attrib={"id": section.id})
        _text(sec, "label", section.label)
        _text(sec, "title", section.title)
        for para in section.paragraphs:
            _text(sec, "p", para)

    if article.images:
        sec = etree.SubElement(body, "sec", attrib={"id": f"sec{len(article.sections) + 1}"})
        _text(sec, "label", "APPENDIX")
        _text(sec, "title", "Extracted Figures and Algorithms")
        for idx, image in enumerate(article.images, start=1):
            fig = etree.SubElement(sec, "fig", attrib={"id": f"fig{idx}"})
            _text(fig, "label", f"Fig. {idx}.")
            caption = etree.SubElement(fig, "caption")
            caption_text = image.caption or f"Extracted image from page {image.page_number}"
            _text(caption, "p", caption_text)
            graphic = etree.SubElement(fig, "graphic")
            graphic.set(f"{{{XLINK_NS}}}href", Path(image.path).name)

    back = etree.SubElement(root, "back")
    ref_list = etree.SubElement(back, "ref-list")
    _text(ref_list, "title", "References")
    for idx, ref in enumerate(article.references, start=1):
        ref_el = etree.SubElement(ref_list, "ref", attrib={"id": f"ref{idx}"})
        _text(ref_el, "label", f"[{idx}]")
        mixed = _text(ref_el, "mixed-citation", ref)
        mixed.set("publication-type", "other")
        mixed.set("publication-format", "print")

    xml_bytes = etree.tostring(
        root,
        xml_declaration=True,
        encoding="utf-8",
        pretty_print=True,
        doctype=IEEE_DOCTYPE.replace("conferences.dtd", dtd_system),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(xml_bytes)
    return output_path
