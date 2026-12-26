"""Phòng kiểm định: chấm một file kết quả bất kỳ theo mục 6 và 7 của đề, không cần biết phần mềm nào tạo ra nó.

Cố ý viết tách khỏi bộ giác và bộ kiểm khe: chỉ đọc file đề và file kết quả, tự suy góc xoay từ tọa độ đỉnh và tự đo
độ sâu phần chồng. Đề cho sai số 0,01 mm với tọa độ, phần chồng và biên; hai chi tiết chạm nhau là hợp lệ.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterator, Mapping, Sequence

import numpy as np

from .doc_de import HUONG, DeThi, LoiDe, chuan_co, chuan_ten

SAI_SO = 0.01  # mm
DU = 1e-6  # bù số lẻ của phép tính, nhỏ hơn sai số của đề một vạn lần
SO_MANH_TOI_DA = 60_000
SO_DINH_TOI_DA = 2_000  # một chi tiết; đo phần chồng cần bộ nhớ theo bình phương số này
TONG_DINH_TOI_DA = 3_000_000
TOA_DO_TOI_DA = 1e9  # mm, bằng 1.000 km
LOP_TOI_DA = 10_000_000
O_TINH_TOI_DA = 4_000_000  # số cặp (điểm thử, cạnh) tính một lượt khi đo phần chồng, khoảng 100 MB
SO_CHONG_TOI_DA = 1_000  # một sơ đồ chồng nhiều hơn thế thì thôi đếm
SO_CAU_TOI_DA = 60  # số câu lỗi trả về cho mỗi điều kiện; số đếm vẫn đủ

DIEU_KIEN = {
    "dinh_dang": "Đúng định dạng file kết quả",
    "giu_hinh": "Giữ nguyên hình, không lật gương",
    "huong": "Đúng chiều xoay đang chọn",
    "trong_vai": "Nằm trọn trong khổ vải",
    "khong_chong": "Không chi tiết nào chồng nhau",
    "du_bo": "Mỗi bộ đủ chi tiết, cùng một cỡ",
    "dung_don": "Cắt đúng số lượng từng cỡ",
    "gioi_han": "Trong ba giới hạn đã nhập",
}
TEN_HUONG = {"mot_chieu": "Tất cả 1 chiều", "moi_bo": "Mỗi bộ 1 chiều", "tu_do": "Tự do"}


@dataclass
class _Manh:
    """Một chi tiết trong file kết quả, ở mục thứ `muc` (từ 0) của placements. `goc` chỉ có khi hình khớp với rập."""
    muc: int
    bo: str
    co: str
    ten: str
    dinh: np.ndarray
    goc: float | None = None

    @property
    def nhan(self) -> str:
        return f"{self.ten} cỡ {self.co}"


@dataclass
class _SoDo:
    ma: str
    lop: list[int]
    manh: list[_Manh] = field(default_factory=list)

    @property
    def dai(self) -> float:
        """Chiều dài đo từ x = 0 tới điểm xa nhất."""
        return max((float(m.dinh[:, 0].max()) for m in self.manh), default=0.0)


@dataclass
class _SoLoi:
    """Sổ ghi lỗi: đếm đủ, chỉ giữ một số câu đầu của mỗi điều kiện."""
    dem: Counter[str] = field(default_factory=Counter)
    cau: list[dict[str, Any]] = field(default_factory=list)

    def ghi(self, dieu_kien: str, cau: str, so_do: int | None = None, manh: Sequence[int] = (),
            diem: Sequence[float] | None = None, sau: float | None = None, ca_bo: bool = False) -> None:
        """`diem`: chỗ lỗi trên sơ đồ; `sau`: độ sâu phần chồng (mm), để trang phóng to đúng mức; `ca_bo`: `manh` là các
        mảnh vốn đúng của một bộ đang thiếu mảnh khác."""
        self.dem[dieu_kien] += 1
        if self.dem[dieu_kien] <= SO_CAU_TOI_DA:
            self.cau.append({"dieu_kien": dieu_kien, "cau": cau, "so_do": so_do, "manh": list(manh),
                             "diem": None if diem is None else [round(float(v), 3) for v in diem],
                             "sau": None if sau is None else round(sau, 4), "ca_bo": ca_bo})


def _mm(x: float, le: int = 2) -> str:
    return f"{x:.{le}f}".replace(".", ",")


def _la_so(x: Any) -> bool:
    """Số thật dùng tính được; NaN, vô cực và số dài hàng trăm chữ số đều bị loại."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) <= TOA_DO_TOI_DA


