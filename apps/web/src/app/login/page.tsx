"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { login } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const roleLogins = [
  {
    key: "admin",
    label: "사업 관리자",
    description: "과제·양식·성과 지표 관리",
    email: "admin@yeonsung.ac.kr",
    password: "admin1234",
  },
  {
    key: "consultant",
    label: "컨설턴트",
    description: "위험도 대시보드·알람 검수",
    email: "consultant@yeonsung.ac.kr",
    password: "consult1234",
  },
  {
    key: "department",
    label: "학과 작성자",
    description: "파일 업로드·수정본 제출",
    email: "ai.dept@yeonsung.ac.kr",
    password: "dept1234",
  },
] as const;

export default function LoginPage() {
  const { setToken, user } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeRole, setActiveRole] = useState<string | null>(null);

  useEffect(() => {
    if (user) router.replace("/dashboard");
  }, [user, router]);

  async function doLogin(nextEmail: string, nextPassword: string, roleKey?: string) {
    setLoading(true);
    setActiveRole(roleKey ?? null);
    setError("");
    try {
      const res = await login(nextEmail, nextPassword);
      setToken(res.access_token);
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "로그인 실패");
    } finally {
      setLoading(false);
      setActiveRole(null);
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    await doLogin(email, password);
  }

  return (
    <div className="mx-auto grid min-h-[80vh] max-w-5xl items-center gap-10 px-4 py-10 md:grid-cols-2">
      <section className="space-y-4">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--accent)]">
          Yeonsung AX
        </p>
        <h1 className="font-[family-name:var(--font-display)] text-4xl leading-tight font-bold md:text-5xl">
          교육과정 개발·개편 보고서
          <br />
          사전검증·컨설팅
        </h1>
        <p className="text-[var(--muted)] leading-relaxed">
          제출 전 누락·불일치·수준 미달을 자동 검증하고, 위험도 높은 학과부터
          컨설팅할 수 있는 운영 시스템입니다.
        </p>

        <div className="mt-6 flex items-center gap-4 rounded-2xl border border-[var(--line)] bg-white/70 p-4">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/access-qr.png"
            alt="서비스 접속 QR 코드"
            width={128}
            height={128}
            className="h-28 w-28 shrink-0 rounded-lg bg-white"
          />
          <div className="min-w-0 space-y-1">
            <p className="text-sm font-semibold">모바일로 접속하기</p>
            <p className="text-xs text-[var(--muted)]">
              QR 코드를 스캔하면 배포 사이트로 이동합니다.
            </p>
            <a
              href="https://curriculum-consulting-web.vercel.app"
              target="_blank"
              rel="noreferrer"
              className="block truncate text-xs font-medium text-[var(--accent)] underline-offset-2 hover:underline"
            >
              curriculum-consulting-web.vercel.app
            </a>
          </div>
        </div>
      </section>

      <section className="card p-6 md:p-8">
        <h2 className="mb-2 text-xl font-bold">검수 로그인</h2>
        <p className="mb-4 text-sm text-[var(--muted)]">
          유형별 버튼으로 바로 로그인하여 역할을 검수할 수 있습니다.
        </p>

        <div className="space-y-2">
          {roleLogins.map((role) => (
            <button
              key={role.key}
              type="button"
              className="btn btn-primary w-full justify-between text-left"
              disabled={loading}
              onClick={() => doLogin(role.email, role.password, role.key)}
            >
              <span>
                <span className="block text-base">{role.label}로 로그인</span>
                <span className="block text-xs font-normal opacity-90">{role.description}</span>
              </span>
              <span className="text-xs font-normal opacity-90">
                {loading && activeRole === role.key ? "로그인 중…" : "바로 시작"}
              </span>
            </button>
          ))}
        </div>

        {error && <p className="mt-3 text-sm text-[var(--danger)]">{error}</p>}

        <div className="my-6 h-px bg-[var(--line)]" />

        <h3 className="mb-3 text-sm font-semibold text-[var(--muted)]">직접 로그인</h3>
        <form className="space-y-3" onSubmit={onSubmit}>
          <div>
            <label className="mb-1 block text-sm text-[var(--muted)]">이메일</label>
            <input
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="이메일 입력"
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-sm text-[var(--muted)]">비밀번호</label>
            <input
              className="input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="비밀번호 입력"
              required
            />
          </div>
          <button className="btn btn-secondary w-full" disabled={loading}>
            {loading && !activeRole ? "로그인 중…" : "로그인"}
          </button>
        </form>
      </section>
    </div>
  );
}
