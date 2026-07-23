"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/lib/auth";

const links = [
  { href: "/dashboard", label: "대시보드", roles: ["ADMIN", "CONSULTANT", "DEPARTMENT_USER"] },
  { href: "/projects", label: "과제", roles: ["ADMIN", "CONSULTANT", "DEPARTMENT_USER"] },
  { href: "/projects/new", label: "과제 등록", roles: ["ADMIN", "CONSULTANT"] },
  { href: "/metrics", label: "성과 지표", roles: ["ADMIN", "CONSULTANT"] },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout, loading } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  const isPublic = pathname === "/" || pathname === "/login";

  useEffect(() => {
    if (!loading && !user && !isPublic) {
      router.replace("/login");
    }
  }, [loading, user, isPublic, router]);

  if (loading) {
    return (
      <div className="min-h-screen grid place-items-center text-[var(--muted)]">
        불러오는 중…
      </div>
    );
  }

  if (!user) {
    return <main className="mx-auto max-w-7xl px-4 py-4">{children}</main>;
  }

  const visible = links.filter((l) => l.roles.includes(user.role));

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-[var(--line)] bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3">
          <div className="flex items-center gap-6">
            <Link href="/dashboard" className="font-[family-name:var(--font-display)] text-xl font-bold tracking-tight">
              연성AX <span className="text-[var(--accent)]">커리큘럼 컨설팅</span>
            </Link>
            <nav className="hidden gap-1 md:flex">
              {visible.map((l) => (
                <Link
                  key={l.href}
                  href={l.href}
                  className={`rounded-lg px-3 py-2 text-sm font-medium ${
                    pathname.startsWith(l.href)
                      ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "text-[var(--muted)] hover:bg-black/5"
                  }`}
                >
                  {l.label}
                </Link>
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <div className="text-right">
              <div className="font-semibold">{user.full_name}</div>
              <div className="text-[var(--muted)]">
                {user.role}
                {user.department_name ? ` · ${user.department_name}` : ""}
              </div>
            </div>
            <button
              className="btn btn-secondary"
              onClick={() => {
                logout();
                router.push("/login");
              }}
            >
              로그아웃
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-8">{children}</main>
    </div>
  );
}
