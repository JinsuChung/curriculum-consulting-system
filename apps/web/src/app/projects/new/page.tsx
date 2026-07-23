"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";

type Template = { id: number; name: string; version: string; academic_year: number };

export default function NewProjectPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [templates, setTemplates] = useState<Template[]>([]);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    academic_year: 2027,
    department_name: "",
    project_type: "개편",
    principal_investigator: "",
    manager_name: "",
    manager_email: "",
    deadline: "2027-11-30",
    target_course_count: 10,
    report_template_version_id: undefined as number | undefined,
    notes: "",
  });

  useEffect(() => {
    api<Template[]>("/projects/templates").then((t) => {
      setTemplates(t);
      if (t[0]) setForm((f) => ({ ...f, report_template_version_id: t[0].id }));
    });
  }, []);

  if (user && user.role === "DEPARTMENT_USER") {
    return <p className="text-[var(--danger)]">과제 등록 권한이 없습니다.</p>;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const project = await api<{ id: number }>("/projects", {
        method: "POST",
        body: JSON.stringify(form),
      });
      router.push(`/projects/${project.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "등록 실패");
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold">과제 등록</h1>
        <p className="mt-1 text-[var(--muted)]">학과·학년도·대상 교과목 수를 기준으로 검증을 시작합니다.</p>
      </div>
      <form className="card space-y-4 p-6" onSubmit={onSubmit}>
        {[
          ["department_name", "학과명", "text"],
          ["academic_year", "학년도", "number"],
          ["principal_investigator", "연구책임자", "text"],
          ["manager_name", "담당자", "text"],
          ["manager_email", "이메일", "email"],
          ["deadline", "마감일", "date"],
          ["target_course_count", "대상 교과목 수", "number"],
        ].map(([key, label, type]) => (
          <div key={key}>
            <label className="mb-1 block text-sm text-[var(--muted)]">{label}</label>
            <input
              className="input"
              type={type}
              required={key !== "manager_name"}
              value={String(form[key as keyof typeof form] ?? "")}
              onChange={(e) =>
                setForm({
                  ...form,
                  [key]: type === "number" ? Number(e.target.value) : e.target.value,
                })
              }
            />
          </div>
        ))}
        <div>
          <label className="mb-1 block text-sm text-[var(--muted)]">개발/개편 구분</label>
          <select
            className="input"
            value={form.project_type}
            onChange={(e) => setForm({ ...form, project_type: e.target.value })}
          >
            <option value="개발">개발</option>
            <option value="개편">개편</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm text-[var(--muted)]">보고서 양식 버전</label>
          <select
            className="input"
            value={form.report_template_version_id ?? ""}
            onChange={(e) =>
              setForm({ ...form, report_template_version_id: Number(e.target.value) || undefined })
            }
          >
            {templates.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name} ({t.version})
              </option>
            ))}
          </select>
        </div>
        {error && <p className="text-[var(--danger)]">{error}</p>}
        <button className="btn btn-primary" type="submit">
          등록
        </button>
      </form>
    </div>
  );
}
