from pathlib import Path

import httpx

base = "http://127.0.0.1:8000"
root = Path(__file__).resolve().parents[3]


def main() -> None:
    c = httpx.Client(base_url=base, timeout=60)
    r = c.get("/health")
    print("health", r.status_code, r.json())

    r = c.post(
        "/auth/login",
        json={"email": "consultant@yeonsung.ac.kr", "password": "consult1234"},
    )
    print("login", r.status_code)
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    r = c.get("/auth/me", headers=h)
    print("me", r.json()["role"])

    projects = c.get("/projects", headers=h).json()
    print("projects", len(projects), projects[0]["department_name"])
    pid = projects[0]["id"]

    files = {
        "file": (
            "curriculum_sample.xlsx",
            (root / "sample_data" / "curriculum_sample.xlsx").read_bytes(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    }
    r = c.post(f"/projects/{pid}/files", headers=h, files=files, data={"category": "CURRICULUM"})
    print("upload", r.status_code)
    if r.status_code != 200:
        print(r.text)
        raise SystemExit(1)
    body = r.json()
    print(
        "courses",
        body["extracted_course_count"],
        "alerts",
        body["alerts_created"],
        body["next_recommended_action"],
    )

    files = {
        "file": (
            "feedback_sample.xlsx",
            (root / "sample_data" / "feedback_sample.xlsx").read_bytes(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    }
    r = c.post(f"/projects/{pid}/files", headers=h, files=files, data={"category": "FEEDBACK"})
    print("feedback upload", r.status_code)

    r = c.put(
        f"/projects/{pid}/environment",
        headers=h,
        json={
            "internal_analysis": "재학생 수요조사 결과 AI 활용 교육 요구가 증가함",
            "external_analysis": "산업계에서 생성형 AI 활용 역량 요구가 증가함",
            "implication": "실습 중심 AI 활용 교과목 확대 필요",
            "curriculum_direction": "생성형 AI 활용 교과목 신설 및 캡스톤 강화",
        },
    )
    print("env", r.status_code, r.json())

    r = c.post(f"/projects/{pid}/llm-review?force=true", headers=h)
    print("llm", r.status_code, r.json().get("judgement"), r.json().get("overall_score"))

    dash = c.get("/dashboard/consultant?sort=risk", headers=h).json()
    print("dashboard", [(x["department_name"], x["risk_score"], x["critical_count"]) for x in dash])

    summary = c.get(f"/dashboard/projects/{pid}/summary", headers=h).json()
    print("summary", summary["completion_rate"], summary["risk_score"])

    alerts = c.get(f"/projects/{pid}/alerts", headers=h).json()
    print("alerts", len(alerts))
    if alerts:
        aid = alerts[0]["id"]
        r = c.post(
            f"/alerts/{aid}/comments",
            headers=h,
            json={
                "comment": "명세표를 보완해 주세요",
                "visible_to_department": True,
                "send_email": True,
            },
        )
        print("comment", r.status_code)

    metrics = c.get("/metrics", headers=h).json()
    print("metrics", metrics["total_projects"], metrics["total_alerts"])
    print("ALL OK")


if __name__ == "__main__":
    main()
