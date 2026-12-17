# 논문에 쓸 그림과 표

목록, 자리, 캡션에 넣을 사실: `notes/research/paper_revision/60_full_outline.md` 13절.

- `figures/`: 본문 그림 1–8
- `tables/`: 본문 표 1–7과 `table_hyper`(학습 설정, 원고의 표 III), 알고리즘 1. 표 B1–B8은 원고에 쓰지 않는 자료(부록 없음) (각 파일 첫 줄에 출처)
- `preview_tables.pdf`: 표를 원고 양식으로 조판한 확인본(절·식 참조는 ??로 나옴)
- `scripts/`: 만드는 파일

| 그림 | 만드는 파일 | 자료 |
|---|---|---|
| 1 | `fig1_log_traj.py` → `fig1_pick.py`, `fig1_extract_mesh.py` → `fig1_make.py` | `scripts/fig1_flight.npz`, `fig1_mesh.npz` |
| 2 | `fig2_hardware.py` | 저장소 루트의 배경 제거 사진(커밋하지 않음, 완성한 그림만 커밋) |
| 3 | `build_tables.py` | `paper/sections/04_method.tex` |
| 4 | `fig4_scatter.py` | `paper/data/fig4/eval` (`run.sh`로 다시 평가) |
| 5 | `fig5_time_error.py` | `paper/data/pair/pair_stats.json`, `e90/e90_stats_main.json` |
| 6 | `fig6_wind.py` | `paper/data/r2exp`, `m4_fresh`, `e90/fig7_stats.json` |
| 7 | `fig7_conditions.py` | `paper/data/g3/g3_stats.json` |
| 8 | `fig8_ablation.py` | `paper/data/abl_fix/` |
| 학습 곡선 | `fig_train.py` | 학습 기록 |
| 산포도 | `fig_label_scatter.py` | `paper/data/label_scatter/` |

- 파일 이름의 번호는 개요의 번호이다. 원고의 번호는 나오는 순서를 따르므로 다를 수 있다.
- **2026-12-17부터 본문 표 1–7, `table_hyper`, 알고리즘 1은 새 원고(`main_r7.tex`)의 용어에 맞게 직접 고친 파일이다.** `build_tables.py`를 다시 돌리면 이전 원고의 글로 덮어쓰므로 이 파일들에는 쓰지 않는다.
- 표 다시 만들기: `BUILD=<임시 폴더> python3 scripts/build_tables.py` (TeX Live 필요, 원고는 읽기만 함)
- `fig1_render_isaac.py`는 Isaac Sim으로 직접 촬영하는 판이다. 드라이버 595에서는 렌더러가 멈춰 쓰지 못했다.
