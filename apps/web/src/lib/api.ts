const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type User = {
  id: number;
  email: string;
  full_name: string;
  role: "ADMIN" | "CONSULTANT" | "DEPARTMENT_USER";
  department_name?: string | null;
  is_active: boolean;
};

export type Project = {
  id: number;
  academic_year: number;
  department_name: string;
  project_type: string;
  principal_investigator: string;
  manager_name?: string | null;
  manager_email: string;
  deadline: string;
  target_course_count: number;
  report_template_version_id?: number | null;
  status: string;
  notes?: string | null;
  last_activity_at: string;
  created_at: string;
  updated_at: string;
};

export type DashboardRow = {
  project_id: number;
  department_name: string;
  academic_year: number;
  completion_rate: number;
  risk_score: number;
  critical_count: number;
  warning_count: number;
  spec_done: string;
  competency_done: string;
  env_status: string;
  feedback_status: string;
  deadline: string;
  d_day: number;
  status: string;
};

export type Alert = {
  id: number;
  project_id: number;
  course_id?: number | null;
  alert_type: string;
  severity: "critical" | "warning" | "info";
  title: string;
  description?: string | null;
  evidence?: string | null;
  recommendation?: string | null;
  detected_by: string;
  status: string;
  risk_score: number;
  department_reply?: string | null;
  created_at: string;
  updated_at: string;
};

export type ProjectSummary = {
  project: Project;
  recognized_course_count: number;
  spec_done: number;
  competency_done: number;
  env_status: string;
  feedback_reflection_rate: number;
  critical_count: number;
  warning_count: number;
  risk_score: number;
  d_day: number;
  completion_rate: number;
  next_actions: string[];
};

export type UploadedFile = {
  id: number;
  project_id: number;
  file_name: string;
  file_type: string;
  category: string;
  parse_status: string;
  parse_error_message?: string | null;
  uploaded_by: number;
  version_number: number;
  is_active: boolean;
  created_at: string;
};

function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
  formData?: FormData
): Promise<T> {
  const headers = new Headers(options.headers || {});
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!formData) headers.set("Content-Type", "application/json");

  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
    body: formData ?? options.body,
  });

  if (!res.ok) {
    let detail = "요청 실패";
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }

  if (res.status === 204) return undefined as T;
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) return res.json();
  return res as unknown as T;
}

export async function login(email: string, password: string) {
  return api<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function me() {
  return api<User>("/auth/me");
}

export function downloadUrl(path: string) {
  const token = getToken();
  return `${API_URL}${path}${token ? `?token=${token}` : ""}`;
}

export async function downloadFile(path: string, filename: string) {
  const token = getToken();
  const res = await fetch(`${API_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error("다운로드 실패");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