def _ma(x: Any) -> str:
    """Mã sơ đồ hoặc mã bộ; có phần mềm ghi 1, có phần mềm ghi 1.0, hai cách là một mã.

    >>> _ma(1), _ma(1.0), _ma("1"), _ma(1.5)
    ('1', '1', '1', '1.5')
    """
    return str(int(x)) if isinstance(x, float) and x.is_integer() else str(x)


# --- 1. Đọc file kết quả ---

def _doc_file(kq: Any, rap: Mapping[tuple[str, str], np.ndarray], so: _SoLoi) -> list[_SoDo]:
    """Dựng các sơ đồ từ file; chỗ nào sai định dạng thì ghi lỗi rồi đi tiếp với phần đọc được."""
    if not isinstance(kq, Mapping) or not all(isinstance(kq.get(k), list) for k in ("markers", "placements")):
        raise LoiDe("File kết quả phải có hai danh sách markers và placements")
    if len(kq["placements"]) > SO_MANH_TOI_DA:
        raise LoiDe(f"File kết quả có {len(kq['placements'])} chi tiết, nhiều hơn mức {SO_MANH_TOI_DA} mà trang này nhận")
    ds: dict[str, _SoDo] = {}
    tong_dinh = 0
    for i, m in enumerate(kq["markers"], 1):
        ma, lop = (m.get("marker_id"), m.get("spreads")) if isinstance(m, Mapping) else (None, None)
        if ma is None or _ma(ma) in ds:
            so.ghi("dinh_dang", f"Mục {i} trong markers {'thiếu marker_id' if ma is None else f'lặp marker_id {ma}'}")
            continue
        if not isinstance(lop, list) or not lop or not all(_la_so(n) and n == int(n) and 0 < n <= LOP_TOI_DA for n in lop):
            so.ghi("dinh_dang", f"Sơ đồ {ma}: spreads phải là danh sách số lớp nguyên dương, đang là {str(lop)[:100]}")
            lop = []
        ds[_ma(ma)] = _SoDo(_ma(ma), [int(n) for n in lop])
    thu_tu = {ma: k for k, ma in enumerate(ds)}
    for i, p in enumerate(kq["placements"], 1):
        if not isinstance(p, Mapping) or (thieu := [k for k in ("marker_id", "set_id", "size", "piece_id", "vertices") if k not in p]):
            so.ghi("dinh_dang", f"Mục {i} trong placements thiếu {', '.join(thieu) if isinstance(p, Mapping) else 'mọi trường'}")
            continue
        sd, co, ten, dinh = ds.get(_ma(p["marker_id"])), chuan_co(p["size"]), chuan_ten(p["piece_id"]), p["vertices"]
        if sd is None:
            so.ghi("dinh_dang", f"Mục {i} trong placements thuộc sơ đồ {p['marker_id']} không có trong markers")
        elif not (isinstance(dinh, list) and len(dinh) >= 3 and all(isinstance(q, (list, tuple)) and len(q) == 2 and all(map(_la_so, q)) for q in dinh)):
            so.ghi("dinh_dang", f"Sơ đồ {sd.ma}: vertices của {ten} cỡ {co} phải là danh sách [x, y]")
        elif len(dinh) > SO_DINH_TOI_DA:
            so.ghi("dinh_dang", f"Sơ đồ {sd.ma}: {ten} cỡ {co} có {len(dinh)} đỉnh, nhiều hơn mức {SO_DINH_TOI_DA} mà trang này nhận")
        else:
            tong_dinh += len(dinh)
            if tong_dinh > TONG_DINH_TOI_DA:
                raise LoiDe(f"File kết quả có hơn {TONG_DINH_TOI_DA} đỉnh, nhiều hơn mức trang này nhận")
            if (co, ten) not in rap:
                so.ghi("dinh_dang", f"Sơ đồ {sd.ma}: đề không có chi tiết {ten} cỡ {co}", thu_tu[sd.ma], [len(sd.manh)])
            sd.manh.append(_Manh(i - 1, _ma(p["set_id"]), co, ten, np.array(dinh, dtype=float)))
    for k, sd in enumerate(ds.values()):
        if not sd.manh:
            so.ghi("dinh_dang", f"Sơ đồ {sd.ma} có trong markers nhưng không có chi tiết nào", k)
    return list(ds.values())


