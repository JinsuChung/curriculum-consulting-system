from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

COLUMN_ALIASES: dict[str, list[str]] = {
    "course_name": ["교과목명", "과목명", "교과목", "과목", "course_name", "name"],
    "course_code": ["교과목코드", "과목코드", "코드", "course_code", "code"],
    "grade": ["학년", "grade"],
    "semester": ["학기", "semester"],
    "credits": ["학점", "credits", "credit"],
    "course_type": ["이수구분", "구분", "교과구분", "course_type", "type"],
    "objectives": ["교과목목표", "학습목표", "목표", "objectives"],
    "contents": ["수업내용", "교육내용", "내용", "contents"],
    "assessment_method": ["평가방법", "평가", "assessment"],
    "teaching_method": ["수업방법", "교수방법", "teaching_method"],
    "competency_name": ["전공역량", "핵심역량", "역량", "전공핵심역량", "competency"],
    "competency_definition": ["역량정의", "정의", "definition"],
    "feedback_issue": ["환류사항", "개선요구", "지적사항", "feedback"],
    "reflected_content": ["반영내용", "개선내용", "반영", "improvement"],
    "previous_result": ["이전결과", "운영결과", "previous"],
}


def _normalize_header(value: Any) -> str:
    return str(value).strip().replace(" ", "").lower()


def _map_columns(df: pd.DataFrame) -> dict[str, str]:
    mapping: dict[str, str] = {}
    headers = {_normalize_header(c): c for c in df.columns}
    for standard, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            key = _normalize_header(alias)
            if key in headers:
                mapping[standard] = headers[key]
                break
    return mapping


def _to_int(value: Any) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _to_float(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_curriculum_excel(path: Path) -> dict[str, Any]:
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path)

    df = df.dropna(how="all")
    mapping = _map_columns(df)
    if "course_name" not in mapping and "competency_name" not in mapping and "feedback_issue" not in mapping:
        # try second header row
        if path.suffix.lower() != ".csv":
            df2 = pd.read_excel(path, header=1).dropna(how="all")
            mapping2 = _map_columns(df2)
            if mapping2:
                df, mapping = df2, mapping2

    courses: list[dict[str, Any]] = []
    specs: list[dict[str, Any]] = []
    competencies: list[dict[str, Any]] = []
    mappings: list[dict[str, Any]] = []
    feedback_items: list[dict[str, Any]] = []

    for _, row in df.iterrows():
        course_name = None
        if "course_name" in mapping:
            raw = row[mapping["course_name"]]
            if pd.notna(raw) and str(raw).strip():
                course_name = str(raw).strip()

        if course_name:
            course = {
                "course_name": course_name,
                "course_code": str(row[mapping["course_code"]]).strip()
                if "course_code" in mapping and pd.notna(row[mapping["course_code"]])
                else None,
                "grade": _to_int(row[mapping["grade"]]) if "grade" in mapping else None,
                "semester": _to_int(row[mapping["semester"]]) if "semester" in mapping else None,
                "credits": _to_float(row[mapping["credits"]]) if "credits" in mapping else None,
                "course_type": str(row[mapping["course_type"]]).strip()
                if "course_type" in mapping and pd.notna(row[mapping["course_type"]])
                else None,
            }
            courses.append(course)

            if any(k in mapping for k in ("objectives", "contents", "assessment_method")):
                specs.append(
                    {
                        "course_name": course_name,
                        "objectives": str(row[mapping["objectives"]]).strip()
                        if "objectives" in mapping and pd.notna(row[mapping["objectives"]])
                        else None,
                        "contents": str(row[mapping["contents"]]).strip()
                        if "contents" in mapping and pd.notna(row[mapping["contents"]])
                        else None,
                        "assessment_method": str(row[mapping["assessment_method"]]).strip()
                        if "assessment_method" in mapping and pd.notna(row[mapping["assessment_method"]])
                        else None,
                        "teaching_method": str(row[mapping["teaching_method"]]).strip()
                        if "teaching_method" in mapping and pd.notna(row[mapping["teaching_method"]])
                        else None,
                    }
                )

            if "competency_name" in mapping and pd.notna(row[mapping["competency_name"]]):
                cname = str(row[mapping["competency_name"]]).strip()
                if cname:
                    competencies.append(
                        {
                            "name": cname,
                            "definition": str(row[mapping["competency_definition"]]).strip()
                            if "competency_definition" in mapping
                            and pd.notna(row[mapping["competency_definition"]])
                            else None,
                        }
                    )
                    mappings.append({"course_name": course_name, "competency_name": cname})

        if "feedback_issue" in mapping and pd.notna(row[mapping["feedback_issue"]]):
            issue = str(row[mapping["feedback_issue"]]).strip()
            if issue:
                feedback_items.append(
                    {
                        "feedback_issue": issue,
                        "previous_result": str(row[mapping["previous_result"]]).strip()
                        if "previous_result" in mapping and pd.notna(row[mapping["previous_result"]])
                        else None,
                        "reflected_content": str(row[mapping["reflected_content"]]).strip()
                        if "reflected_content" in mapping and pd.notna(row[mapping["reflected_content"]])
                        else None,
                        "linked_course_name": course_name,
                    }
                )

    # dedupe competencies by name
    uniq_comp: dict[str, dict[str, Any]] = {}
    for c in competencies:
        uniq_comp[c["name"]] = c

    return {
        "column_mapping": mapping,
        "curriculum_courses": courses,
        "course_specs": specs,
        "competencies": list(uniq_comp.values()),
        "course_competency_mappings": mappings,
        "feedback_items": feedback_items,
    }
