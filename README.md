# 교육과정 개발·개편 보고서 사전검증·컨설팅 시스템

연성대학교 AI 교육혁신본부용 제출 전 검증·컨설팅 운영 시스템입니다.

## 기술 스택

- Frontend: Next.js (TypeScript, Tailwind)
- Backend: FastAPI + SQLModel
- DB: SQLite(로컬) / PostgreSQL(Docker)
- 문서 파싱: pandas, openpyxl, HWPX, PDF
- LLM: OpenAI API (키 없으면 휴리스틱 폴백)

## 로컬 실행

### API

```bash
cd apps/api
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Web

```bash
cd apps/web
npm install
npm run dev
```

브라우저: http://localhost:3000

## 시드 계정

| 역할 | 이메일 | 비밀번호 |
|------|--------|----------|
| ADMIN | admin@yeonsung.ac.kr | admin1234 |
| CONSULTANT | consultant@yeonsung.ac.kr | consult1234 |
| DEPARTMENT | ai.dept@yeonsung.ac.kr | dept1234 |

## Docker

```bash
docker compose up --build
```
