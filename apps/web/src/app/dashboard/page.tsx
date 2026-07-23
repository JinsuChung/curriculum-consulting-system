"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type DashboardRow } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function DashboardPage() {
  const { user } = useAuth();
  const [rows, setRows] = useState<DashboardRow[]>([]);
  const [criticalOnly, setCriticalOnly] = useState(false);
  const [dueSoon, setDueSoon] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    const params = new URLSearchParams({ sort: "risk" });
    if (criticalOnly) params.set("critical_only", "true");
    if (dueSoon) params.set("due_within_days", "7");
    api<DashboardRow[]>(`/dashboard/consultant?${params}`)
      .then(setRows)
      .catch((e) => setError(e.message));
  }, [user, criticalOnly, dueSoon]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold">
            {user?.role === "DEPARTMENT_USER" ? "학과 진행 현황" : "컨설팅 대시보드"}
          </h1>
          <p className="mt-1 text-[var(--muted)]">
            위험도 순으로 우선 개입할 학과를 확인합니다.
          </p>
        </div>
        <div className="flex gap-2">
          <label className="btn btn-secondary text-sm">
            <input
              type="checkbox"
              checked={criticalOnly}
              onChange={(e) => setCriticalOnly(e.target.checked)}
              className="mr-2"
            />
            치명 알람만
          </label>
          <label className="btn btn-secondary text-sm">
            <input
              type="checkbox"
              checked={dueSoon}
              onChange={(e) => setDueSoon(e.target.checked)}
              className="mr-2"
            />
            D-7 이내
          </label>
        </div>
      </div>

      {error && <p className="text-[var(--danger)]">{error}</p>}

      <div className="card overflow-x-auto p-2">
        <table className="table">
          <thead>
            <tr>
              <th>학과</th>
              <th>완료율</th>
              <th>위험도</th>
              <th>치명</th>
              <th>경고</th>
              <th>명세표</th>
              <th>역량매칭</th>
              <th>환경분석</th>
              <th>환류</th>
              <th>마감</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.project_id}>
                <td className="font-semibold">
                  {r.department_name}
                  <div className="text-xs text-[var(--muted)]">{r.academic_year}학년도</div>
                </td>
                <td>{r.completion_rate}%</td>
                <td>
                  <span
                    className={`font-bold ${
                      r.risk_score >= 70
                        ? "text-[var(--danger)]"
                        : r.risk_score >= 40
                          ? "text-[var(--warn)]"
                          : "text-[var(--ok)]"
                    }`}
                  >
                    {r.risk_score}
                  </span>
                </td>
                <td>
                  <span className="badge badge-critical">{r.critical_count}</span>
                </td>
                <td>
                  <span className="badge badge-warning">{r.warning_count}</span>
                </td>
                <td>{r.spec_done}</td>
                <td>{r.competency_done}</td>
                <td>{r.env_status}</td>
                <td>{r.feedback_status}</td>
                <td>D-{r.d_day}</td>
                <td>
                  <Link className="btn btn-primary text-sm" href={`/projects/${r.project_id}`}>
                    열기
                  </Link>
                </td>
              </tr>
            ))}
            {!rows.length && (
              <tr>
                <td colSpan={11} className="py-10 text-center text-[var(--muted)]">
                  표시할 과제가 없습니다.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
