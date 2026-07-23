from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    CONSULTANT = "CONSULTANT"
    DEPARTMENT_USER = "DEPARTMENT_USER"


class ProjectType(str, Enum):
    DEVELOPMENT = "개발"
    REVISION = "개편"


class ProjectStatus(str, Enum):
    DRAFT = "DRAFT"
    IN_PROGRESS = "IN_PROGRESS"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    SUBMITTED = "SUBMITTED"
    CLOSED = "CLOSED"


class ParseStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class FileCategory(str, Enum):
    CURRICULUM = "CURRICULUM"
    SPECIFICATION = "SPECIFICATION"
    COMPETENCY = "COMPETENCY"
    FEEDBACK = "FEEDBACK"
    REPORT = "REPORT"
    OTHER = "OTHER"


class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlertStatus(str, Enum):
    NEW = "신규"
    IN_REVIEW = "검토중"
    REVISION_REQUESTED = "수정요청"
    DEPT_FIXED = "학과수정완료"
    REVALIDATING = "재검증"
    RESOLVED = "처리완료"
    ON_HOLD = "보류"


class DetectedBy(str, Enum):
    RULE = "rule"
    LLM = "llm"
    CONSULTANT = "consultant"


class ReflectionStatus(str, Enum):
    REFLECTED = "반영"
    PARTIAL = "부분 반영"
    NOT_REFLECTED = "미반영"
    UNKNOWN = "미확인"


class AuthProvider(str, Enum):
    LOCAL = "local"
    SSO = "sso"
