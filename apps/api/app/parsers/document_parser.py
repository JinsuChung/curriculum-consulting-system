from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

SECTION_KEYWORDS = {
    "environment_internal": ["내부 환경", "대학 내부", "내부환경"],
    "environment_external": ["외부 환경", "산업", "외부환경", "지역사회"],
    "implication": ["시사점", "도출"],
    "curriculum_direction": ["교육과정 개편", "개편 방향", "개발 방향"],
    "competency": ["전공핵심역량", "핵심역량", "인재상"],
    "feedback": ["환류", "개선 요구", "평가 결과"],
    "specification": ["교과목 명세", "학습목표", "평가방법"],
    "curriculum": ["교육과정표", "교과목 목록"],
}


def _classify_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {k: [] for k in SECTION_KEYWORDS}
    chunks = re.split(r"\n{2,}|\r\n{2,}", text)
    for chunk in chunks:
        cleaned = chunk.strip()
        if not cleaned:
            continue
        for key, keywords in SECTION_KEYWORDS.items():
            if any(k in cleaned for k in keywords):
                sections[key].append(cleaned)
    return {k: "\n\n".join(v) for k, v in sections.items() if v}


def parse_hwpx(path: Path) -> dict[str, Any]:
    texts: list[str] = []
    tables: list[list[list[str]]] = []
    with zipfile.ZipFile(path) as zf:
        section_files = sorted(
            n for n in zf.namelist() if "Contents/section" in n and n.endswith(".xml")
        )
        for name in section_files:
            xml = zf.read(name)
            root = ET.fromstring(xml)
            for elem in root.iter():
                tag = elem.tag.split("}")[-1]
                if tag in {"t", "T"} and elem.text:
                    texts.append(elem.text)
                if tag.lower() == "tbl":
                    rows: list[list[str]] = []
                    for tr in elem.iter():
                        if tr.tag.split("}")[-1].lower() in {"tr"}:
                            cells: list[str] = []
                            for tc in tr.iter():
                                if tc.tag.split("}")[-1].lower() in {"tc"}:
                                    cell_text = "".join(
                                        (x.text or "")
                                        for x in tc.iter()
                                        if x.tag.split("}")[-1] in {"t", "T"}
                                    ).strip()
                                    cells.append(cell_text)
                            if cells:
                                rows.append(cells)
                    if rows:
                        tables.append(rows)
    raw_text = "\n".join(texts)
    return {
        "raw_text": raw_text,
        "tables": tables,
        "sections": _classify_sections(raw_text),
        "document_type": "hwpx",
    }


def parse_pdf(path: Path) -> dict[str, Any]:
    text_parts: list[str] = []
    try:
        import pdfplumber

        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text:
                    text_parts.append(page_text)
    except Exception:
        import fitz

        doc = fitz.open(path)
        for page in doc:
            text_parts.append(page.get_text())
    raw_text = "\n".join(text_parts)
    return {
        "raw_text": raw_text,
        "tables": [],
        "sections": _classify_sections(raw_text),
        "document_type": "pdf",
    }


def parse_docx(path: Path) -> dict[str, Any]:
    from docx import Document

    doc = Document(str(path))
    texts = [p.text for p in doc.paragraphs if p.text.strip()]
    tables: list[list[list[str]]] = []
    for table in doc.tables:
        rows = []
        for row in table.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        tables.append(rows)
    raw_text = "\n".join(texts)
    return {
        "raw_text": raw_text,
        "tables": tables,
        "sections": _classify_sections(raw_text),
        "document_type": "docx",
    }


def parse_document(path: Path) -> dict[str, Any]:
    ext = path.suffix.lower()
    if ext == ".hwpx":
        return parse_hwpx(path)
    if ext == ".pdf":
        return parse_pdf(path)
    if ext == ".docx":
        return parse_docx(path)
    if ext in {".xlsx", ".xls", ".csv"}:
        from app.parsers.curriculum_excel import parse_curriculum_excel

        structured = parse_curriculum_excel(path)
        return {
            "raw_text": "",
            "tables": [],
            "sections": {},
            "document_type": ext.lstrip("."),
            "structured": structured,
        }
    if ext == ".hwp":
        raise ValueError("HWP는 직접 지원하지 않습니다. HWPX로 다시 저장 후 업로드해 주세요.")
    raise ValueError(f"지원하지 않는 문서 형식: {ext}")