# --- 2. Hình và góc ---

def _doi_chieu(goc: np.ndarray, dat: np.ndarray) -> tuple[str, float, float]:
    """So hình đã đặt với hình gốc, đỉnh theo đúng thứ tự: (loại, góc độ, lệch lớn nhất mm).

    Loại: dung (0° hoặc 180°), xoay (góc khác), lat, thu_tu, so_dinh, meo. Đỉnh sai số trong 0,01 mm vẫn là đúng.

    >>> o = np.array([(0, 0), (4, 0), (4, 1)], float)
    >>> [_doi_chieu(o, q)[0] for q in (o + 7, 3 - o, o * (-1, 1), o[[1, 2, 0]], o[:2], o * 1.1)]
    ['dung', 'dung', 'lat', 'thu_tu', 'so_dinh', 'meo']
    """
    if len(goc) != len(dat):
        return "so_dinh", math.nan, float(len(dat) - len(goc))
    lech_nho = math.inf
    for do, dau in ((0.0, 1.0), (180.0, -1.0)):
        lech = float(np.ptp(dat - dau * goc, axis=0).max()) / 2  # sau khi đã chọn phép dời tốt nhất
        if lech <= SAI_SO + DU:
            return "dung", do, lech
        lech_nho = min(lech_nho, lech)
    z, w = ((h - h.mean(axis=0)) @ (1, 1j) for h in (goc, dat))
    for loai, nguon in (("xoay", z), ("lat", z.conj())):
        tich = np.vdot(nguon, w)
        if abs(tich) > 0 and float(np.abs(w - nguon * (tich / abs(tich))).max()) <= SAI_SO + DU:
            return loai, math.degrees(np.angle(tich)) % 360.0, 0.0
    for vong in (goc, goc[::-1]):
        for k in range(len(goc)):
            if any(float(np.ptp(dat - dau * np.roll(vong, -k, axis=0), axis=0).max()) / 2 <= SAI_SO + DU for dau in (1.0, -1.0)):
                return "thu_tu", math.nan, 0.0
    return "meo", math.nan, lech_nho


def _kiem_hinh(sd: _SoDo, k: int, rap: Mapping[tuple[str, str], np.ndarray], so: _SoLoi) -> None:
    for i, m in enumerate(sd.manh):
        if (m.co, m.ten) not in rap:
            continue
        loai, do, lech = _doi_chieu(rap[m.co, m.ten], m.dinh)
        if loai in ("dung", "xoay"):
            m.goc = do
            continue
        so.ghi("giu_hinh", f"Sơ đồ {sd.ma}: {m.nhan} " + {
            "lat": "bị lật gương",
            "thu_tu": "đúng hình nhưng đổi thứ tự đỉnh so với đề",
            "so_dinh": f"có {len(m.dinh)} đỉnh, đề có {len(rap[m.co, m.ten])} đỉnh",
            "meo": f"bị đổi hình, đỉnh lệch tới {_mm(lech)} mm; đề cho {_mm(SAI_SO)} mm",
        }[loai], k, [i], m.dinh.mean(axis=0))


def _kiem_huong(sd: _SoDo, k: int, huong: str, so: _SoLoi) -> None:
    bo: dict[str, list[int]] = defaultdict(list)
    for i, m in enumerate(sd.manh):
        if m.goc is None:
            continue
        if m.goc not in (0.0, 180.0):
            lech = (m.goc + 180.0) % 360.0 - 180.0
            chu = _mm(lech, 1 if min(abs(lech), 180 - abs(lech)) >= 0.1 else 4).replace("-", "−")
            so.ghi("huong", f"Sơ đồ {sd.ma}: {m.nhan} bị xoay {chu}°; đề chỉ cho 0° hoặc 180°", k, [i], m.dinh.mean(axis=0))
        elif huong == "mot_chieu" and m.goc:
            so.ghi("huong", f"Sơ đồ {sd.ma}: {m.nhan} bị xoay 180° trong chế độ {TEN_HUONG[huong]}", k, [i], m.dinh.mean(axis=0))
        else:
            bo[m.bo].append(i)
    if huong != "moi_bo":
        return
    for ten, ds in bo.items():
        theo_goc = [[i for i in ds if sd.manh[i].goc == g] for g in (0.0, 180.0)]
        if all(theo_goc):
            it = min(theo_goc, key=len)
            so.ghi("huong", f"Sơ đồ {sd.ma}, bộ {ten} (cỡ {sd.manh[ds[0]].co}): {len(it)} chi tiết quay ngược chiều "
                            f"{len(ds) - len(it)} chi tiết còn lại", k, it, sd.manh[it[0]].dinh.mean(axis=0))


