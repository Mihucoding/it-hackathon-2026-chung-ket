"""EDA bộ dữ liệu Chung kết: đọc các file đề, vẽ hình vào eda/fig/ và ghi hai bảng số bang_ma.csv, bang_manh.csv.

Chỉ cần Python 3.10 trở lên và matplotlib. Chạy được với bất kỳ thư mục file nào đúng định dạng đề:
  git clone https://github.com/miqua2308/dataset-FinalHackathon.git ../de_ck
  uv run --with matplotlib python eda/eda_chung_ket.py ../de_ck
Muốn thử trên file khác mà không ghi đè kết quả của 11 mã thì thêm --out <thư mục khác>.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Polygon as DaGiac  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

GOC = Path(__file__).resolve().parent
CHU, PHU, LUOI = "#191919", "#666666", "#e5e5e5"
XANH, CAM, NGOC = "#257de0", "#f47230", "#00b894"
BAC_CO = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]           # S -> XL: một màu, đậm dần
BAC_MANH = {"lớn": "#0f4a96", "vừa": "#338ced", "nhỏ": "#b0b0b0"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": CHU, "axes.edgecolor": LUOI, "axes.labelcolor": PHU,
    "xtick.color": PHU, "ytick.color": CHU, "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "axes.titlelocation": "left", "axes.titlesize": 11, "axes.titlecolor": PHU, "xtick.major.size": 0, "ytick.major.size": 0})

# đoán từ tên chi tiết (BK, FLY, WB, SLV, COLLAR, CUFF...) và hình; đề không ghi
LOAI_HANG = {**dict.fromkeys(("228", "282626", "44720", "9968", "PPJ-QJM-002"), " (quần dài)"), **dict.fromkeys(("232161", "Z80252", "V3207-BLUE"), " (quần/váy ngắn)"),
             "54304": " (áo)", "IN51": " (áo)", "dev3-105": " (túi)"}
Dinh = list[list[float]]
# nghĩa tiếng Việt đoán theo đầu tên chi tiết (thử từ trên xuống); tên nào không chắc thì để trống
NGHIA = [("BKYK", "đô sau"), ("BKPKT", "túi sau"), ("BKP", "túi sau"), ("BPK", "túi sau"), ("BK", "thân sau"), ("TSTRONG", ""), ("TST", "thân sau trái"), ("TSP", "thân sau phải"), ("TT", "thân trước"),
         ("FRVE", "nẹp ve"), ("FRP2", ""), ("FRPT", ""), ("FRPK", ""), ("FRP", "thân trước"), ("FR", "thân trước"), ("FP", "thân trước"), ("FT", "thân trước"), ("FLY", "nẹp khóa"), ("FLE", ""),
         ("FL", "thân trước"), ("WB", "cạp"), ("LN", "cạp"), ("LT", "cạp trước"), ("LS", "cạp sau"), ("PASS", "dây passant"), ("PS", "dây passant"), ("LOOP", "dây passant"), ("PKT", "túi"),
         ("TUISAU", "túi sau"), ("TUI", "túi"), ("COIN", "túi đồng xu"), ("CN", "túi đồng xu"), ("FAC", "đáp túi"), ("FC", "đáp túi"), ("BG", "nẹp khóa"), ("YK", "đô"), ("YOK", "đô"),
         ("SLV", "tay áo"), ("COLLAR", "cổ áo"), ("CUFF", "măng sét"), ("HEM", "lai áo"), ("BAGDAP", "đáp túi"), ("BAGNEP", "nẹp túi"), ("CHOTTHUN", "chốt thun"), ("NEPVE", "nẹp ve"),
         ("NEPCHE", "nẹp che"), ("NEPTUI", "nẹp túi"), ("NEPDK", "nẹp dây kéo"), ("NEP", "nẹp"), ("COI", "cơi túi"), ("DAP", "đáp túi"), ("DAYTREO", "dây treo"), ("DAY", "dây"), ("NAP", "nắp túi"),
         ("DEMMATCAO", "đệm mắt cáo"), ("DEM", "miếng đệm"), ("THAN", "thân túi")]


# ---------------------------------------------------------------- hình học
def dien_tich(v: Dinh) -> float:
    """Diện tích đa giác (mm²)."""
    return abs(sum(v[i - 1][0] * v[i][1] - v[i][0] * v[i - 1][1] for i in range(len(v)))) / 2


def chu_vi(v: Dinh) -> float:
    return sum(math.dist(v[i - 1], v[i]) for i in range(len(v)))


def bao_loi(v: Dinh) -> Dinh:
    """Bao lồi (Andrew)."""
    p = sorted(map(tuple, v))

    def nua(q: list) -> list:
        r: list = []
        for c in q:
            while len(r) > 1 and (r[-1][0] - r[-2][0]) * (c[1] - r[-2][1]) <= (r[-1][1] - r[-2][1]) * (c[0] - r[-2][0]):
                r.pop()
            r.append(c)
        return r[:-1]
    return nua(p) + nua(p[::-1])


def khung_nho_nhat(v: Dinh) -> float:
    """Diện tích hình chữ nhật nhỏ nhất bao được mảnh khi cho xoay tự do (một cạnh trùng cạnh bao lồi)."""
    h, kq = bao_loi(v), math.inf
    for i in range(len(h)):
        dx, dy = h[i][0] - h[i - 1][0], h[i][1] - h[i - 1][1]
        doc_, ngang = [x * dx + y * dy for x, y in h], [y * dx - x * dy for x, y in h]
        kq = min(kq, (max(doc_) - min(doc_)) * (max(ngang) - min(ngang)) / (dx * dx + dy * dy))
    return kq


def tu_cat(v: Dinh) -> bool:
    """Có hai cạnh không kề nhau cắt nhau thật sự không."""
    def phia(a: list, b: list, c: list) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    n = len(v)
    return any(phia(v[i - 1], v[i], v[j - 1]) * phia(v[i - 1], v[i], v[j]) < 0 and phia(v[j - 1], v[j], v[i - 1]) * phia(v[j - 1], v[j], v[i]) < 0
               for i in range(n) for j in range(i + 2, n) if (j + 1) % n != i)


def _toi_vien(p: list[float], v: Dinh) -> float:
    """Khoảng cách từ điểm tới viền đa giác."""
    kq = math.inf
    for i in range(len(v)):
        (ax, ay), (bx, by) = v[i - 1], v[i]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / ((dx * dx + dy * dy) or 1)))
        kq = min(kq, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
    return kq


def _giua(v: Dinh, sx: int = 1, sy: int = 1) -> Dinh:
    """Lật theo dấu sx, sy rồi đưa tâm khung về gốc. sx = sy = -1 là quay 180 độ."""
    xs, ys = [x for x, _ in v], [y for _, y in v]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return [[sx * (x - cx), sy * (y - cy)] for x, y in v]


def trung_nhau(a: Dinh, b: Dinh, sai: float) -> bool:
    """Hai hình đã đưa về tâm có viền lệch nhau không quá `sai` mm."""
    return max(max(_toi_vien(p, b) for p in a), max(_toi_vien(p, a) for p in b)) <= sai


# ---------------------------------------------------------------- đọc và tính
def doc(thu_muc: Path) -> dict[str, dict[str, Any]]:
    """{mã: {W, don, co: {cỡ: [mảnh]}}}; mỗi mảnh thêm diện tích, dài, ngang, hạng lớn/vừa/nhỏ."""
    ra = {}
    for f in sorted(thu_muc.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if "pieces" not in d or "order" not in d:
            continue
        co: dict[str, list] = defaultdict(list)
        for p in d["pieces"]:
            v = p["vertices"]
            xs, ys = [x for x, _ in v], [y for _, y in v]
            co[p["size"]].append({"id": p["id"], "sl": p["quantity"], "v": v, "dt": dien_tich(v), "dai": max(xs) - min(xs),
                                  "ngang": max(ys) - min(ys), "cv": chu_vi(v), "loi": dien_tich(bao_loi(v))})
        for ds in co.values():
            to = max(p["dt"] for p in ds)
            for p in ds:
                p["hang"] = "lớn" if p["dt"] >= 0.25 * to else "vừa" if p["dt"] >= 0.05 * to else "nhỏ"
        ra[f.stem.removesuffix("-pcs").removesuffix("-100CT")] = {"W": d["W"], "don": {k: n for k, n in d["order"].items() if n}, "co": dict(co)}
    return ra


def giua_co(d: dict[str, Any]) -> str:
    """Cỡ dùng làm đại diện: M nếu có, không thì cỡ ở giữa."""
    ten = list(d["don"])
    return "M" if "M" in ten else ten[len(ten) // 2]


def m2_bo(ds: list[dict]) -> float:
    return sum(p["dt"] * p["sl"] for p in ds) / 1e6


def ti_le(ds: list[dict], dk: Any) -> float:
    """Phần diện tích (0–1) của các mảnh thỏa `dk`."""
    return sum(p["dt"] * p["sl"] for p in ds if dk(p)) / sum(p["dt"] * p["sl"] for p in ds)


def so(x: float, le: int = 1) -> str:
    """Số kiểu Việt: 1.234,5."""
    return f"{x:,.{le}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


# ---------------------------------------------------------------- khung vẽ
def khung(tieu_de: str, phu: str, cao: float, cot: int = 1, hang: int = 1, **k: Any) -> tuple[Any, Any]:
    """Hình rộng 10 inch, tiêu đề là kết luận, dòng phụ nói đang vẽ gì."""
    fig, ax = plt.subplots(hang, cot, figsize=(10, cao), layout="constrained", **k)
    fig.suptitle(tieu_de, x=0.01, ha="left", fontsize=14, fontweight="bold", color=CHU)
    fig.text(0.0, 1.0, "", fontsize=1)
    fig.supxlabel(phu, x=0.01, ha="left", fontsize=9.5, color=PHU)
    return fig, ax


def luu(fig: Any, ra: Path, ten: str) -> None:
    fig.savefig(ra / f"{ten}.png", dpi=170, facecolor="#ffffff")
    plt.close(fig)
    print("đã vẽ", ra / f"{ten}.png")


def cot_ngang(ax: Any, ten: list[str], gia_tri: list[float], nhan: list[str], mau: str = XANH) -> None:
    """Thanh ngang một chuỗi, nhãn ở đầu thanh."""
    ax.barh(range(len(ten)), gia_tri, height=0.6, color=mau)
    for i, (g, n) in enumerate(zip(gia_tri, nhan)):
        ax.text(g, i, "  " + n, va="center", fontsize=10, color=CHU)
    ax.set_yticks(range(len(ten)), ten)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_xlim(0, max(gia_tri) * 1.22)


def chong(ax: Any, ten: list[str], phan: list[tuple[str, str, list[float]]], nhan: Any = None, chu_trang: tuple = ()) -> None:
    """Thanh ngang chồng: [(tên, màu, giá trị)]; giữa hai đoạn có khe trắng."""
    trai = [0.0] * len(ten)
    for t, m, g in phan:
        ax.barh(range(len(ten)), g, left=trai, height=0.62, color=m, edgecolor="white", linewidth=1.4, label=t)
        if nhan:
            for i, x in enumerate(g):
                s = nhan(x)
                if s:
                    ax.text(trai[i] + x / 2, i, s, ha="center", va="center", fontsize=9, color="white" if t in chu_trang else CHU)
        trai = [a + b for a, b in zip(trai, g)]
    ax.set_yticks(range(len(ten)), ten)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)


# ---------------------------------------------------------------- trong dữ liệu có gì
def h_mo_xe(D: dict, ra: Path) -> None:
    """Mổ xẻ một file đề: bên trái là chữ trong file, bên phải là thứ nó mô tả."""
    t = "228" if "228" in D else next(iter(D))
    d = D[t]
    c = giua_co(d)
    p = max((q for q in d["co"][c] if not q["id"].endswith("-DX")), key=lambda q: q["dt"])
    v, W, bo = p["v"], d["W"], sum(q["sl"] for q in d["co"][c])
    so_muc = sum(map(len, d["co"].values()))
    fig = plt.figure(figsize=(10, 8.6), layout="constrained")
    fig.suptitle("Một file đề chỉ có ba thứ: khổ vải, số lượng từng cỡ, và hình của từng chi tiết", x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.supxlabel(f"File {t}.json. Có {len(d['co'][c])} loại chi tiết × {len(d['co'])} cỡ = {so_muc} mục; một bộ cỡ {c} gồm {bo} mảnh. Chiều dài vải, cách xếp và số lớp không có trong file: mình phải tìm.",
                  x=0.01, ha="left", fontsize=9.5, color=PHU)
    o = fig.subplots(3, 2, width_ratios=[1, 1.45], height_ratios=[0.78, 1.0, 1.6])
    don = ",\n   ".join(f'"{k}": {n}' for k, n in d["don"].items())
    dinh = ",\n    ".join(f"[{x:g}, {y:g}]" for x, y in v[:4])
    chu = [("W: khổ vải (mm)", f'"W": {W}', "Mỗi file một khổ cố định, đọc từ file.\nNgười dùng không được đổi số này."),
           ("order: số sản phẩm phải cắt", f'"order": {{\n   {don}\n}}', "Cắt đúng từng cỡ, không thừa, không thiếu.\nCỡ nào không có ở đây thì không cắt."),
           ("pieces: mỗi chi tiết của mỗi cỡ là một mục", f'"pieces": [\n {{"id": "{p["id"]}",\n  "size": "{c}",\n  "quantity": {p["sl"]},\n  "vertices": [\n    {dinh},\n    ... đủ {len(v)} đỉnh\n  ]}},\n  ... đủ {so_muc} mục\n]', "quantity: một sản phẩm cần mấy mảnh này.\nvertices: đi theo viền, đơn vị mm, ở góc 0°.")]
    for a, (de, noi, them) in zip(o[:, 0], chu):
        a.set_facecolor("#f4f4f4")
        a.set(xticks=[], yticks=[], xlim=(0, 1), ylim=(0, 1))
        a.spines[:].set_visible(False)
        a.set_title(de, color=CHU, fontweight="bold")
        a.text(0.04, 0.94, noi, va="top", family="DejaVu Sans Mono", fontsize=10.5, linespacing=1.3)
        a.text(0.04, 0.05, them, va="bottom", fontsize=10, color=PHU, linespacing=1.35)
    # khổ vải
    a = o[0, 1]
    a.add_patch(DaGiac([(0, 0), (5200, 0), (5060, W * 0.25), (5250, W * 0.5), (5060, W * 0.75), (5200, W), (0, W)], facecolor="#dbe9fb", edgecolor=CHU, linewidth=1.2))
    a.annotate("", (-170, 0), (-170, W), arrowprops={"arrowstyle": "<->", "color": CHU})
    a.text(-260, W / 2, f"{so(W, 0)} mm", rotation=90, ha="right", va="center", fontsize=10.5, fontweight="bold")
    a.text(2550, W / 2, "cây vải: bề ngang cố định,\nchiều dài dùng càng ít càng tốt", ha="center", va="center", fontsize=11)
    a.set(xlim=(-650, 5300), ylim=(-60, W + 60), aspect="equal")
    # đơn hàng: mỗi ô 5 sản phẩm
    a, x0 = o[1, 1], 0.0
    for k, m in zip(d["don"], BAC_CO if len(d["don"]) == 4 else [BAC_CO[1]] * len(d["don"])):
        n = math.ceil(d["don"][k] / 5)
        for i in range(n):
            a.add_patch(DaGiac([(x0 + i % 6 + u, i // 6 + w) for u, w in ((0.06, 0.06), (0.94, 0.06), (0.94, 0.94), (0.06, 0.94))], facecolor=m))
        a.text(x0 + 3, n / 6 + 0.75 + (n % 6 > 0) * 0.35, f"{k}: {d['don'][k]}", ha="center", va="bottom", fontsize=11, fontweight="bold")
        x0 += 7.6
    cao = max(d["don"].values()) / 30
    a.text(x0 + 0.2, cao / 2, f"tổng {so(sum(d['don'].values()), 0)}\nsản phẩm\n\nmỗi ô là\n5 sản phẩm", va="center", fontsize=10.5)
    a.set(xlim=(-0.3, x0 + 6), ylim=(-0.2, cao + 2.4), aspect="equal")
    # một chi tiết với các đỉnh
    a = o[2, 1]
    a.add_patch(DaGiac(v, facecolor="#cfe2fa", edgecolor=XANH, linewidth=1.4))
    a.scatter(*zip(*v), s=17, color=CHU, zorder=3)
    dai, ngang = p["dai"], p["ngang"]
    for i, (dx, dy, ha) in enumerate(((-8, 0, "right"), (0, -13, "center"), (4, -13, "left"))):
        a.annotate(f"đỉnh {i + 1}" if i == 0 else str(i + 1), v[i], xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=9.5, fontweight="bold")
    a.annotate("", (0, -45), (dai, -45), arrowprops={"arrowstyle": "<->", "color": CHU})
    a.text(dai / 2, -62, f"dài {so(dai, 0)} mm, theo chiều dài vải (trục x)", ha="center", va="top", fontsize=10.5)
    a.annotate("", (dai + 40, 0), (dai + 40, ngang), arrowprops={"arrowstyle": "<->", "color": CHU})
    a.text(dai + 58, ngang / 2, f"ngang {so(ngang, 0)} mm,\ntheo khổ vải (trục y)", rotation=90, ha="left", va="center", fontsize=10.5, multialignment="center")
    a.text(dai * 0.47, ngang * 0.5, f"{p['id']}{', ' + nghia(p['id']) if nghia(p['id']) else ''}, cỡ {c}\n{len(v)} đỉnh, đỉnh cuối nối về đỉnh 1", ha="center", va="center", fontsize=11)
    a.set(xlim=(-190, dai + 190), ylim=(-130, ngang + 25), aspect="equal")
    for a in o[:, 1]:
        a.axis("off")
    luu(fig, ra, "ds_00_file_de")


def nghia(ten: str) -> str:
    """Nghĩa tiếng Việt đoán theo tên chi tiết; không chắc thì trả về chuỗi rỗng."""
    return next((n for d, n in NGHIA if ten.startswith(d)), "")


def h_bo_rap(D: dict, ra: Path) -> None:
    """Mỗi mã một hình: đủ mọi chi tiết của một bộ, kèm tên, nghĩa, kích thước, số lượng."""
    RONG, DONG, CHU_MM = 3400, 47, 25  # bề rộng hình (mm rập), chiều cao một dòng chữ, bề rộng một ký tự
    for t, d in D.items():
        c = giua_co(d)
        ds, y0 = d["co"][c], 0.0
        fig, a = plt.subplots(figsize=(10, 6))
        for ten_nhom, phong, nhom in (("Mảnh lớn và vừa, cùng tỷ lệ", 1, [p for p in ds if p["hang"] != "nhỏ"]), ("Mảnh nhỏ, vẽ to gấp đôi", 2, [p for p in ds if p["hang"] == "nhỏ"])):
            if not nhom:
                continue
            a.text(0, -y0, ten_nhom, fontsize=10.5, color=PHU, va="top")
            y0 += 85
            dat: list[tuple[float, float, float, float]] = []  # ô đã đặt: x, y, rộng, cao
            for p in sorted(nhom, key=lambda p: (-round(p["ngang"] / 60), -p["dt"])):
                chu = [p["id"] + (f"  ×{p['sl']}" if p["sl"] > 1 else ""), *filter(None, [nghia(p["id"])]), f"{p['dai']:.0f} × {p['ngang']:.0f}"]
                w = max(p["dai"] * phong, max(len(chu[0]) * 1.28, *(len(s) for s in chu[1:])) * CHU_MM) + 55
                h = p["ngang"] * phong + 14 + DONG * len(chu) + 45
                y, x = min((max((q[1] + q[3] for q in dat if q[0] < x + w and x < q[0] + q[2]), default=0.0), x) for x in [0.0] + [q[0] + q[2] for q in dat] if x + w <= RONG + 60)
                dat.append((x, y, w, h))
                x1, y1 = min(q[0] for q in p["v"]), min(q[1] for q in p["v"])
                duoi = -(y0 + y + p["ngang"] * phong)
                a.add_patch(DaGiac([(x + (q[0] - x1) * phong, duoi + (q[1] - y1) * phong) for q in p["v"]], facecolor=BAC_MANH[p["hang"]]))
                for i, s in enumerate(chu):
                    a.text(x, duoi - 14 - DONG * i, s, fontsize=9.5 if i == 0 else 9, fontweight="bold" if i == 0 else "normal", color=CHU if i == 0 else PHU, va="top")
            y0 += max(q[1] + q[3] for q in dat) + 25
        a.set(xlim=(-10, RONG), ylim=(-y0, 10), aspect="equal")
        a.axis("off")
        cao = y0 * 9.8 / RONG
        fig.set_size_inches(10, cao + 1.15)
        a.set_position([0.01, 0.42 / (cao + 1.15), 0.98, cao / (cao + 1.15)])
        n, bo = sum(d["don"].values()), sum(p["sl"] for p in ds)
        fig.text(0.012, 1 - 0.1 / (cao + 1.15), f"{t}{LOAI_HANG.get(t, '')}: một sản phẩm cỡ {c} gồm {bo} mảnh, {len(ds)} loại", fontsize=14, fontweight="bold", va="top")
        fig.text(0.012, 1 - 0.4 / (cao + 1.15), f"Khổ vải {so(d['W'], 0)} mm. Đơn {', '.join(f'{k} {v}' for k, v in d['don'].items())}: {so(n, 0)} sản phẩm, tức {so(n * bo, 0)} mảnh phải cắt.", fontsize=11, color=PHU, va="top")
        fig.text(0.012, 0.1 / (cao + 1.15), "Đậm: tên trong file. Dòng giữa: nghĩa đoán theo tên. Số: dài × ngang (mm). Chiều ngang của hình là chiều dài vải.", fontsize=9.5, color=PHU)
        x = RONG - 560
        a.plot([x, x + 500], [-22, -22], color=CHU, linewidth=2.5, solid_capstyle="butt")
        a.text(x - 20, -22, "thước 500 mm", ha="right", va="center", fontsize=9.5)
        luu(fig, ra, f"ds_{t}")


# ---------------------------------------------------------------- các hình
def h_rap(D: dict, ra: Path) -> None:
    """Bộ rập của từng mã, cùng tỷ lệ, đặt cạnh khổ vải."""
    hang = math.ceil((len(D) + 1) / 2)
    fig, ax = khung("Không chỉ có quần: đề có quần dài, quần và váy ngắn, áo, cả túi",
                    "Một bộ cỡ M của từng mã, cùng tỷ lệ. Vạch đen: khổ vải; chiều ngang của hình: chiều dài vải. \n×n: số mảnh giống hệt nhau trong một bộ. Loại hàng là đoán từ tên chi tiết, đề không ghi.", 2.35 * hang, 2, hang)
    o = ax.ravel()
    for a, (ten, d) in zip(o, D.items()):
        W, ds = d["W"], sorted(d["co"][giua_co(d)], key=lambda p: -p["dt"])
        cot: list[list[float]] = []  # mỗi cột: [x, rộng, y đã dùng]
        for p in ds:
            for c in cot:
                if c[2] + p["ngang"] <= W and p["dai"] <= c[1]:
                    break
            else:
                c = [cot[-1][0] + cot[-1][1] + 45 if cot else 0, p["dai"], 0.0]
                cot.append(c)
            x, y = c[0] - min(q[0] for q in p["v"]), c[2] - min(q[1] for q in p["v"])
            a.add_patch(DaGiac([(x + q[0], y + q[1]) for q in p["v"]], facecolor=BAC_MANH[p["hang"]], edgecolor="white", linewidth=0.8))
            if p["sl"] > 1:
                a.text(c[0] + p["dai"] / 2, c[2] + p["ngang"] / 2, f"×{p['sl']}", ha="center", va="center", fontsize=8,
                       color=CHU if p["hang"] == "nhỏ" or p["dai"] < 120 else "white")
            c[2] += p["ngang"] + 35
        a.plot([-45, -45], [0, W], color=CHU, linewidth=2.5, solid_capstyle="butt")
        a.set(xlim=(-110, 3150), ylim=(-30, 1530), aspect="equal")
        a.axis("off")
        a.set_title(f"{ten}{LOAI_HANG.get(ten, '')}: {sum(p['sl'] for p in ds)} mảnh, {so(m2_bo(ds), 2)} m²", color=CHU, fontsize=11, fontweight="bold")
    for a in o[len(D):]:
        a.axis("off")
    o[len(D)].legend(handles=[Patch(color=m, label=f"mảnh {t} ({g} mảnh to nhất)") for (t, m), g in zip(BAC_MANH.items(), ("từ 25% diện tích", "5–25%", "dưới 5%"))],
                     loc="center left", frameon=False, fontsize=11)
    luu(fig, ra, "ck_01_rap")


def h_don(D: dict, ra: Path) -> None:
    """Số sản phẩm theo cỡ và diện tích chi tiết của cả đơn."""
    ten = sorted(D, key=lambda t: -sum(D[t]["don"].values()))
    co = ["S", "M", "L", "XL"]
    tong = [sum(D[t]["don"].values()) for t in ten]
    m2 = [sum(n * m2_bo(D[t]["co"][c]) for c, n in D[t]["don"].items()) for t in ten]
    fig, (a, b) = khung("Số sản phẩm chênh nhau tới 2,5 lần, nhưng mười đơn đều cần khoảng 900 m² chi tiết",
                        "Trái: số sản phẩm theo cỡ. Phải: tổng diện tích chi tiết phải cắt; bằng nhau nên mười đơn nặng ngang nhau khi BGK cộng dồn.", 5.4, 2, width_ratios=[1.9, 1])
    chong(a, ten, [(c, m, [D[t]["don"].get(c, 0) for t in ten]) for c, m in zip(co, BAC_CO)], lambda x: f"{x:.0f}" if x >= 80 else "", ("L", "XL", "M"))
    for i, t in enumerate(tong):
        a.text(t, i, f"  {so(t, 0)}", va="center", fontsize=10.5, fontweight="bold")
    a.set_xlim(0, max(tong) * 1.13)
    a.legend(ncols=4, loc="lower left", bbox_to_anchor=(0, 1), frameon=False, handlelength=1, columnspacing=1.2)
    cot_ngang(b, [""] * len(ten), m2, [f"{so(x, 0)} m²" for x in m2])
    luu(fig, ra, "ck_02_don_hang")


def h_manh(D: dict, ra: Path) -> None:
    """Mảnh lớn/vừa/nhỏ: phần diện tích và phần số mảnh."""
    X = {t: d["co"][giua_co(d)] for t, d in D.items()}
    ten = sorted(X, key=lambda t: -ti_le(X[t], lambda p: p["hang"] == "lớn"))
    fig, (a, b) = khung("Vài mảnh lớn chiếm 70–87% diện tích; mảnh nhỏ đông nhưng chỉ chiếm dưới 8%",
                        "Một bộ cỡ M. Mảnh lớn: từ 25% diện tích mảnh to nhất. Mảnh nhỏ: dưới 5%.", 5.2, 2)
    dt = [(h, BAC_MANH[h], [100 * ti_le(X[t], lambda p, h=h: p["hang"] == h) for t in ten]) for h in BAC_MANH]
    sm = [(h, BAC_MANH[h], [sum(p["sl"] for p in X[t] if p["hang"] == h) for t in ten]) for h in BAC_MANH]
    chong(a, ten, dt, lambda x: f"{x:.0f}" if x >= 7 else "", ("lớn", "vừa"))
    chong(b, [""] * len(ten), sm, lambda x: f"{x:.0f}" if x else "", ("lớn", "vừa"))
    a.set_title("% diện tích một bộ", pad=24)
    b.set_title("số mảnh một bộ", pad=24)
    a.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 0.985), frameon=False, handlelength=1, columnspacing=1.2)
    luu(fig, ra, "ck_03_co_cau_manh")


def h_kich_thuoc(D: dict, ra: Path) -> None:
    """Mỗi chấm một chi tiết cỡ M: dài theo vải và phần khổ nó chiếm."""
    fig, a = khung("Thân quần chiếm 16–32% khổ vải: mỗi cột chỉ chồng được 3–6 mảnh",
                   "Mỗi chấm là một chi tiết cỡ M của 11 mã (hai bên trái, phải thường trùng một chấm). Trục dọc: phần khổ vải mà chi tiết chiếm.", 5.6)
    for h in ("nhỏ", "vừa", "lớn"):
        P = [(p["dai"], 100 * p["ngang"] / d["W"]) for d in D.values() for p in d["co"][giua_co(d)] if p["hang"] == h]
        a.scatter(*zip(*P), s=46 if h == "lớn" else 28, color=BAC_MANH[h], edgecolor="white", linewidth=0.8, label=f"mảnh {h} ({len(P)} loại)", zorder=3)
    for k in (2, 3, 4, 5):
        a.axhline(100 / k, color=LUOI, linewidth=1, zorder=1)
        a.text(1545, 100 / k, f"{k} mảnh/khổ", fontsize=9, color=PHU, va="center", ha="right", backgroundcolor="white")
    ngoai = sorted(((p["ngang"] / d["W"], p["dai"], t, p) for t, d in D.items() for p in d["co"][giua_co(d)] if p["ngang"] > 0.5 * d["W"]), key=lambda x: x[0])
    for _, x, t, p in ngoai:
        a.annotate(f"{t} {p['id']}", (x, 100 * p["ngang"] / D[t]["W"]), xytext=(9, 0), textcoords="offset points", fontsize=9, va="center", color=CHU)
    for t, d in D.items():
        for p in d["co"][giua_co(d)]:
            if p["dai"] > 1200:
                a.annotate(f"{t} {p['id']}", (p["dai"], 100 * p["ngang"] / d["W"]), xytext=(0, 9), textcoords="offset points", fontsize=9, ha="center", color=CHU)
    a.set(xlabel="chiều dài theo vải (mm)", ylabel="% khổ vải", xlim=(0, 1560), ylim=(0, 82))
    a.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 1), frameon=False, handletextpad=0.3)
    luu(fig, ra, "ck_04_kich_thuoc")


def h_co(D: dict, ra: Path) -> dict[str, list[float]]:
    """Các cỡ lệch cỡ M bao nhiêu về diện tích, chiều dài, bề ngang (mảnh lớn, trung bình theo diện tích)."""
    ten = [t for t in D if len(D[t]["don"]) > 1 and "M" in D[t]["don"]]

    def tb(d: dict, c: str, k: str) -> float:
        goc = {p["id"]: p for p in d["co"]["M"] if p["hang"] == "lớn"}
        q = [(p[k] / goc[p["id"]][k], goc[p["id"]]["dt"] * p["sl"]) for p in d["co"][c] if p["id"] in goc]
        return 100 * (sum(x * w for x, w in q) / sum(w for _, w in q) - 1)

    do = {"diện tích một bộ": lambda d, c: 100 * (m2_bo(d["co"][c]) / m2_bo(d["co"]["M"]) - 1), "chiều dài mảnh lớn": lambda d, c: tb(d, c, "dai"), "bề ngang mảnh lớn": lambda d, c: tb(d, c, "ngang")}
    ten.sort(key=lambda t: -(do["diện tích một bộ"](D[t], "XL") - do["diện tích một bộ"](D[t], "S")))
    fig, ax = khung("Cỡ lớn lên chủ yếu theo bề ngang, chiều dài gần như giữ nguyên",
                    "Lệch so với cỡ M, tính bằng %. Chiều dài và bề ngang là trung bình của các mảnh lớn, theo diện tích.", 5.2, 3, sharey=True)
    ra_so: dict[str, list[float]] = {}
    for a, (nh, f) in zip(ax, do.items()):
        for i, t in enumerate(ten):
            g = [f(D[t], c) if c in D[t]["don"] else math.nan for c in ("S", "L", "XL")]
            ra_so.setdefault(t, []).extend(g)
            a.plot([min(g), max(g)], [i, i], color=LUOI, linewidth=2, zorder=1)
            for x, m in zip(g, (BAC_CO[0], BAC_CO[2], BAC_CO[3])):
                a.scatter(x, i, s=62, color=m, edgecolor="white", linewidth=1.5, zorder=3)
        a.axvline(0, color=PHU, linewidth=1, zorder=0)
        a.set(title=nh, xlim=(-15, 25), xticks=[-10, 0, 10, 20], xticklabels=["−10%", "cỡ M", "+10%", "+20%"])
        a.grid(axis="x", color=LUOI, linewidth=0.8)
        a.spines["left"].set_visible(False)
    ax[0].set_yticks(range(len(ten)), ten)
    ax[0].invert_yaxis()
    fig.legend(handles=[Line2D([], [], marker="o", linestyle="", color=m, markersize=8, label=c) for c, m in (("S", BAC_CO[0]), ("L", BAC_CO[2]), ("XL", BAC_CO[3]))],
               ncols=3, loc="outside upper right", frameon=False, handletextpad=0.2)
    luu(fig, ra, "ck_05_chenh_co")
    return ra_so


def guong_quay(ds: list[dict]) -> tuple[dict[str, str], set[str]]:
    """({mảnh: mảnh đối gương với nó}, {mảnh quay 180 độ vẫn như cũ}); lệch viền cho phép 1% cỡ mảnh, tối thiểu 3 mm."""
    G = {p["id"]: _giua(p["v"]) for p in ds}
    lat = {p["id"]: _giua(p["v"], 1, -1) for p in ds}
    quay = {p["id"]: _giua(p["v"], -1, -1) for p in ds}
    kich = {p["id"]: (p["dai"], p["ngang"]) for p in ds}
    sai = {i: max(3.0, 0.01 * math.hypot(*kich[i])) for i in G}
    cap = {i: j for i in G for j in G if i != j and math.dist(kich[i], kich[j]) < 2 * sai[i] and trung_nhau(lat[i], G[j], sai[i])}
    return cap, {i for i in G if trung_nhau(quay[i], G[i], sai[i])}


def h_guong(D: dict, ra: Path) -> dict[str, tuple[float, float]]:
    """Phần diện tích là cặp đối gương trái–phải, và phần tự trùng khi quay 180 độ."""
    kq = {}
    for t, d in D.items():
        ds = d["co"][giua_co(d)]
        cap, doi = guong_quay(ds)
        kq[t] = (100 * ti_le(ds, lambda p: p["id"] in cap and p["id"] not in doi), 100 * ti_le(ds, lambda p: p["id"] in doi))
    ten = sorted(kq, key=lambda t: -kq[t][0])
    fig, a = khung("Thân trái và thân phải đối gương nhau; rất ít mảnh quay 180° mà vẫn như cũ",
                   "% diện tích một bộ cỡ M. Hai hình coi là trùng khi viền lệch không quá 1% cỡ mảnh. Đề cấm lật nên mỗi bên là một hình riêng.", 5.0)
    chong(a, ten, [("cặp đối gương", XANH, [kq[t][0] for t in ten]), ("quay 180° vẫn trùng", CAM, [kq[t][1] for t in ten]), ("còn lại", "#dcdcdc", [100 - sum(kq[t]) for t in ten])],
          lambda x: f"{x:.0f}" if x >= 4 else "", ("cặp đối gương",))
    a.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 1), frameon=False, handlelength=1, columnspacing=1.4)
    luu(fig, ra, "ck_06_doi_guong")
    return kq


def h_khe(D: dict, ra: Path) -> dict[str, float]:
    """Mỗi mảnh nở 0,5 mm quanh viền thì tốn thêm bao nhiêu phần trăm diện tích."""
    k = {}
    for t, d in D.items():
        tu = sum(n * p["cv"] * p["sl"] for c, n in d["don"].items() for p in d["co"][c])
        k[t] = 100 * 0.5 * tu / sum(n * p["dt"] * p["sl"] for c, n in d["don"].items() for p in d["co"][c])
    ten = sorted(k, key=lambda t: -k[t])
    fig, a = khung("Đề cho chi tiết chạm nhau: bỏ khe 1 mm của lõi cũ đáng giá tối đa 0,6–1 điểm hiệu suất",
                   "Phần vải mất cho khe 1 mm = 0,5 mm × chu vi ÷ diện tích chi tiết, tính trên cả đơn. Đây là mức trần theo hình học, không phải số đo.", 4.8)
    cot_ngang(a, ten, [k[t] for t in ten], [f"{so(k[t], 2)}%" for t in ten])
    luu(fig, ra, "ck_07_khe")
    return k


def h_ban(D: dict, ra: Path, hs: float = 0.86) -> None:
    """Số bộ vừa một sơ đồ theo chiều dài bàn, ở một mức hiệu suất giả định."""
    dai = (6, 10, 15)
    tb = {t: sum(n * m2_bo(d["co"][c]) for c, n in d["don"].items()) / sum(d["don"].values()) / (d["W"] / 1000) / hs for t, d in D.items()}
    ten = sorted(tb, key=lambda t: tb[t])
    fig, a = khung("Cùng bàn 10 m, có mã xếp được 19 bộ, có mã chỉ 7: giá trị đề xuất phải theo mã",
                   f"Số bộ trọn vẹn (cỡ trung bình của đơn) nằm vừa một sơ đồ nếu hiệu suất {100 * hs:.0f}%. Số trong ngoặc: mét vải mỗi sản phẩm ở mức đó.", 5.2)
    for i, t in enumerate(ten):
        g = [x / tb[t] for x in dai]
        a.plot([g[0], g[-1]], [i, i], color=LUOI, linewidth=2, zorder=1)
        for x, m in zip(g, (BAC_CO[0], BAC_CO[2], BAC_CO[3])):
            a.scatter(x, i, s=70, color=m, edgecolor="white", linewidth=1.5, zorder=3)
            a.text(x, i - 0.32, f"{math.floor(x)}", ha="center", va="bottom", fontsize=9, color=PHU)
    a.set_yticks(range(len(ten)), [f"{t} ({so(tb[t], 2)} m)" for t in ten])
    a.set(ylim=(len(ten) - 0.5, -0.9), xlim=(0, None), xlabel="số bộ trên một sơ đồ")
    a.legend(handles=[Line2D([], [], marker="o", linestyle="", color=m, markersize=8, label=f"bàn {x} m") for x, m in zip(dai, (BAC_CO[0], BAC_CO[2], BAC_CO[3]))],
             ncols=3, loc="lower left", bbox_to_anchor=(0, 1), frameon=False, handletextpad=0.2)
    luu(fig, ra, "ck_08_ban_cat")


def lap_khung(ds: list[dict]) -> float:
    """% diện tích khung chữ nhật (cạnh dọc theo vải) mà mảnh lấp được, trung bình theo diện tích."""
    return 100 * sum(p["dt"] * p["sl"] * p["dt"] / (p["dai"] * p["ngang"]) for p in ds) / sum(p["dt"] * p["sl"] for p in ds)


def h_nhay_co(D: dict, ra: Path) -> None:
    """Chồng viền bốn cỡ của mảnh to nhất mỗi mã, trùng góc dưới bên trái."""
    ten = [t for t in D if len(D[t]["don"]) > 1]
    to = {t: max(D[t]["co"][giua_co(D[t])], key=lambda p: p["dt"])["id"] for t in ten}
    g = {t: {c: next(p for p in D[t]["co"][c] if p["id"] == to[t]) for c in D[t]["don"]} for t in ten}
    hang = [ten[i:i + 3] for i in range(0, len(ten) + 1, 3)]  # luôn chừa một ô cho chú giải
    cao = [max((g[t][c]["ngang"] for t in h for c in g[t]), default=300) + 25 for h in hang]
    fig, ax = khung("Chồng bốn cỡ lên nhau: mảnh to ra theo bề ngang, chiều dài gần như trùng nhau",
                    "Mảnh to nhất của mỗi mã, trùng góc dưới bên trái, cùng tỷ lệ. Chiều ngang của hình là chiều dài vải. Số: từ cỡ nhỏ nhất đến cỡ lớn nhất.",
                    sum(cao) * 3.15 / 1085 + 0.62 * len(hang) + 0.7, 3, len(hang), height_ratios=cao)
    for a in ax.ravel():
        a.axis("off")
    for t, a in zip(ten, ax.ravel()):
        for c, m in zip(("S", "M", "L", "XL"), BAC_CO):
            v = g[t][c]["v"] if c in g[t] else []
            x0, y0 = min((q[0] for q in v), default=0), min((q[1] for q in v), default=0)
            a.plot([q[0] - x0 for q in v + v[:1]], [q[1] - y0 for q in v + v[:1]], color=m, linewidth=1.8)
        dau, cuoi = list(g[t].values())[0], list(g[t].values())[-1]
        a.set(xlim=(-15, 1070), ylim=(-15, cao[ten.index(t) // 3] - 10), aspect="equal", anchor="SW")
        a.set_title(f"{t}, mảnh {to[t]}\ndài {dau['dai']:.0f}→{cuoi['dai']:.0f}, ngang {dau['ngang']:.0f}→{cuoi['ngang']:.0f} mm", color=CHU, fontsize=10.5)
    ax.ravel()[len(ten)].legend(handles=[Line2D([], [], color=m, linewidth=2.5, label=f"cỡ {c}") for c, m in zip(("S", "M", "L", "XL"), BAC_CO)], loc="center left", frameon=False, fontsize=12)
    luu(fig, ra, "ck_09_nhay_co")


def dac_trung(ds: list[dict]) -> dict[str, float]:
    """Sáu đặc trưng của một bộ, cùng cách tính với cột trong vong_loai.csv."""
    tong = sum(p["dt"] * p["sl"] for p in ds)
    return {"m2_bo": tong / 1e6, "so_loai": len(ds), "so_manh": sum(p["sl"] for p in ds), "dinh_max": max(len(p["v"]) for p in ds),
            "lap_khung_nho_nhat": 100 * sum(p["dt"] * p["sl"] * p["dt"] / khung_nho_nhat(p["v"]) for p in ds) / tong,
            "do_loi": 100 * sum(p["dt"] * p["sl"] * p["dt"] / p["loi"] for p in ds) / tong}


def h_vong_loai(D: dict, ra: Path, bang_cu: Path) -> dict[str, list[float]]:
    """So các mã với 1.000 đề train vòng loại (vong_loai.csv)."""
    cu = list(csv.DictReader(bang_cu.open(encoding="utf-8")))
    moi = [dac_trung(d["co"][giua_co(d)]) for d in D.values()]
    do = [("m² chi tiết một bộ", "m2_bo", 2), ("số loại chi tiết", "so_loai", 0), ("số mảnh một bộ", "so_manh", 0),
          ("số đỉnh của mảnh nhiều đỉnh nhất", "dinh_max", 0), ("% lấp khung chữ nhật nhỏ nhất", "lap_khung_nho_nhat", 0), ("độ lồi (%)", "do_loi", 0)]
    fig, ax = khung("Khác vòng loại: mỗi bộ to gấp đôi, nhiều loại chi tiết hơn, hình vuông vắn hơn",
                    "Cột xám: phân bố của 1.000 đề train vòng loại (eda/vong_loai.csv). Vạch xanh: từng mã của đề mới, cỡ M. Số: trung vị.", 5.6, 3, 2)
    ra_so = {}
    for a, (nh, k, le) in zip(ax.ravel(), do):
        c, m = [float(r[k]) for r in cu], [r[k] for r in moi]
        lo, hi = min(c + m), max(c + m)
        n, _, _ = a.hist(c, bins=26, range=(lo, hi), color="#d2d2d2", edgecolor="white", linewidth=0.6)
        a.vlines(m, -0.16 * max(n), -0.03 * max(n), color=XANH, linewidth=2)
        a.axhline(0, color=LUOI, linewidth=1)
        q = (statistics.median(c), statistics.median(m))
        a.set_title(f"{nh}\nvòng loại {so(q[0], le)}, đề mới {so(q[1], le)}", color=CHU, fontsize=10.5)
        a.set(yticks=[], ylim=(-0.2 * max(n), None))
        a.xaxis.set_major_locator(MaxNLocator(5))
        a.xaxis.set_major_formatter(lambda x, _: f"{x:g}".replace(".", ","))
        for s in ("left", "bottom"):
            a.spines[s].set_visible(False)
        ra_so[nh] = [q[0], q[1], *m]
    luu(fig, ra, "ck_10_so_vong_loai")
    return ra_so


def h_do_kho(D: dict, ra: Path, moc: Path) -> None:
    """Độ lấp khung của rập so với hiệu suất đo được của mốc (moc.csv)."""
    r = [x for x in csv.DictReader(moc.open(encoding="utf-8")) if x["ma"] in D]
    x, y = [lap_khung(D[i["ma"]]["co"][giua_co(D[i["ma"]])]) for i in r], [float(i["hieu_suat"]) for i in r]
    fig, a = khung("Mã nào rập lấp kín khung chữ nhật hơn thì xếp khít hơn",
                   f"10 mã, {r[0]['ghi_chu']}. Hệ số tương quan r = {so(statistics.correlation(x, y), 2)}.", 5.2)
    a.scatter(x, y, s=80, color=XANH, edgecolor="white", linewidth=1.5, zorder=3)
    for i, u, v in zip(r, x, y):
        a.annotate(i["ma"], (u, v), xytext=(8, 0), textcoords="offset points", va="center", fontsize=10)
    a.set(xlabel="% khung chữ nhật mà mảnh lấp được (trung bình theo diện tích)", ylabel="hiệu suất cả đơn (%)", xlim=(min(x) - 1.5, max(x) + 3.5))
    a.grid(color=LUOI, linewidth=0.8)
    luu(fig, ra, "ck_11_do_kho")


def h_xep(D: dict, ra: Path, thu_muc: Path) -> None:
    """Sơ đồ nhiều vải nhất của từng mã, đọc từ các file kết quả đúng định dạng đề (<mã>.json)."""
    S = []
    for f in sorted(thu_muc.glob("*.json")):
        k, t = json.loads(f.read_text(encoding="utf-8")), f.stem
        theo = defaultdict(list)
        for p in k["placements"]:
            theo[p["marker_id"]].append(p)
        L = {i: max(x for p in ds for x, _ in p["vertices"]) for i, ds in theo.items()}
        lop = {m["marker_id"]: sum(m["spreads"]) for m in k["markers"]}
        i = max(L, key=lambda i: L[i] * lop[i])
        S.append((t, theo[i], L[i], lop[i], 100 * sum(dien_tich(p["vertices"]) for p in theo[i]) / (L[i] * D[t]["W"])))
    S.sort(key=lambda s: -s[4])
    dai = max(s[2] for s in S)
    fig, ax = khung("Sơ đồ nhiều vải nhất của mỗi mã, từ khít nhất xuống", "Màu là cỡ, chỗ trắng là vải bỏ.", 1.75 * len(S) + 0.6, 1, len(S), squeeze=False)
    for a, (t, ds, L, lop, hs) in zip(ax.ravel(), S):
        for p in ds:
            a.add_patch(DaGiac(p["vertices"], facecolor=BAC_CO[("S", "M", "L", "XL").index(p["size"])], edgecolor="white", linewidth=0.5))
        W, bo = D[t]["W"], defaultdict(set)
        for p in ds:
            bo[p["size"]].add(p["set_id"])
        a.plot([0, L, L, 0, 0], [0, 0, W, W, 0], color=CHU, linewidth=1)
        a.set(xlim=(-30, dai + 30), ylim=(-20, W + 20), aspect="equal")
        a.axis("off")
        a.set_title(f"{t}: {so(hs)}%, dài {so(L / 1000, 2)} m, {lop} lớp, {' + '.join(f'{len(bo[c])}{c}' for c in ('S', 'M', 'L', 'XL') if bo[c])}", color=CHU, fontweight="bold")
    fig.legend(handles=[Patch(color=m, label=c) for c, m in zip(("S", "M", "L", "XL"), BAC_CO)], ncols=4, loc="outside lower right", frameon=False)
    luu(fig, ra, "ck_12_xep_that")


def h_che_do(ra: Path, do_thu: Path) -> None:
    """Hiệu suất đo thử theo chế độ xoay (trái) và theo số bộ trên sơ đồ (phải), trung bình các seed trong do_thu.csv."""
    g: dict[tuple, list] = defaultdict(list)
    for r in csv.DictReader(do_thu.open(encoding="utf-8")):
        g[r["ma"], r["che_do"], int(r["so_bo"])].append(float(r["hieu_suat"]))
    tb = {k: statistics.mean(v) for k, v in g.items()}
    che = [("mot_chieu", "tất cả 1 chiều", CAM), ("moi_bo", "mỗi bộ 1 chiều", XANH), ("tu_do", "tự do", NGOC)]
    ten = sorted({k[0] for k in g}, key=lambda t: -tb[t, "moi_bo", 8])
    chung = {c: statistics.mean(tb[t, c, 8] for t in ten) for c, _, _ in che}
    fig, (a, b) = khung("Khóa một chiều mất khoảng 2 điểm; từ 4 bộ trở lên, sơ đồ gần như không khít thêm",
                        f"Đo bằng lõi cũ, khe 0, 1 luồng, 3 giây mỗi bộ, trung bình 2 lần chạy. Trái: sơ đồ 8 bộ (2 bộ mỗi cỡ); trung bình 10 mã: "
                        f"{so(chung['mot_chieu'])} / {so(chung['moi_bo'])} / {so(chung['tu_do'])}%.\nPhải: mỗi đường xám là một mã, đường xanh là trung bình.", 5.4, 2, width_ratios=[1.25, 1])
    for i, t in enumerate(ten):
        x = [tb[t, c, 8] for c, _, _ in che]
        a.plot([min(x), max(x)], [i, i], color=LUOI, linewidth=2, zorder=1)
        for u, lech_y, (_, _, m) in zip(x, (-0.17, 0.17, 0), che):
            a.scatter(u, i + lech_y, s=58, color=m, edgecolor="white", linewidth=1.5, zorder=3)
    a.set_yticks(range(len(ten)), ten)
    a.invert_yaxis()
    a.set(xlabel="hiệu suất sơ đồ (%)")
    a.grid(axis="x", color=LUOI, linewidth=0.8)
    a.legend(handles=[Line2D([], [], marker="o", linestyle="", color=m, markersize=8, label=n) for _, n, m in che], ncols=3, loc="lower left", bbox_to_anchor=(-0.02, 1),
             frameon=False, handletextpad=0.1, columnspacing=1)
    so_bo = sorted({k[2] for k in g if k[1] == "moi_bo"})
    lech = {t: [tb[t, "moi_bo", n] - tb[t, "moi_bo", 8] for n in so_bo] for t in ten}
    for t in ten:
        b.plot(so_bo, lech[t], color="#cfcfcf", linewidth=1.3, zorder=1)
    y = [statistics.mean(lech[t][i] for t in ten) for i in range(len(so_bo))]
    b.plot(so_bo, y, color=XANH, linewidth=2.4, marker="o", markersize=8, markeredgecolor="white", markeredgewidth=1.5, zorder=3)
    for n, v in zip(so_bo, y):
        if n != 8:
            b.annotate(f"{v:+.1f}".replace("-", "−").replace(".", ","), (n, v), xytext=(0, 9 if v > 0 else -17), textcoords="offset points", ha="center", fontsize=10.5, fontweight="bold")
    b.axhline(0, color=PHU, linewidth=0.8, zorder=0)
    b.set(xticks=so_bo, xlim=(0.8, 17.6), xlabel="số bộ trên một sơ đồ", ylabel="điểm % so với sơ đồ 8 bộ")
    b.yaxis.set_major_formatter(lambda x, _: f"{x:+g}".replace("-", "−").replace("+0", "0"))
    b.grid(axis="y", color=LUOI, linewidth=0.8)
    luu(fig, ra, "ck_13_che_do")


def bang(D: dict, guong: dict, khe: dict) -> str:
    """Bảng Markdown một dòng mỗi mã."""
    r = ["| Mã | Khổ | Đơn S/M/L/XL | Tổng | Mảnh/bộ (loại) | m²/bộ S→XL | Mảnh lớn: số, % diện tích | Lấp khung | Cặp gương | Trần khe | Mét vải ở 100% |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t, d in D.items():
        ds = d["co"][giua_co(d)]
        lon = [p for p in ds if p["hang"] == "lớn"]
        tong = sum(n * m2_bo(d["co"][c]) for c, n in d["don"].items())
        r.append(f"| {t} | {d['W']} | {'/'.join(map(str, d['don'].values()))}{'' if len(d['don']) > 1 else ' (chỉ ' + next(iter(d['don'])) + ')'} | {so(sum(d['don'].values()), 0)} | {sum(p['sl'] for p in ds)} ({len(ds)}) | "
                 f"{'→'.join(so(m2_bo(d['co'][c]), 2) for c in d['don'])} | {sum(p['sl'] for p in lon)}, {100 * ti_le(ds, lambda p: p['hang'] == 'lớn'):.0f}% | {lap_khung(ds):.0f}% | {guong[t][0]:.0f}% | {so(khe[t], 2)} | {so(tong / d['W'] * 1000)} |")
    return "\n".join(r)


def kiem_du_lieu(D: dict) -> str:
    """Vài phép kiểm dữ liệu đầu vào; trả về câu tóm tắt."""
    loi = []
    for t, d in D.items():
        moc = {(p["id"], p["sl"], len(p["v"])) for p in next(iter(d["co"].values()))}
        for c in d["don"]:
            if c not in d["co"]:
                loi.append(f"{t}: cỡ {c} có đơn mà không có rập")
            elif {(p["id"], p["sl"], len(p["v"])) for p in d["co"][c]} != moc:
                loi.append(f"{t}: cỡ {c} khác bộ chi tiết với cỡ đầu")
        for c, ds in d["co"].items():
            for p in ds:
                v = p["v"]
                if sum(v[i - 1][0] * v[i][1] - v[i][0] * v[i - 1][1] for i in range(len(v))) < 0:
                    loi.append(f"{t} {c}/{p['id']}: đỉnh theo chiều kim đồng hồ")
                if any(math.dist(v[i - 1], v[i]) < 1e-6 for i in range(len(v))):
                    loi.append(f"{t} {c}/{p['id']}: có đỉnh trùng")
                if tu_cat(v):
                    loi.append(f"{t} {c}/{p['id']}: viền tự cắt")
    return "; ".join(loi) or "không thấy lỗi"


def ghi_bang(D: dict, guong: dict, khe: dict, ra: Path) -> None:
    """bang_ma.csv: một dòng mỗi mã. bang_manh.csv: một dòng mỗi chi tiết của mỗi cỡ."""
    ma, manh = [], []
    for t, d in D.items():
        ds = d["co"][giua_co(d)]
        tong = sum(n * m2_bo(d["co"][c]) for c, n in d["don"].items())
        ma.append({"ma": t, "kho_mm": d["W"], **{f"don_{c}": d["don"].get(c, 0) for c in ("S", "M", "L", "XL")}, "tong_sp": sum(d["don"].values()),
                   "manh_bo": sum(p["sl"] for p in ds), "loai_chi_tiet": len(ds), **{f"m2_bo_{c}": round(m2_bo(d["co"][c]), 4) if c in d["don"] else "" for c in ("S", "M", "L", "XL")},
                   "m2_ca_don": round(tong, 2), "vai_m_o_100pct": round(tong / d["W"] * 1000, 2), "manh_lon": sum(p["sl"] for p in ds if p["hang"] == "lớn"),
                   "pct_dt_manh_lon": round(100 * ti_le(ds, lambda p: p["hang"] == "lớn"), 1), "lap_khung_pct": round(lap_khung(ds), 1),
                   "cap_guong_pct": round(guong[t][0], 1), "quay180_trung_pct": round(guong[t][1], 1), "tran_khe_1mm_pct": round(khe[t], 2)})
        for c in d["don"]:
            cap, doi = guong_quay(d["co"][c])
            manh += [{"ma": t, "co": c, "chi_tiet": p["id"], "sl_moi_bo": p["sl"], "hang": p["hang"], "dien_tich_mm2": round(p["dt"], 1), "dai_mm": round(p["dai"], 1), "ngang_mm": round(p["ngang"], 1),
                      "pct_kho": round(100 * p["ngang"] / d["W"], 1), "chu_vi_mm": round(p["cv"], 1), "so_dinh": len(p["v"]), "lap_khung_pct": round(100 * p["dt"] / (p["dai"] * p["ngang"]), 1),
                      "do_loi_pct": round(100 * p["dt"] / p["loi"], 1), "doi_guong_voi": cap.get(p["id"], ""), "quay180_van_trung": int(p["id"] in doi)} for p in d["co"][c]]
    for ten, b in (("bang_ma", ma), ("bang_manh", manh)):
        with (ra / f"{ten}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(b[0]))
            w.writeheader()
            w.writerows(b)
        print("đã ghi", ra / f"{ten}.csv", len(b), "dòng")


def tu_kiem() -> None:
    """Thử các hàm hình học trên hình biết trước đáp án."""
    L = [[0, 0], [40, 0], [40, 10], [10, 10], [10, 30], [0, 30]]
    vuong, nghieng = [[0, 0], [10, 0], [10, 10], [0, 10]], [[0, 0], [30, 30], [20, 40], [-10, 10]]
    assert dien_tich(L) == 600 and chu_vi(L) == 140 and dien_tich(bao_loi(L)) == 900
    assert abs(khung_nho_nhat(nghieng) - 600) < 1e-6 and khung_nho_nhat(vuong) == 100
    assert tu_cat([[0, 0], [10, 10], [10, 0], [0, 10]]) and not tu_cat(L)
    ds = [{"id": i, "v": v, "dai": 40, "ngang": 30} for i, v in (("trái", L), ("phải", [[x, -y] for x, y in L]))]
    assert guong_quay(ds) == ({"trái": "phải", "phải": "trái"}, set()) and guong_quay([{"id": "ô", "v": vuong, "dai": 10, "ngang": 10}])[1] == {"ô"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("du_lieu", type=Path, help="thư mục chứa các file đề .json")
    ap.add_argument("--out", type=Path, default=GOC, help="nơi ghi fig/ và hai file CSV (mặc định: thư mục eda/)")
    ap.add_argument("--so-do", type=Path, help="thư mục file kết quả <mã>.json đúng định dạng đề, để vẽ sơ đồ thật (hình 12)")
    a = ap.parse_args()
    tu_kiem()
    D = doc(a.du_lieu)
    if not D:
        raise SystemExit(f"Không thấy file đề nào trong {a.du_lieu}")
    fig = a.out / "fig"
    fig.mkdir(parents=True, exist_ok=True)
    print("Kiểm dữ liệu:", kiem_du_lieu(D))
    h_mo_xe(D, fig)
    h_bo_rap(D, fig)
    h_rap(D, fig)
    h_don(D, fig)
    h_manh(D, fig)
    h_kich_thuoc(D, fig)
    if any(len(d["don"]) > 1 and "M" in d["don"] for d in D.values()):
        h_co(D, fig)
        h_nhay_co(D, fig)
    guong = h_guong(D, fig)
    khe = h_khe(D, fig)
    h_ban(D, fig)
    h_vong_loai(D, fig, GOC / "vong_loai.csv")
    if sum(x["ma"] in D for x in csv.DictReader((GOC / "moc.csv").open(encoding="utf-8"))) > 2:
        h_do_kho(D, fig, GOC / "moc.csv")
    if a.out == GOC:  # số đo trên 11 mã của đề, chỉ vẽ khi chạy đúng bộ dữ liệu đó
        h_che_do(fig, GOC / "do_thu.csv")
    if a.so_do:
        h_xep(D, fig, a.so_do)
    ghi_bang(D, guong, khe, a.out)
    print(bang(D, guong, khe))


if __name__ == "__main__":
    main()
