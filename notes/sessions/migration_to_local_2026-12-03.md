---
date: 2026-12-03
tags: [session, migration, environment, backup]
status: complete
type: session
---

# 서버(GCP L4) → 로컬 PC 이전 안내

GCP 서버 `g2-standard-16-nvidia-l4-dev`를 삭제하고 로컬 PC(RTX 5070 Ti 16 GB, Ryzen 9800X3D)로 옮긴다. 이 노트만 읽고 이어서 작업할 수 있도록 적는다.

관련: [[daily/daily_2026-11-30]] · [[sessions/commands]] · [[research/isaac_lab_architecture]] · [[00_index]]

## 가진 것
- 저장소: GitHub `main`(코드, 노트, 논문). 2026-12-03 기준 푸시되지 않은 커밋 없음.
- 백업: `backup_2026-12-02.tar.zst`(4.56 GB, SHA-256 `d0f7ff109ba254bc1e446bfa15024ada23878f67507732db76bba0837bca12bd`). git에 없는 것만 들어 있다. 목차는 압축 안의 `MANIFEST.txt`.

| 압축 안 경로 | 내용 | 로컬에서 놓을 곳 |
|---|---|---|
| `isaac_verify/tmp.tar` | Isaac 컨테이너 `/tmp`: L0 체크포인트, RMR·GRU 가중치, 덤프, 평가 JSON | 새 Isaac 컨테이너의 `/tmp`(노트의 경로가 그대로 맞는다) |
| `isaac_verify/workspace.tar` | 예전 학습 로그·v19 웜스타트 | 필요할 때만 |
| `host/sitl_results.tar` | SITL 결과(`gz_*`, `gzd_*`) | 노트에는 `/opt/drone-airdrop/` 아래로 적혀 있다 |
| `harmonic/` | SITL 컨테이너 `/tmp`, PX4 기체 설정 6개 | 기체 설정은 저장소 `gazebo_models/px4_airframes`에도 있다 |
| `repo_untracked/ignored.tar` | 예전 SAC 체크포인트·영상·wandb 기록 | 저장소 루트에서 풀면 제자리 |
| `git/` | stash 1개(패치·번들), `isaac-worktree` 미커밋 변경 | 필요할 때만 `git apply` |
| `claude/claude_home.tar` | Claude Code 메모리, 대화 기록, 전역 지침 | 아래 "Claude Code" 참조 |
| `env/` | pip 목록, PX4 버전, 이미지 목록 | 환경 재구성 시 대조용 |

압축에 없는 것: wandb 키(`.wandb.env`), SSH 키. Docker 이미지와 PX4 빌드는 다시 만든다.

## 로컬 환경 재구성
1. Linux + Docker + NVIDIA Container Toolkit, GPU 드라이버 580 이상.
2. Isaac: `nvcr.io/nvidia/isaac-sim:5.1.0`을 받고 `drone_drop_system/docker/Dockerfile`로 `isaac-lab-local:580`을 빌드한다. 컨테이너 이름은 `isaac-verify`로 맞춘다. kit python에 pip로 설치할 때는 `--no-deps`와 numpy 1.26.4 고정(`env/isaac_verify_pip_freeze.txt`와 대조).
3. 컨테이너에 `isaac_verify/tmp.tar`를 `/tmp`에 풀고, `docker cp isaac_lab/. isaac-verify:/tmp/rebuild/`.
4. 확인: 단위테스트 → L0 seed 1 paired eval 1회가 기존 값(DR 1.0 L0 0.320 m, RMR 0.204 m, 600 ep)과 맞는지 본다.
5. SITL: Gazebo Harmonic + ROS 2 Humble + PX4 v1.15.4 이미지를 다시 구성한다(서버에서는 Artifact Registry 이미지 `drone-airdrop:latest` 안에서 PX4를 빌드해 썼다). 저장소의 `gazebo_models`, `ros2_ws`를 `/workspace`에 마운트하고 `run_sitl_matrix.sh` 앞부분의 기체 설정 복사 단계를 따른다.
6. 학습 속도 기준(서버): 2048 환경에서 iteration당 18.5 s, VRAM 약 3.5 GB.

## Claude Code
- 메모리: `claude/claude_home.tar`의 `projects/-opt-drone-airdrop-Drone-Airdrop-Simulation/memory/`를 로컬의 `~/.claude/projects/<로컬 저장소 경로를 -로 바꾼 이름>/memory/`에 복사한다. 저장소를 로컬에서도 `/opt/drone-airdrop/Drone-Airdrop-Simulation`에 두면 이름이 같아 그대로 쓸 수 있다.
- 메모리의 `project_state.md`, `isaac_container_access.md`에는 서버 기준 경로가 적혀 있다. 이전 뒤 한 번 갱신한다.
- 대화 기록(`*.jsonl`)은 참고용이다. 새 세션은 `CLAUDE.md`, `MEMORY.md`, 최근 daily 노트로 시작하면 된다.

## 다음 작업
[[daily/daily_2026-11-30]]의 "내일 할 일".
