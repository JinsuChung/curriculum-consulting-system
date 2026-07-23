"use client";

import { FormEvent, useEffect, useState } from "react";
import { api, downloadFile, type Project } from "@/lib/api";

type Metrics = {
  total_projects: number;
  total_alerts: number;
  resolved_alerts: number;
  alert_resolution_rate: number;
  avg_completion_rate: number;
  final_revision_requests: number;
  departments: Array<{
    department_name: string;
    completion_rate: number;
    risk_score: number;
    critical_count: number;
  }>;
};

export default function MetricsPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [form, setForm] = useState({
    project_id: 0,
    academic_year: 2027,
    request_count: 0,
    notes: "",
  });
  const [message, setMessage] = useState("");

  async function load() {
    const [m, p] = await Promise.all([
      api<Metrics>("/metrics"),
      api<Project[]>("/projects"),
    ]);
    setMetrics(m);
    setProjects(p);
    if (p[0]) {
      setForm((f) => ({
        ...f,
        project_id: p[0].id,
        academic_year: p[0].academic_year,
      }));
    }
  }

  useEffect(() => {
    load().catch((e) => setMessage(e.message));
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    await api("/metrics/final-revisions", {
      method: "POST",
      body: JSON.stringify(form),
    });
    setMessage("최종 제출 후 수정 요청 건수가 기록되었습니다.");
    await load();
  }

  if (!metrics) return <p className="text-[var(--muted)]">불러오는 중…</p>;

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold">성과 지표</h1>
          <p className="mt-1 text-[var(--muted)]">
            핵심 KPI: 최종 제출 후 수정 요청 건수 감소
          </p>
        </div>
        <button
          className="btn btn-primary"
          onClick={() => downloadFile("/metrics/export.xlsx", "metrics.xlsx")}
        >
          Excel 다운로드
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {[
          ["전체 과제", metrics.total_projects],
          ["전체 알람", metrics.total_alerts],
          ["처리 완료 알람", metrics.resolved_alerts],
          ["알람 처리율", `${metrics.alert_resolution_rate}%`],
          ["평균 완료율", `${metrics.avg_completion_rate}%`],
          ["최종 수정요청", metrics.final_revision_requests],
        ].map(([k, v]) => (
          <div key={String(k)} className="card p-5">
            <div className="text-sm text-[var(--muted)]">{k}</div>
            <div className="mt-2 text-3xl font-bold">{v}</div>
          </div>
        ))}
      </div>

      <div className="card overflow-x-auto p-5">
        <h2 className="mb-3 text-lg font-bold">학과별 현황</h2>
        <table className="table">
          <thead>
            <tr>
              <th>학과</th>
              <th>완료율</th>
              <th>위험도</th>
              <th>치명 알람</th>
            </tr>
          </thead>
          <tbody>
            {metrics.departments.map((d) => (
              <tr key={d.department_name}>
                <td>{d.department_name}</td>
                <td>{d.completion_rate}%</td>
                <td>{d.risk_score}</td>
                <td>{d.critical_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <form className="card max-w-xl space-y-3 p-5" onSubmit={onSubmit}>
        <h2 className="text-lg font-bold">최종 제출 후 수정 요청 기록</h2>
        <select
          className="input"
          value={form.project_id}
          onChange={(e) => setForm({ ...form, project_id: Number(e.target.value) })}
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.department_name} ({p.academic_year})
            </option>
          ))}
        </select>
        <input
          className="input"
          type="number"
          min={0}
          value={form.request_count}
          onChange={(e) => setForm({ ...form, request_count: Number(e.target.value) })}
        />
        <textarea
          className="input"
          placeholder="비고"
          value={form.notes}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
        <button className="btn btn-primary" type="submit">
          기록
        </button>
        {message && <p className="text-sm text-[var(--ok)]">{message}</p>}
      </form>
    </div>
  );
}
