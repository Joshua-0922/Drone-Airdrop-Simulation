# 논문 그림·표 원자료

컨테이너 `isaac-verify:/tmp`에 있던 평가 결과 중 논문 그림 5장과 표에 실제로 쓰인 파일만 같은 폴더 구조로 옮긴 것이다(473개, 약 30 MB).

| 폴더 | 내용 |
|------|------|
| `stat10/stats.json` | 모든 점추정값과 95% 부트스트랩 구간. 그림 4장(CDF 제외)과 표가 이 파일만 읽는다 |
| `stat10/tables_v7_body.md` | 표의 마크다운 원본 |
| `grus8/pool`, `wind9/eval`, `base9/eval` | L0 단독과 기준선(T0·T2) 에피소드별 평가 JSON |
| `hand9/eval` | L0 + RMR |
| `gru10/eval` | L0 + GRU |
| `a9x/eval` | 교차 주입 3×3 |

평가 JSON 하나는 평가 시드 하나(200 에피소드)이고, 파일 이름은 `{팔}_{L0 시드}_{조건}_s{평가 시드}.json`이다.

## 다른 컴퓨터에서 그림 고치기

필요한 것은 Python과 `numpy`, `matplotlib`뿐이다(Isaac 불필요). 저장소 최상위에서:

```bash
pip install numpy matplotlib
PAPER_DATA=paper/data python isaac_lab/_fig_final_v7.py --out paper/figures
```

그림의 색·글꼴·축·범례는 `isaac_lab/_fig_final_v7.py`에서 고친다. 통계를 다시 계산하려면(약 1분) 먼저
`PAPER_DATA=paper/data python isaac_lab/_stat10_boot.py`를 실행한다. 난수 시드가 고정이라 `stats.json`이 그대로 재현된다.

2026-12-02 확인: 이 폴더만으로 `stats.json`이 동일하게, 그림 5장이 `paper/figures/`와 바이트 단위로 동일하게 재생성된다(컨테이너의 matplotlib 기준. 버전이 다르면 픽셀은 조금 달라질 수 있다).
