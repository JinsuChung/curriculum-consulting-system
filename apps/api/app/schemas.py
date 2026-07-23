from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field

from app.enums import (
    AlertSeverity,
    AlertStatus,
    FileCategory,
    ParseStatus,
    ProjectStatus,
    ProjectType,
    ReflectionStatus,
    UserRole,
)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    department_name: Optional[str] = None
    is_active: bool


class ProjectCreate(BaseModel):
    academic_year: int
    department_name: str
    project_type: ProjectType
    principal_investigator: str
    manager_name: Optional[str] = None
    manager_email: EmailStr
    deadline: date
    target_course_count: int = Field(ge=1)
    report_template_version_id: Optional[int] = None
    notes: Optional[str] = None


class ProjectUpdate(BaseModel):
    project_type: Optional[ProjectType] = None
    principal_investigator: Optional[str] = None
    manager_name: Optional[str] = None
    manager_email: Optional[EmailStr] = None
    deadline: Optional[date] = None
    target_course_count: Optional[int] = Field(default=None, ge=1)
    report_template_version_id: Optional[int] = None
    status: Optional[ProjectStatus] = None
    notes: Optional[str] = None


class ProjectOut(BaseModel):
    id: int
    academic_year: int
    department_name: str
    project_type: ProjectType
    principal_investigator: str
    manager_name: Optional[str] = None
    manager_email: str
    deadline: date
    target_course_count: int
    report_template_version_id: Optional[int] = None
    status: ProjectStatus
    notes: Optional[str] = None
    last_activity_at: datetime
    created_at: datetime
    updated_at: datetime


class UploadedFileOut(BaseModel):
    id: int
    project_id: int
    file_name: str
    file_type: str
    category: FileCategory
    parse_status: ParseStatus
    parse_error_message: Optional[str] = None
    uploaded_by: int
    version_number: int
    is_active: bool
    created_at: datetime


class CourseOut(BaseModel):
    id: int
    project_id: int
    course_code: Optional[str] = None
    course_name: str
    grade: Optional[int] = None
    semester: Optional[int] = None
    credits: Optional[float] = None
    course_type: Optional[str] = None
    is_target: bool


class AlertOut(BaseModel):
    id: int
    project_id: int
    course_id: Optional[int] = None
    alert_type: str
    severity: AlertSeverity
    title: str
    description: Optional[str] = None
    evidence: Optional[str] = None
    recommendation: Optional[str] = None
    detected_by: str
    status: AlertStatus
    risk_score: int
    department_reply: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


class AlertStatusUpdate(BaseModel):
    status: AlertStatus
    department_reply: Optional[str] = None


class CommentCreate(BaseModel):
    comment: str
    visible_to_department: bool = True
    send_email: bool = False


class CommentOut(BaseModel):
    id: int
    alert_id: int
    project_id: int
    comment: str
    created_by: int
    visible_to_department: bool
    sent_at: Optional[datetime] = None
    created_at: datetime


class EnvironmentAnalysisIn(BaseModel):
    internal_analysis: Optional[str] = None
    external_analysis: Optional[str] = None
    implication: Optional[str] = None
    curriculum_direction: Optional[str] = None


class FeedbackItemIn(BaseModel):
    previous_result: Optional[str] = None
    feedback_issue: str
    improvement_plan: Optional[str] = None
    reflected_content: Optional[str] = None
    linked_course_id: Optional[int] = None
    reflection_status: ReflectionStatus = ReflectionStatus.UNKNOWN


class CompetencyIn(BaseModel):
    name: str
    definition: Optional[str] = None
    department_vision_related_text: Optional[str] = None


class CourseSpecIn(BaseModel):
    course_id: Optional[int] = None
    course_name: Optional[str] = None
    objectives: Optional[str] = None
    contents: Optional[str] = None
    teaching_method: Optional[str] = None
    assessment_method: Optional[str] = None
    operation_plan: Optional[str] = None


class MappingIn(BaseModel):
    course_id: int
    competency_id: int
    mapping_reason: Optional[str] = None


class DashboardRow(BaseModel):
    project_id: int
    department_name: str
    academic_year: int
    completion_rate: float
    risk_score: int
    critical_count: int
    warning_count: int
    spec_done: str
    competency_done: str
    env_status: str
    feedback_status: str
    deadline: date
    d_day: int
    status: ProjectStatus


class ProjectSummary(BaseModel):
    project: ProjectOut
    recognized_course_count: int
    spec_done: int
    competency_done: int
    env_status: str
    feedback_reflection_rate: float
    critical_count: int
    warning_count: int
    risk_score: int
    d_day: int
    completion_rate: float
    next_actions: list[str] = []


class ParsePreviewOut(BaseModel):
    file: UploadedFileOut
    courses: list[CourseOut]
    extracted_course_count: int
    alerts_created: int
    next_recommended_action: str
    structured_json: dict[str, Any] = {}
    sections: dict[str, Any] = {}
    raw_text_preview: Optional[str] = None


class FinalRevisionIn(BaseModel):
    project_id: int
    academic_year: int
    request_count: int = Field(ge=0)
    notes: Optional[str] = None


class MetricsOut(BaseModel):
    total_projects: int
    total_alerts: int
    resolved_alerts: int
    alert_resolution_rate: float
    avg_completion_rate: float
    final_revision_requests: int
    departments: list[dict[str, Any]]


class TemplateOut(BaseModel):
    id: int
    name: str
    version: str
    academic_year: int
    is_active: bool


class MessageOut(BaseModel):
    message: str