# --- 3. Vị trí ---

def _kiem_bien(sd: _SoDo, k: int, W: float, so: _SoLoi) -> None:
    for i, m in enumerate(sd.manh):
        (x0, y0), (_, y1) = m.dinh.min(axis=0), m.dinh.max(axis=0)
        for ra, mep, dinh in ((-x0, "đầu vải (x = 0)", m.dinh[:, 0].argmin()), (-y0, "mép dưới", m.dinh[:, 1].argmin()),
                              (y1 - W, "mép trên", m.dinh[:, 1].argmax())):
            if ra > SAI_SO + DU:
                so.ghi("trong_vai", f"Sơ đồ {sd.ma}: {m.nhan} ra ngoài {mep} {_mm(ra)} mm", k, [i], m.dinh[dinh])


def _diem_trong(hinh: np.ndarray) -> Iterator[tuple[float, float]]:
    """Vài điểm chắc chắn nằm trong đa giác, để bắt cả trường hợp hai chi tiết đặt trùng khít lên nhau."""
    ys = np.unique(hinh[:, 1])
    sau = np.roll(hinh, -1, axis=0)
    for y in {float(ys[j] + ys[j + 1]) / 2 for j in (0, (len(ys) - 1) // 2, len(ys) - 2) if len(ys) > 1}:
        cat = (hinh[:, 1] > y) != (sau[:, 1] > y)
        if not cat.any():  # hai độ cao chỉ lệch một nấc số lẻ thì điểm giữa trùng luôn với một trong hai
            continue
        a, b = hinh[cat], sau[cat]
        xs = np.sort(a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1]))
        j = int(np.argmax(xs[1::2] - xs[::2]))
        yield float(xs[2 * j] + xs[2 * j + 1]) / 2, y


