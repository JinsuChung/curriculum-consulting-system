"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  api,
  downloadFile,
  type Alert,
  type ProjectSummary,
  type UploadedFile,
} from "@/lib/api";

type CourseRow = {
  id: number;
  course_name: string;
  grade?: number | null;
  semester?: number | null;
  credits?: number | null;
  course_type?: string | null;
};

type Comment = {
  id: number;
  comment: string;
  created_by: number;
  visible_to_department: boolean;
  sent_at?: string | null;
  created_at: string;
};

export default function ProjectDetailPage() {
  const params = useParams();
  const id = Number(params.id);
  const [summary, setSummary] = useState<ProjectSummary | null>(null);
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [courses, setCourses] = useState<CourseRow[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [commentText, setCommentText] = useState("");
  const [env, setEnv] = useState({
    internal_analysis: "",
    external_analysis: "",
    implication: "",
    curriculum_direction: "",
  });
  const [feedbackIssue, setFeedbackIssue] = useState("");
  const [feedbackReflected, setFeedbackReflected] = useState("");
  const [llmResult, setLlmResult] = useState<Record<string, unknown> | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);

  const reload = useCallback(async () => {
    const [s, f, a, c, e] = await Promise.all([
      api<ProjectSummary>(`/dashboard/projects/${id}/summary`),
      api<UploadedFile[]>(`/projects/${id}/files`),
      api<Alert[]>(`/projects/${id}/alerts`),
      api<CourseRow[]>(`/projects/${id}/courses`),
      api<{
        internal_analysis?: string;
        external_analysis?: string;
        implication?: string;
        curriculum_direction?: string;
      } | null>(`/projects/${id}/environment`),
    ]);
    setSummary(s);
    setFiles(f);
    setAlerts(a);
    setCourses(c);
    if (e) {
      setEnv({
        internal_analysis: e.internal_analysis || "",
        external_analysis: e.external_analysis || "",
        implication: e.implication || "",
        curriculum_direction: e.curriculum_direction || "",
      });
    }
  }, [id]);

  useEffect(() => {
    reload().catch((e) => setError(e.message));
  }, [reload]);

  useEffect(() => {
    if (!selectedAlert) return;
    api<Comment[]>(`/alerts/${selectedAlert.id}/comments`)
      .then(setComments)
      .catch(() => setComments([]));
  }, [selectedAlert]);

  async function onUpload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const fd = new FormData(form);
    setUploading(true);
    setError("");
    try {
      const result = await api<{
        next_recommended_action: string;
        alerts_created: number;
        extracted_course_count: number;
      }>(`/projects/${id}/files`, { method: "POST" }, fd);
      setMessage(
        `업로드 완료 · 교과목 ${result.extracted_course_count}개 · 알람 ${result.alerts_created}건 · ${result.next_recommended_action}`
      );
      form.reset();
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "업로드 실패");
    } finally {
      setUploading(false);
    }
  }

  async function saveEnv(e: FormEvent) {
    e.preventDefault();
    await api(`/projects/${id}/environment`, {
      method: "PUT",
      body: JSON.stringify(env),
    });
    setMessage("환경 분석이 저장되었습니다.");
    await reload();
  }

  async function addFeedback(e: FormEvent) {
    e.preventDefault();
    await api(`/projects/${id}/feedback-items`, {
      method: "POST",
      body: JSON.stringify({
        feedback_issue: feedbackIssue,
        reflected_content: feedbackReflected || null,
        reflection_status: feedbackReflected ? "반영" : "미반영",
      }),
    });
    setFeedbackIssue("");
    setFeedbackReflected("");
    setMessage("환류사항이 등록되었습니다.");
    await reload();
  }

  async function runLlm() {
    setMessage("LLM 검토 실행 중…");
    const result = await api<Record<string, unknown>>(`/projects/${id}/llm-review?force=true`, {
      method: "POST",
    });
    setLlmResult(result);
    setMessage("LLM 의미 검토가 완료되었습니다.");
    await reload();
  }

  async function updateAlertStatus(alert: Alert, status: string) {
    await api(`/alerts/${alert.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    await reload();
    setSelectedAlert({ ...alert, status });
  }

  async function submitComment(e: FormEvent) {
    e.preventDefault();
    if (!selectedAlert) return;
    await api(`/alerts/${selectedAlert.id}/comments`, {
      method: "POST",
      body: JSON.stringify({
        comment: commentText,
        visible_to_department: true,
        send_email: true,
      }),
    });
    setCommentText("");
    setMessage("컨설팅 피드백이 저장·발송(로그)되었습니다.");
    const list = await api<Comment[]>(`/alerts/${selectedAlert.id}/comments`);
    setComments(list);
    await reload();
  }

  if (!summary) {
    return <p className="text-[var(--muted)]">{error || "불러오는 중…"}</p>;
  }

  const p = summary.project;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold">
            {p.academic_year}학년도 {p.department_name}
          </h1>
          <p className="mt-1 text-[var(--muted)]">
            {p.project_type} · 책임자 {p.principal_investigator} · 마감 {p.deadline}
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn btn-secondary" onClick={() => api(`/projects/${id}/validate`, { method: "POST" }).then(reload)}>
            규칙 재검증
          </button>
          <button className="btn btn-primary" onClick={runLlm}>
            LLM 의미 검토
          </button>
        </div>
      </div>

      {(message || error) && (
        <div className={`card p-4 text-sm ${error ? "text-[var(--danger)]" : "text-[var(--ok)]"}`}>
          {error || message}
        </div>
      )}

      <section className="grid gap-4 md:grid-cols-4">
        {[
          ["완료율", `${summary.completion_rate}%`],
          ["위험도", String(summary.risk_score)],
          ["교과목", `${summary.recognized_course_count}/${p.target_course_count}`],
          ["명세/역량", `${summary.spec_done}/${summary.competency_done}`],
          ["환경분석", summary.env_status],
          ["환류 반영률", `${summary.feedback_reflection_rate}%`],
          ["치명/경고", `${summary.critical_count}/${summary.warning_count}`],
          ["D-day", `D-${summary.d_day}`],
        ].map(([k, v]) => (
          <div key={k} className="card p-4">
            <div className="text-xs text-[var(--muted)]">{k}</div>
            <div className="mt-1 text-xl font-bold">{v}</div>
          </div>
        ))}
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="mb-3 text-lg font-bold">파일 업로드</h2>
          <form className="space-y-3" onSubmit={onUpload}>
            <select className="input" name="category" defaultValue="OTHER">
              <option value="CURRICULUM">교육과정표 Excel/CSV</option>
              <option value="SPECIFICATION">교과목 명세표</option>
              <option value="COMPETENCY">역량 매칭표</option>
              <option value="FEEDBACK">환류사항</option>
              <option value="REPORT">보고서 HWPX/PDF/DOCX</option>
              <option value="OTHER">기타</option>
            </select>
            <input className="input" type="file" name="file" required />
            <button className="btn btn-primary" disabled={uploading}>
              {uploading ? "업로드·파싱 중…" : "업로드 및 검증"}
            </button>
          </form>
          <div className="mt-4 space-y-2">
            {files.map((f) => (
              <div key={f.id} className="flex items-center justify-between gap-2 rounded-xl border border-[var(--line)] px-3 py-2 text-sm">
                <div>
                  <div className="font-medium">{f.file_name}</div>
                  <div className="text-[var(--muted)]">
                    {f.category} · {f.parse_status} · v{f.version_number}
                  </div>
                </div>
                <button
                  className="btn btn-secondary text-xs"
                  onClick={() => downloadFile(`/files/${f.id}/download`, f.file_name)}
                >
                  다운로드
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5">
          <h2 className="mb-3 text-lg font-bold">다음 권장 작업</h2>
          <ul className="space-y-2 text-sm">
            {(summary.next_actions.length ? summary.next_actions : ["현재 치명 알람이 없습니다."]).map(
              (a) => (
                <li key={a} className="rounded-xl bg-[var(--accent-soft)] px-3 py-2">
                  {a}
                </li>
              )
            )}
          </ul>
          {llmResult && (
            <div className="mt-4 rounded-xl border border-[var(--line)] p-3 text-sm">
              <div className="font-semibold">
                LLM 판정: {String(llmResult.judgement)} ({String(llmResult.overall_score)}점)
              </div>
              <p className="mt-2 text-[var(--muted)]">{String(llmResult.summary_for_consultant || "")}</p>
            </div>
          )}
        </div>
      </section>

      <section className="card overflow-x-auto p-5">
        <h2 className="mb-3 text-lg font-bold">교육과정표</h2>
        <table className="table">
          <thead>
            <tr>
              <th>교과목명</th>
              <th>학년</th>
              <th>학기</th>
              <th>학점</th>
              <th>이수구분</th>
            </tr>
          </thead>
          <tbody>
            {courses.map((c) => (
              <tr key={c.id}>
                <td>{c.course_name}</td>
                <td>{c.grade ?? "-"}</td>
                <td>{c.semester ?? "-"}</td>
                <td>{c.credits ?? "-"}</td>
                <td>{c.course_type ?? "-"}</td>
              </tr>
            ))}
            {!courses.length && (
              <tr>
                <td colSpan={5} className="py-6 text-center text-[var(--muted)]">
                  교육과정표를 업로드해 주세요.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <form className="card space-y-3 p-5" onSubmit={saveEnv}>
          <h2 className="text-lg font-bold">내외부 환경 분석</h2>
          {(
            [
              ["internal_analysis", "내부 환경 분석"],
              ["external_analysis", "외부 환경 분석"],
              ["implication", "시사점"],
              ["curriculum_direction", "교육과정 개편 방향"],
            ] as const
          ).map(([key, label]) => (
            <div key={key}>
              <label className="mb-1 block text-sm text-[var(--muted)]">{label}</label>
              <textarea
                className="input min-h-24"
                value={env[key]}
                onChange={(e) => setEnv({ ...env, [key]: e.target.value })}
              />
            </div>
          ))}
          <button className="btn btn-primary" type="submit">
            환경 분석 저장
          </button>
        </form>

        <form className="card space-y-3 p-5" onSubmit={addFeedback}>
          <h2 className="text-lg font-bold">주요 환류사항</h2>
          <div>
            <label className="mb-1 block text-sm text-[var(--muted)]">환류/개선 요구</label>
            <textarea
              className="input min-h-24"
              value={feedbackIssue}
              onChange={(e) => setFeedbackIssue(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-sm text-[var(--muted)]">반영 내용</label>
            <textarea
              className="input min-h-24"
              value={feedbackReflected}
              onChange={(e) => setFeedbackReflected(e.target.value)}
            />
          </div>
          <button className="btn btn-primary" type="submit">
            환류사항 등록
          </button>
        </form>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="card p-5">
          <h2 className="mb-3 text-lg font-bold">검증 알람</h2>
          <div className="space-y-2">
            {alerts.map((a) => (
              <button
                key={a.id}
                className={`w-full rounded-xl border px-3 py-3 text-left transition ${
                  selectedAlert?.id === a.id
                    ? "border-[var(--accent)] bg-[var(--accent-soft)]"
                    : "border-[var(--line)] hover:bg-black/5"
                }`}
                onClick={() => setSelectedAlert(a)}
              >
                <div className="flex items-center gap-2">
                  <span className={`badge badge-${a.severity}`}>{a.severity}</span>
                  <span className="text-xs text-[var(--muted)]">{a.alert_type}</span>
                  <span className="ml-auto text-xs">{a.status}</span>
                </div>
                <div className="mt-1 font-semibold">{a.title}</div>
                <div className="mt-1 text-sm text-[var(--muted)] line-clamp-2">
                  {a.description || a.recommendation}
                </div>
              </button>
            ))}
            {!alerts.length && (
              <p className="text-sm text-[var(--muted)]">생성된 알람이 없습니다.</p>
            )}
          </div>
        </div>

        <div className="card p-5">
          <h2 className="mb-3 text-lg font-bold">알람 상세 · 컨설팅</h2>
          {!selectedAlert ? (
            <p className="text-sm text-[var(--muted)]">왼쪽에서 알람을 선택하세요.</p>
          ) : (
            <div className="space-y-3 text-sm">
              <div>
                <div className="font-bold">{selectedAlert.title}</div>
                <p className="mt-2 text-[var(--muted)]">{selectedAlert.description}</p>
                {selectedAlert.recommendation && (
                  <p className="mt-2 rounded-lg bg-[var(--accent-soft)] p-2">
                    권고: {selectedAlert.recommendation}
                  </p>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                {["검토중", "수정요청", "학과수정완료", "처리완료", "보류"].map((s) => (
                  <button
                    key={s}
                    className="btn btn-secondary text-xs"
                    onClick={() => updateAlertStatus(selectedAlert, s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <form className="space-y-2" onSubmit={submitComment}>
                <textarea
                  className="input min-h-24"
                  placeholder="컨설팅 코멘트"
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  required
                />
                <button className="btn btn-primary w-full" type="submit">
                  피드백 저장 및 이메일 알림
                </button>
              </form>
              <div className="space-y-2">
                {comments.map((c) => (
                  <div key={c.id} className="rounded-lg border border-[var(--line)] p-2">
                    <div className="text-xs text-[var(--muted)]">
                      {new Date(c.created_at).toLocaleString()}
                      {c.sent_at ? " · 발송됨" : ""}
                    </div>
                    <div className="mt-1">{c.comment}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
