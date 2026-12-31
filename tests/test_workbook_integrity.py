"""Integrity checks for the maintained workbook package."""
from __future__ import annotations

import re
import unittest
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "Retirement-Forecaster.xlsm"
ORIGINAL = ROOT / "tests/fixtures/retirement-forecaster-original.xlsm"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
CHANGED = (
    "xl/workbook.xml",
    "xl/worksheets/sheet4.xml",
    "xl/worksheets/sheet5.xml",
)


def root_start_tag(xml: bytes) -> str:
    text = xml.decode("utf-8")
    match = re.search(r"<(?:\w+:)?(?:workbook|worksheet)\b[^>]*>", text)
    if match is None:
        raise AssertionError("Missing XML root start tag")
    return match.group(0)


class WorkbookIntegrityTests(unittest.TestCase):
    def test_changed_xml_parses_and_preserves_namespace_declarations(self):
        with zipfile.ZipFile(ORIGINAL) as original, zipfile.ZipFile(BOOK) as book:
            for part in CHANGED:
                with self.subTest(part=part):
                    original_xml = original.read(part)
                    changed_xml = book.read(part)
                    ET.fromstring(changed_xml)
                    self.assertEqual(root_start_tag(original_xml), root_start_tag(changed_xml))
                    tag = root_start_tag(changed_xml)
                    declarations = set(re.findall(r'\bxmlns:([A-Za-z_][\w.-]*)="', tag))
                    for attr in ("mc:Ignorable", "mc:Requires"):
                        match = re.search(rf'\b{attr}="([^"]*)"', tag)
                        if match:
                            for prefix in match.group(1).split():
                                self.assertIn(prefix, declarations, f"{part}: {prefix}")

    def test_only_allowed_package_parts_differ(self):
        allowed = set(CHANGED)
        with zipfile.ZipFile(ORIGINAL) as original, zipfile.ZipFile(BOOK) as book:
            self.assertEqual(sorted(original.namelist()), sorted(book.namelist()))
            for part in original.namelist():
                if part not in allowed:
                    self.assertEqual(original.read(part), book.read(part), part)
            old_wb = original.read("xl/workbook.xml").decode("utf-8")
            new_wb = book.read("xl/workbook.xml").decode("utf-8")
            old_calc = re.search(r"<calcPr\b[^>]*/>", old_wb)
            new_calc = re.search(r"<calcPr\b[^>]*/>", new_wb)
            self.assertIsNotNone(old_calc)
            self.assertIsNotNone(new_calc)
            self.assertEqual(
                old_wb[: old_calc.start()] + old_wb[old_calc.end() :],
                new_wb[: new_calc.start()] + new_wb[new_calc.end() :],
            )
            workbook = ET.fromstring(book.read("xl/workbook.xml"))
            calc = workbook.find("m:calcPr", NS)
            self.assertEqual(calc.get("calcMode"), "auto")
            self.assertEqual(calc.get("fullCalcOnLoad"), "1")
            self.assertEqual(calc.get("forceFullCalc"), "1")

    def test_workbook_loads_read_only_with_vba_and_expected_sheets(self):
        workbook = load_workbook(BOOK, read_only=True, data_only=False, keep_vba=True)
        self.assertEqual(len(workbook.sheetnames), 11)
        for sheet in ("Instructions", "Inputs_Summary", "Both", "Person1", "Person2"):
            self.assertIn(sheet, workbook.sheetnames)
        workbook.close()

    def test_updates_add_no_cached_formula_errors(self):
        def errors(archive):
            found = []
            for part in archive.namelist():
                if part.startswith("xl/worksheets/sheet") and part.endswith(".xml"):
                    root = ET.fromstring(archive.read(part))
                    for cell in root.findall(".//m:c", NS):
                        if cell.get("t") == "e":
                            found.append((part, cell.get("r"), cell.findtext("m:v", namespaces=NS)))
            return sorted(found)

        with zipfile.ZipFile(ORIGINAL) as original, zipfile.ZipFile(BOOK) as book:
            self.assertEqual(errors(original), errors(book))


if __name__ == "__main__":
    unittest.main(verbosity=2)
