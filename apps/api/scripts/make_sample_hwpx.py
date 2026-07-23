"""최소 HWPX(zip+xml) 샘플 생성."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "sample_data" / "report_sample.hwpx"

SECTION = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<hs:sec xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section"
 xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">
  <hp:p><hp:run><hp:t>내부 환경 분석</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>재학생 수요조사 결과 AI 활용 교육 요구가 증가하고 있습니다.</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>외부 환경 분석</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>산업계에서 생성형 AI 활용 역량 요구가 증가하고 있습니다.</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>시사점</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>실습 중심 교과목 확대가 필요합니다.</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>교육과정 개편 방향</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>생성형 AI 활용 교과목을 신설합니다.</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>전공핵심역량</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>AI 문제해결 역량과 디지털 협업 역량을 정의합니다.</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>주요 환류</hp:t></hp:run></hp:p>
  <hp:p><hp:run><hp:t>실습 비중 부족에 대한 개선 요구가 있었습니다.</hp:t></hp:run></hp:p>
</hs:sec>
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w") as zf:
        zf.writestr("mimetype", "application/hwp+zip")
        zf.writestr("Contents/section0.xml", SECTION)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
