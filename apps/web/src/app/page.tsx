"use client";

import Link from "next/link";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";

const ACCESS_URL = "https://curriculum-consulting-web.vercel.app";

export default function HomePage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) router.replace("/dashboard");
  }, [user, loading, router]);

  if (loading) {
    return (
      <div className="grid min-h-[70vh] place-items-center text-[var(--muted)]">
        불러오는 중…
      </div>
    );
  }

  if (user) return null;

  return (
    <div className="mx-auto grid min-h-[80vh] max-w-5xl items-center gap-10 px-4 py-10 md:grid-cols-2">
      <section className="space-y-5">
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
        <div className="flex flex-wrap gap-3">
          <Link href="/login" className="btn btn-primary">
            검수 로그인
          </Link>
          <a
            href={ACCESS_URL}
            target="_blank"
            rel="noreferrer"
            className="btn btn-secondary"
          >
            배포 사이트 열기
          </a>
        </div>
      </section>

      <section className="card flex flex-col items-center gap-4 p-8 text-center">
        <h2 className="text-lg font-bold">접속용 QR 코드</h2>
        <p className="text-sm text-[var(--muted)]">
          휴대폰으로 스캔하면 서비스에 바로 연결됩니다.
        </p>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/access-qr.png"
          alt="서비스 접속 QR 코드"
          width={220}
          height={220}
          className="rounded-xl bg-white p-3 shadow-sm"
        />
        <a
          href={ACCESS_URL}
          target="_blank"
          rel="noreferrer"
          className="break-all text-sm font-medium text-[var(--accent)] underline-offset-2 hover:underline"
        >
          {ACCESS_URL.replace("https://", "")}
        </a>
      </section>
    </div>
  );
}
