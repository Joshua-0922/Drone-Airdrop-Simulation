"""Figure 2: photographs (background removed by the authors) of the airframe and the release mechanism."""
import os; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); R = f"{H}/../../.."
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 7.5})
I = []
for f in ("drone_배경제거.png", "물체투하_배경제거.png"):
    i = Image.open(f"{R}/{f}").convert("RGBA"); b = Image.new("RGB", i.size, "white"); b.paste(i, mask=i.split()[-1]); I.append(b.crop(i.getbbox()))
fig, ax = plt.subplots(2, 1, figsize=(3.45, 3.55), height_ratios=[1.45, 1]); fig.subplots_adjust(0.01, 0.06, 0.99, 1, hspace=0.16)
for a, i, t in zip(ax, I, ("(a) 기체", "(b) 낙하 장치")): a.imshow(i); a.axis("off"); a.text(0.5, -0.03, t, transform=a.transAxes, ha="center", va="top")
b = ax[1]; w, h = I[1].size
for s, xy, tx in (("카메라", (0.19, 0.66), (0.10, 0.95)), ("페이로드", (0.50, 0.85), (0.36, 0.97)), ("연결 링크", (0.655, 0.53), (0.70, 0.95)), ("서보", (0.80, 0.47), (0.93, 0.80))):
    b.annotate(s, (xy[0] * w, xy[1] * h), xytext=(tx[0] * w, tx[1] * h), ha="center", va="center", fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.6, color="#444"))
fig.savefig(f"{H}/../figures/fig2_hardware.png", dpi=300)
