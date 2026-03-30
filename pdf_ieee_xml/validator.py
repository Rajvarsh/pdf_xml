from __future__ import annotations

from pathlib import Path
from lxml import etree


class ValidationResult(dict):
    @property
    def ok(self) -> bool:
        return bool(self.get("ok"))


def validate_with_dtd(xml_path: str | Path, dtd_path: str | Path) -> ValidationResult:
    xml_path = Path(xml_path)
    dtd_path = Path(dtd_path)
    parser = etree.XMLParser(load_dtd=True, no_network=True)
    tree = etree.parse(str(xml_path), parser)
    with dtd_path.open("rb") as f:
        dtd = etree.DTD(f)
    is_valid = dtd.validate(tree)
    return ValidationResult(
        ok=is_valid,
        errors=[str(err) for err in dtd.error_log],
        xml_path=str(xml_path),
        dtd_path=str(dtd_path),
    )
