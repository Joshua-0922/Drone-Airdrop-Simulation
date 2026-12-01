# 논문 초안 (IROS 양식, 한국어)

- 양식: IEEE RAS 공식 `ieeeconf.cls` (http://ras.papercept.net/conferences/support/tex.php).
- Overleaf: 이 폴더를 통째로 올리고(또는 `paper_overleaf.zip` 업로드) 컴파일러는 기본값 **pdfLaTeX** 그대로 둔다. 한글은 `kotex`가 처리한다.
- 구조: `main.tex` + `sections/00–05_*.tex` + `refs.bib` + `figures/`.
- 수치: 각 절 파일 머리 주석에 출처 노트와 결과 파일 경로가 있다. 출처 없는 수치는 넣지 않는다.
- 참고문헌: `refs.bib`의 항목은 Crossref·arXiv·PMLR 기록으로 서지를 확인한 것만 실었다. 항목 위 주석에 미확인 필드를 적었다.
- 그림: `notes/figures/v7_fig_*.png` 사본(`isaac_lab/_fig_final_v7.py`로 재생성).
- 범위: 실기 비행 실험은 포함하지 않는다.

## 제출 전 확인할 것
1. 저자·소속(`main.tex`), 제목 확정.
2. `milspec8785c`: 저고도 Dryden 모델의 원 출처가 MIL-F-8785C인지 MIL-STD-1797A인지 원문 확인.
3. `zhai2026throw`: RA-L 권·쪽·DOI 발급 여부.
4. 관련 연구 절의 AeroThrow 서술은 arXiv v1 기준으로 확인했다(RA-L 게재본 미확인).
5. IROS 제출본은 영어여야 한다.
