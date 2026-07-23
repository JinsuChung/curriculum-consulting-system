from datetime import date, datetime
from typing import Any, Optional
from uuid import uuid4

from sqlalchemy import Column, JSON, Text, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.enums import (
    AlertSeverity,
    AlertStatus,
    AuthProvider,
    DetectedBy,
    FileCategory,
    ParseStatus,
    ProjectStatus,
    ProjectType,
    ReflectionStatus,
    UserRole,
)


def utcnow() -> datetime:
    return datetime.utcnow()


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    hashed_password: str
    full_name: str
    role: UserRole = Field(default=UserRole.DEPARTMENT_USER, index=True)
    department_name: Optional[str] = Field(default=None, index=True)
    provider: AuthProvider = Field(default=AuthProvider.LOCAL)
    is_active: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Department(SQLModel, table=True):
    __tablename__ = "departments"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    code: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)


class ReportTemplateVersion(SQLModel, table=True):
    __tablename__ = "report_template_versions"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    version: str
    academic_year: int
    required_sections_json: list[Any] = Field(default_factory=list, sa_column=Column(JSON))
    is_active: bool = True
    created_at: datetime = Field(default_factory=utcnow)


class Project(SQLModel, table=True):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("academic_year", "department_name", name="uq_year_department"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    academic_year: int = Field(index=True)
    department_name: str = Field(index=True)
    project_type: ProjectType
    principal_investigator: str
    manager_name: Optional[str] = None
    manager_email: str
    deadline: date
    target_course_count: int
    report_template_version_id: Optional[int] = Field(default=None, foreign_key="report_template_versions.id")
    status: ProjectStatus = Field(default=ProjectStatus.IN_PROGRESS, index=True)
    notes: Optional[str] = None
    last_activity_at: datetime = Field(default_factory=utcnow)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class UploadedFile(SQLModel, table=True):
    __tablename__ = "uploaded_files"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    file_name: str
    stored_name: str
    file_type: str
    category: FileCategory = Field(default=FileCategory.OTHER)
    storage_path: str
    parse_status: ParseStatus = Field(default=ParseStatus.PENDING, index=True)
    parse_error_message: Optional[str] = None
    uploaded_by: int = Field(foreign_key="users.id")
    version_number: int = 1
    is_active: bool = True
    created_at: datetime = Field(default_factory=utcnow)


class ParsedDocument(SQLModel, table=True):
    __tablename__ = "parsed_documents"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    uploaded_file_id: int = Field(foreign_key="uploaded_files.id", index=True)
    document_type: str
    raw_text: Optional[str] = Field(default=None, sa_column=Column(Text))
    structured_json: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    sections_json: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)


class Course(SQLModel, table=True):
    __tablename__ = "courses"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    course_code: Optional[str] = None
    course_name: str
    grade: Optional[int] = None
    semester: Optional[int] = None
    credits: Optional[float] = None
    course_type: Optional[str] = None
    is_target: bool = True
    source_file_id: Optional[int] = Field(default=None, foreign_key="uploaded_files.id")
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class CourseSpecification(SQLModel, table=True):
    __tablename__ = "course_specifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    course_id: Optional[int] = Field(default=None, foreign_key="courses.id", index=True)
    course_name: Optional[str] = None
    objectives: Optional[str] = Field(default=None, sa_column=Column(Text))
    contents: Optional[str] = Field(default=None, sa_column=Column(Text))
    teaching_method: Optional[str] = None
    assessment_method: Optional[str] = None
    operation_plan: Optional[str] = None
    raw_text: Optional[str] = Field(default=None, sa_column=Column(Text))
    source_file_id: Optional[int] = Field(default=None, foreign_key="uploaded_files.id")
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Competency(SQLModel, table=True):
    __tablename__ = "competencies"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    name: str
    definition: Optional[str] = Field(default=None, sa_column=Column(Text))
    department_vision_related_text: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class CourseCompetencyMapping(SQLModel, table=True):
    __tablename__ = "course_competency_mappings"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    course_id: int = Field(foreign_key="courses.id", index=True)
    competency_id: int = Field(foreign_key="competencies.id", index=True)
    mapping_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)


class EnvironmentAnalysis(SQLModel, table=True):
    __tablename__ = "environment_analyses"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    internal_analysis: Optional[str] = Field(default=None, sa_column=Column(Text))
    external_analysis: Optional[str] = Field(default=None, sa_column=Column(Text))
    implication: Optional[str] = Field(default=None, sa_column=Column(Text))
    curriculum_direction: Optional[str] = Field(default=None, sa_column=Column(Text))
    raw_text: Optional[str] = Field(default=None, sa_column=Column(Text))
    quality_score: Optional[int] = None
    source_file_id: Optional[int] = Field(default=None, foreign_key="uploaded_files.id")
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class FeedbackItem(SQLModel, table=True):
    __tablename__ = "feedback_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    previous_result: Optional[str] = Field(default=None, sa_column=Column(Text))
    feedback_issue: str = Field(sa_column=Column(Text))
    improvement_plan: Optional[str] = Field(default=None, sa_column=Column(Text))
    reflected_content: Optional[str] = Field(default=None, sa_column=Column(Text))
    linked_course_id: Optional[int] = Field(default=None, foreign_key="courses.id")
    reflection_status: ReflectionStatus = Field(default=ReflectionStatus.UNKNOWN)
    source_file_id: Optional[int] = Field(default=None, foreign_key="uploaded_files.id")
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class ValidationAlert(SQLModel, table=True):
    __tablename__ = "validation_alerts"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    course_id: Optional[int] = Field(default=None, foreign_key="courses.id")
    alert_type: str = Field(index=True)
    severity: AlertSeverity = Field(index=True)
    title: str
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    evidence: Optional[str] = Field(default=None, sa_column=Column(Text))
    recommendation: Optional[str] = Field(default=None, sa_column=Column(Text))
    detected_by: DetectedBy = Field(default=DetectedBy.RULE)
    status: AlertStatus = Field(default=AlertStatus.NEW, index=True)
    risk_score: int = 0
    department_reply: Optional[str] = Field(default=None, sa_column=Column(Text))
    assigned_to: Optional[int] = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    resolved_at: Optional[datetime] = None


class ConsultingComment(SQLModel, table=True):
    __tablename__ = "consulting_comments"

    id: Optional[int] = Field(default=None, primary_key=True)
    alert_id: int = Field(foreign_key="validation_alerts.id", index=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    comment: str = Field(sa_column=Column(Text))
    created_by: int = Field(foreign_key="users.id")
    visible_to_department: bool = True
    sent_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class RevisionHistory(SQLModel, table=True):
    __tablename__ = "revision_histories"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    uploaded_file_id: Optional[int] = Field(default=None, foreign_key="uploaded_files.id")
    version_number: int
    summary: Optional[str] = None
    changed_items_json: list[Any] = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)


class NotificationLog(SQLModel, table=True):
    __tablename__ = "notification_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: Optional[int] = Field(default=None, foreign_key="projects.id", index=True)
    channel: str = "email"
    recipient: str
    subject: str
    body: str = Field(sa_column=Column(Text))
    status: str = "queued"
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)


class FinalRevisionRequest(SQLModel, table=True):
    __tablename__ = "final_revision_requests"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    academic_year: int
    request_count: int = 0
    notes: Optional[str] = None
    recorded_by: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=utcnow)


class LlmReviewCache(SQLModel, table=True):
    __tablename__ = "llm_review_caches"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    cache_key: str = Field(index=True, unique=True)
    section_type: str
    request_payload_hash: str
    result_json: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)


def new_uuid() -> str:
    return str(uuid4())
