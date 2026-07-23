"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Project } from "@/lib/api";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Project[]>("/projects")
      .then(setProjects)
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold">과제 목록</h1>
          <p className="mt-1 text-[var(--muted)]">학년도·학과별 교육과정 개발·개편 과제</p>
        </div>
        <Link href="/projects/new" className="btn btn-primary">
          과제 등록
        </Link>
      </div>
      {error && <p className="text-[var(--danger)]">{error}</p>}
      <div className="grid gap-4 md:grid-cols-2">
        {projects.map((p) => (
          <Link key={p.id} href={`/projects/${p.id}`} className="card block p-5 transition hover:-translate-y-0.5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold">{p.department_name}</h2>
                <p className="text-sm text-[var(--muted)]">
                  {p.academic_year}학년도 · {p.project_type}
                </p>
              </div>
              <span className="badge badge-info">{p.status}</span>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2 text-sm">
              <div>연구책임자: {p.principal_investigator}</div>
              <div>대상 교과목: {p.target_course_count}개</div>
              <div>마감: {p.deadline}</div>
              <div>담당: {p.manager_email}</div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
