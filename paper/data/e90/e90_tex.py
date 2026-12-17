"""exp_090: draft of table V (same columns as paper/assets/tables/table4_rules.tex plus the time difference in %)
from e90_stats.json (or e90_stats_main.json) -> table5_draft.tex"""
import json
import os

H = os.path.dirname(os.path.abspath(__file__))
f = f"{H}/e90_stats.json"
r = json.load(open(f if os.path.exists(f) else f"{H}/e90_stats_main.json"))
A, D = r["arm"], r["main"]
ROWS = [("CCv1.0", "CCIP 1.0"), ("CCv1.5", r"\quad 1.5"), ("CCv2.5", r"\quad 2.5"), ("WCv1.0", "바람 보정 CCIP 1.0"), ("WCv1.5", r"\quad 1.5"),
        ("WCv2.5", r"\quad 2.5"), ("HW", "정지 후 낙하"), ("NMv1.0", "NMPC 1.0"), ("NMv1.5", r"\quad 1.5"), ("NMv2.5", r"\quad 2.5")]


def cells(s, b=False):
    c = [f"{s['t'][0]:.2f}", f"{s['dl'][0]:.1f}", f"{s['cep50'][0]:.3f}", f"{s['cep90'][0]:.2f}", f"{s['s05'][0]:.1f}"]
    return " & ".join(rf"\textbf{{{x}}}" if b else x for x in c)


L = [r"% 초안 (exp_090, paper/data/e90/e90_stats.json). 잡음 관측, 같은 100 Hz 판정, 6.1 m, 맞춤 시나리오 600개.", r"\begin{table}[t]",
     r"\caption{\textnormal{기존 방법과의 비교. 마지막 두 열은 제안하는 방법에 대한 각 방법의 차이이며, 양수이면 그 방법의 오차가 크거나 시간이 길다}}", r"\label{tab:rules}",
     r"\centering", r"\scriptsize", r"\setlength{\tabcolsep}{1.1pt}", r"\begin{tabular}{@{}lcccccrr@{}}", r"\toprule",
     r"방법 & 시간 & 배달률 & 중앙값 & P90 & 0.5\,m & \multicolumn{1}{c}{중앙값} & \multicolumn{1}{c@{}}{시간} \\",
     r" & [s] & [\%] & [m] & [m] & 이내 & \multicolumn{1}{c}{차이 [\%]} & \multicolumn{1}{c@{}}{차이 [s] (\%)} \\", r"\midrule",
     f"기반 정책 & {cells(A['L0'])} & --- & --- \\\\",
     rf"\rowcolor{{propblue}}\textbf{{착지점 잔차(제안)}} & {cells(A['RMR'], True)} & 기준 & 기준 \\", r"\midrule"]
for k, n in ROWS:
    d = D[f"E90_{k}"]
    q = d["r50"]
    L.append(rf"{n} & {cells(A[f'E90_{k}'])} & ${q[0]:+.1f}$ {{\tiny[${q[1]:+.0f}$, ${q[2]:+.0f}$]}} & ${d['dt'][0]:+.2f}$ (${d['dt_pct'][0]:+.0f}$) \\")
L += [r"\bottomrule", r"\multicolumn{8}{@{}p{\linewidth}@{}}{\rule{0pt}{2.4ex}음영과 굵은 글씨는 제안하는 방법이다. 방법 뒤의 수는 통과 속도 [m/s], P90은 90 백분위, 괄호는 95\% 구간이다. 모든 방법에 학습에 사용한 관측 잡음과 지연을 적용하였고, 낙하 고도는 약 6.1\,m이다. 학습 기반 방법은 정책 3개가 600개씩, 기존 방법은 600개의 시나리오를 비행하였다.}",
      r"\end{tabular}", r"\end{table}"]
open(f"{H}/table5_draft.tex", "w").write("\n".join(L) + "\n")
print("\n".join(L))
