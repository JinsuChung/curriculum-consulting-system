from datetime import date

from sqlmodel import Session, select

from app.enums import ProjectType, UserRole
from app.models import Department, Project, ReportTemplateVersion, User
from app.security import hash_password


def seed_data(session: Session) -> None:
    if session.exec(select(User)).first():
        return

    users = [
        User(
            email="admin@yeonsung.ac.kr",
            hashed_password=hash_password("admin1234"),
            full_name="사업 관리자",
            role=UserRole.ADMIN,
        ),
        User(
            email="consultant@yeonsung.ac.kr",
            hashed_password=hash_password("consult1234"),
            full_name="AI교육혁신본부 컨설턴트",
            role=UserRole.CONSULTANT,
        ),
        User(
            email="ai.dept@yeonsung.ac.kr",
            hashed_password=hash_password("dept1234"),
            full_name="AI융합학과 연구책임자",
            role=UserRole.DEPARTMENT_USER,
            department_name="AI융합학과",
        ),
        User(
            email="biz.dept@yeonsung.ac.kr",
            hashed_password=hash_password("dept1234"),
            full_name="경영학과 연구책임자",
            role=UserRole.DEPARTMENT_USER,
            department_name="경영학과",
        ),
    ]
    for u in users:
        session.add(u)

    for name in ["AI융합학과", "경영학과", "디자인학과"]:
        session.add(Department(name=name, code=name[:2]))

    template = ReportTemplateVersion(
        name="교육과정 개발·개편 보고서 양식",
        version="2027-v1",
        academic_year=2027,
        required_sections_json=[
            "교육과정표",
            "교과목 명세표",
            "전공핵심역량",
            "내외부 환경 분석",
            "주요 환류사항",
        ],
        is_active=True,
    )
    session.add(template)
    session.commit()
    session.refresh(template)

    session.add(
        Project(
            academic_year=2027,
            department_name="AI융합학과",
            project_type=ProjectType.REVISION,
            principal_investigator="김연구",
            manager_name="이담당",
            manager_email="ai.dept@yeonsung.ac.kr",
            deadline=date(2027, 11, 30),
            target_course_count=12,
            report_template_version_id=template.id,
        )
    )
    session.add(
        Project(
            academic_year=2027,
            department_name="경영학과",
            project_type=ProjectType.DEVELOPMENT,
            principal_investigator="박연구",
            manager_email="biz.dept@yeonsung.ac.kr",
            deadline=date(2027, 12, 15),
            target_course_count=10,
            report_template_version_id=template.id,
        )
    )
    session.commit()