def do_sau_chong(a: np.ndarray, b: np.ndarray) -> tuple[float, tuple[float, float] | None]:
    """(độ sâu phần chồng mm, điểm sâu nhất) của hai đa giác; 0 khi rời nhau hoặc chỉ chạm.

    Điểm thử là mọi đỉnh, điểm giữa của từng đoạn cạnh giữa hai lần cắt biên hình kia, và vài điểm bên trong.

    >>> o = np.array([(0, 0), (4, 0), (4, 2), (0, 2)], float)
    >>> [do_sau_chong(o, o + d)[0] for d in ((4, 0), (2, 0), (0, 0), (3.5, 1.5))]
    [0.0, 1.0, 1.0, 0.5]
    """
    sau, diem = 0.0, None
    for p, q in ((a, b), (b, a)):
        d, e = np.roll(p, -1, axis=0) - p, np.roll(q, -1, axis=0) - q
        w = q[None, :, :] - p[:, None, :]
        mau = d[:, None, 0] * e[None, :, 1] - d[:, None, 1] * e[None, :, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (w[..., 0] * e[None, :, 1] - w[..., 1] * e[None, :, 0]) / mau
            s = (w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / mau
        cat = (np.abs(mau) > 1e-12) & (t > 0) & (t < 1) & (s >= 0) & (s <= 1)
        thu = [p, p + d / 2, np.array(list(_diem_trong(p)))]
        for i in np.flatnonzero(cat.any(axis=1)):
            moc = np.concatenate(([0.0], np.sort(t[i, cat[i]]), [1.0]))
            thu.append(p[i] + ((moc[1:] + moc[:-1]) / 2)[:, None] * d[i])
        ca_x = np.concatenate([h for h in thu if len(h)])
        q2 = np.roll(q, -1, axis=0)  # không viết q + e: số lẻ làm tròn khiến đỉnh ngang tầm với cạnh bị tính nhầm là nằm trong
        for lan, x in enumerate(np.array_split(ca_x, -(-len(ca_x) * len(q) // O_TINH_TOI_DA))):
            if lan >= 20 and sau > SAI_SO + DU:  # hai hình răng lược cắt nhau hàng triệu chỗ: đã chắc chắn chồng thì khỏi đo hết
                break
            sau, diem = _sau_nhat(x, q, q2, e, sau, diem)
    return sau, diem


def _sau_nhat(x: np.ndarray, q: np.ndarray, q2: np.ndarray, e: np.ndarray, sau: float,
              diem: tuple[float, float] | None) -> tuple[float, tuple[float, float] | None]:
    """Trong các điểm `x`, điểm nằm trong đa giác `q` và xa biên hơn `sau` mm; không có thì trả lại mức cũ."""
    with np.errstate(divide="ignore", invalid="ignore"):
        cheo = q[None, :, 0] + (x[:, 1:2] - q[None, :, 1]) * (e[None, :, 0] / e[None, :, 1])
    trong = (((q[None, :, 1] > x[:, 1:2]) != (q2[None, :, 1] > x[:, 1:2])) & (x[:, 0:1] < cheo)).sum(axis=1) % 2 == 1
    if not trong.any():
        return sau, diem
    x = x[trong]
    v = x[:, None, :] - q[None, :, :]
    dai2 = np.maximum((e * e).sum(axis=1), 1e-300)
    u = np.clip((v * e[None]).sum(axis=2) / dai2, 0.0, 1.0)
    cach = np.sqrt(((v - u[..., None] * e[None]) ** 2).sum(axis=2)).min(axis=1)
    j = int(cach.argmax())
    if cach[j] > sau:
        sau, diem = float(cach[j]), (float(x[j, 0]), float(x[j, 1]))
    return sau, diem


def _cap_gan(sd: _SoDo, noi: float) -> Iterator[tuple[int, int]]:
    """Các cặp chi tiết có hộp bao giao nhau sau khi nới `noi` mm (âm là thu lại)."""
    if not sd.manh:
        return
    nho, lon = (np.array([f(m.dinh) for m in sd.manh]) for f in (lambda h: h.min(axis=0), lambda h: h.max(axis=0)))
    thu_tu = np.argsort(nho[:, 0])
    for v, i in enumerate(thu_tu):
        sau = thu_tu[v + 1:]
        gan = sau[: np.searchsorted(nho[sau, 0], lon[i, 0] + noi)]
        for j in gan[(nho[gan, 1] < lon[i, 1] + noi) & (lon[gan, 1] > nho[i, 1] - noi)]:
            yield int(min(i, j)), int(max(i, j))


def _kiem_chong(sd: _SoDo, k: int, so: _SoLoi) -> None:
    da_co = so.dem["khong_chong"]
    for i, j in _cap_gan(sd, -SAI_SO):
        if so.dem["khong_chong"] - da_co >= SO_CHONG_TOI_DA:  # file đổ mọi chi tiết vào một chỗ
            return
        a, b = sd.manh[i], sd.manh[j]
        sau, diem = do_sau_chong(a.dinh, b.dinh)
        if sau > SAI_SO + DU:
            so.ghi("khong_chong", f"Sơ đồ {sd.ma}: {a.nhan} chồng {b.nhan}, sâu {_mm(sau)} mm; đề cho {_mm(SAI_SO)} mm", k, [i, j], diem, sau)


def cap_sat_nhat(sd: _SoDo) -> dict[str, Any] | None:
    """Cặp chi tiết sát nhau nhất: chỗ sát (để soi phóng to) và hướng dời để chúng chồng nhau (cho nút thử phá)."""
    tot: tuple[float, int, int, np.ndarray, np.ndarray] | None = None
    for i, j in _cap_gan(sd, 0.5):
        for a, b in ((i, j), (j, i)):
            p, q = sd.manh[a].dinh, sd.manh[b].dinh
            e = np.roll(q, -1, axis=0) - q
            dai = np.hypot(e[:, 0], e[:, 1])
            ro = dai > 5.0  # chỉ xét cạnh đủ dài, để dời vào là chồng thật chứ không trượt qua góc
            if not ro.any():
                continue
            q1, e1, dai1 = q[ro], e[ro], dai[ro]
            chieu = 1.0 if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0 else -1.0
            vao = np.stack([-e1[:, 1], e1[:, 0]], axis=1) / dai1[:, None] * chieu  # pháp tuyến hướng vào trong q
            v = p[:, None, :] - q1[None]
            doc = (v * e1[None]).sum(axis=2) / dai1
            cach = -(v * vao[None]).sum(axis=2)
            cach[(doc < 1.0) | (doc > dai1 - 1.0) | (cach < 0)] = np.inf
            d, c = np.unravel_index(int(cach.argmin()), cach.shape)
            if tot is None or cach[d, c] < tot[0]:
                tot = (float(cach[d, c]), a, b, vao[c], p[d])
    if tot is None or not math.isfinite(tot[0]):
        return None
    return {"manh": tot[1], "sat": tot[2], "khe": round(tot[0], 6), "huong": [round(float(v), 9) for v in tot[3]],
            "diem": [round(float(v), 4) for v in tot[4]]}


# --- 4. Đủ bộ, đúng đơn, trong giới hạn ---

def _kiem_bo(sd: _SoDo, k: int, de: DeThi, so: _SoLoi) -> Counter[str]:
    """Số bộ đủ của từng cỡ trong sơ đồ; bộ thiếu, thừa hoặc lẫn cỡ thì ghi lỗi và không tính."""
    can = {co: Counter({c.ten: c.so_luong for c in ds}) for co, ds in de.rap.items()}
    bo: dict[str, list[int]] = defaultdict(list)
    for i, m in enumerate(sd.manh):
        bo[m.bo].append(i)
    du: Counter[str] = Counter()
    for ten, ds in bo.items():
        cac_co = Counter(sd.manh[i].co for i in ds)
        co = cac_co.most_common(1)[0][0]
        dau = f"Sơ đồ {sd.ma}, bộ {ten} (cỡ {co})"
        if len(cac_co) > 1:
            so.ghi("du_bo", f"{dau} lẫn chi tiết cỡ {', '.join(c for c in cac_co if c != co)}", k,
                   [i for i in ds if sd.manh[i].co != co])
            continue
        if co not in can:
            so.ghi("du_bo", f"{dau}: đơn không đặt cỡ này", k, ds)
            continue
        co_roi = Counter(sd.manh[i].ten for i in ds)
        thieu, thua = can[co] - co_roi, co_roi - can[co]
        if thieu or thua:
            mo_ta = [f"{chu} " + ", ".join(f"{n} {t}" for t, n in x.items()) for chu, x in (("thiếu", thieu), ("thừa", thua)) if x]
            so.ghi("du_bo", f"{dau} {'; '.join(mo_ta)}", k, [i for i in ds if sd.manh[i].ten in thua] or ds, ca_bo=not thua)
            continue
        du[co] += 1
    return du


def _kiem_gioi_han(sd: _SoDo, k: int, so_bo: int, gioi_han: Mapping[str, float | None], so: _SoLoi) -> None:
    lop, bo, dai = (gioi_han.get(x) for x in ("lop_toi_da", "ao_toi_da", "dai_toi_da"))
    if lop is not None and (cao := max(sd.lop, default=0)) > lop:
        so.ghi("gioi_han", f"Sơ đồ {sd.ma}: có bàn trải {cao} lớp, giới hạn {lop:g} lớp", k)
    if bo is not None and so_bo > bo:
        so.ghi("gioi_han", f"Sơ đồ {sd.ma}: ghép {so_bo} bộ, giới hạn {bo:g} bộ", k)
    if dai is not None and sd.dai > dai + SAI_SO + DU:
        so.ghi("gioi_han", f"Sơ đồ {sd.ma}: dài {_mm(sd.dai)} mm, bàn cắt dài {_mm(dai)} mm", k)


# --- 5. Tổng hợp ---

def _dien_tich(hinh: np.ndarray) -> float:
    x, y = hinh[:, 0], hinh[:, 1]
    return abs(float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())) / 2


def _chi_tieu(ds: Sequence[_SoDo], de: DeThi) -> dict[str, Any]:
    """Các chỉ tiêu ở mục 7 của đề, tính thẳng từ file (thời gian xử lý không có trong file)."""
    vai = sum(sd.dai * sum(sd.lop) for sd in ds) / 1000.0
    chi_tiet = sum(_dien_tich(m.dinh) * sum(sd.lop) for sd in ds for m in sd.manh)
    dung = chi_tiet / (vai * 1000.0 * de.W) if vai > 0 else 0.0
    return {"so_so_do": len(ds), "so_ban": sum(len(sd.lop) for sd in ds), "tong_vai_m": round(vai, 4),
            "hieu_suat_pct": round(100.0 * dung, 4), "vai_thua_m": round(vai * (1.0 - dung), 4),
            "dinh_muc_m": round(vai / de.tong_san_pham, 6), "dai_mm": [round(sd.dai, 3) for sd in ds]}


def kiem_dinh(de: DeThi, kq: Any, huong: str, *, lop_toi_da: float | None = None, ao_toi_da: float | None = None,
              dai_toi_da: float | None = None, tim_cap_sat: bool = False) -> dict[str, Any]:
    """Chấm file kết quả `kq` cho đề `de` theo chế độ xoay `huong`; giới hạn nào để None thì không xét.

    Trả về kết luận, tám điều kiện, danh sách lỗi (kèm sơ đồ, chi tiết và điểm để tô trên hình), hình từng sơ đồ và chỉ tiêu.
    """
    if huong not in HUONG:
        raise LoiDe(f"Chế độ xoay phải là một trong {', '.join(HUONG)}, nhận {huong!r}")
    rap = {(c.size, c.ten): np.array(c.hinh, dtype=float) for ds in de.rap.values() for c in ds}
    so = _SoLoi()
    ds = _doc_file(kq, rap, so)
    gioi_han = {"lop_toi_da": lop_toi_da, "ao_toi_da": ao_toi_da, "dai_toi_da": dai_toi_da}
    cat: Counter[str] = Counter()
    for k, sd in enumerate(ds):
        _kiem_hinh(sd, k, rap, so)
        _kiem_huong(sd, k, huong, so)
        _kiem_bien(sd, k, de.W, so)
        _kiem_chong(sd, k, so)
        for co, n in _kiem_bo(sd, k, de, so).items():
            cat[co] += n * sum(sd.lop)
        _kiem_gioi_han(sd, k, len({m.bo for m in sd.manh}), gioi_han, so)
    for co in sorted(set(cat) | set(de.don_hang), key=lambda c: list(de.don_hang).index(c)):
        if (lech := cat[co] - de.don_hang[co]) != 0:
            so.ghi("dung_don", f"Cỡ {co}: cắt đủ bộ {cat[co]} sản phẩm, đơn cần {de.don_hang[co]}, "
                               f"{'thừa' if lech > 0 else 'thiếu'} {abs(lech)}")
    co_gioi_han = any(v is not None for v in gioi_han.values())
    return {
        "dat": not so.dem,
        "so_loi": sum(so.dem.values()),
        "dieu_kien": [{"ma": ma, "ten": ten, "so_loi": so.dem[ma], "bo_qua": ma == "gioi_han" and not co_gioi_han}
                      for ma, ten in DIEU_KIEN.items()],
        "loi": so.cau,
        "so_do": [{"ma": sd.ma, "lop": sd.lop, "dai_mm": round(sd.dai, 3),
                   "hieu_suat_pct": round(100.0 * sum(_dien_tich(m.dinh) for m in sd.manh) / (sd.dai * de.W), 2) if sd.dai > 0 else 0.0,
                   "cap_sat": cap_sat_nhat(sd) if tim_cap_sat else None,
                   "chi_tiet": [{"muc": m.muc, "bo": m.bo, "size": m.co, "ten": m.ten, "goc": m.goc,
                                 "vertices": [[round(float(x), 4), round(float(y), 4)] for x, y in m.dinh]} for m in sd.manh]}
                  for sd in ds],
        "san_luong": [{"size": co, "dat": n, "cat": cat[co]} for co, n in de.don_hang.items()],
        "chi_tieu": _chi_tieu(ds, de),
        "kho_vai": de.W,
        "huong": huong,
    }
