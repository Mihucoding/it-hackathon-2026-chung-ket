"""Tìm chỗ cho một mảnh vừa xoay tay mà còn chồng mảnh khác, thay vì phải giác lại cả sơ đồ.

Hai cách, chọn cách ít tốn vải và ít xê dịch hơn:
1. Chỉ dời mảnh đó: khe trống gần nhất vừa với góc đang xoay, hoặc cuối sơ đồ.
2. Giữ mảnh gần chỗ cũ, đẩy các mảnh vướng sang phải vừa đủ hết chồng (hợp khi chỉ chồng vài mm).

Tính bằng hình học vector: mỗi cặp mảnh có các khoảng dời ngang bị cấm, suy từ những lát ngang giữa hai đỉnh liền nhau.
Mọi mảnh khác giữ nguyên góc và vị trí ngang khổ.
"""
from __future__ import annotations

import math
from dataclasses import replace
from itertools import product
from typing import Iterable, Mapping, NamedTuple, Sequence

from .cau_hinh import CauHinh
from .doc_rap import ChiTiet
from .erp import kiem_so_do_chi_tiet
from .giac import SoDo, co_canh_soc, dinh_dat, hinh_theo_ma
from .hinh_hoc import DaGiac, hop_bao, noi_da_giac
from .quy_tac import ten_tu_ma
from .ty_le import dien_tich

HinhThang = tuple[float, float, float, float]  # x cạnh trái ở (đáy, đỉnh) lát, x cạnh phải ở (đáy, đỉnh) lát
Lat = tuple[float, float, tuple[HinhThang, ...]]
Khoang = tuple[float, float]

DU_KHE = 2e-4  # nới thêm (mm) để kết quả qua được bộ kiểm khe sau khi làm tròn số
SAI_SO = 1e-7  # hai mép cách nhau chưa tới mức này (mm) coi là chạm, để vòng đẩy không lặp mãi vì số lẻ
BUOC_NGANG = 15.0  # bước dò theo khổ vải (mm); quanh chỗ tốt nhất dò lại mịn hơn
GIA_DOI_CHO = 0.02  # đưa mảnh đi xa 1 m được coi như tốn thêm 20 mm vải, để ưu tiên chỗ gần
LECH_DAY = (0.0, -6.0, 6.0, -15.0, 15.0, -30.0, 30.0)  # cách 2: thử dịch mảnh một chút theo khổ vải (mm)


def _lat_ngang(hinh: DaGiac) -> tuple[Lat, ...]:
    """Cắt đa giác thành các lát giữa hai độ cao đỉnh liền nhau; trong mỗi lát hình là các hình thang rời nhau.

    >>> _lat_ngang(((0, 0), (4, 0), (4, 2), (0, 2)))
    ((0, 2, ((0.0, 0.0, 4.0, 4.0),)),)
    """
    canh = [(a, b) if a[1] < b[1] else (b, a) for a, b in zip(hinh, (*hinh[1:], hinh[0])) if a[1] != b[1]]
    ys = sorted({y for _, y in hinh})
    ra = []
    for y0, y1 in zip(ys, ys[1:]):
        if y1 - y0 < 1e-9:
            continue
        giao = sorted((tuple(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for y in (y0, y1))
                       for a, b in canh if a[1] <= y0 and b[1] >= y1), key=sum)
        ra.append((y0, y1, tuple((*trai, *phai) for trai, phai in zip(giao[::2], giao[1::2]))))
    return tuple(ra)


def _gop(khoang: Iterable[Khoang]) -> tuple[Khoang, ...]:
    """Gộp các khoảng mở chồng nhau, xếp tăng dần."""
    gop: list[Khoang] = []
    for l, r in sorted(khoang):
        if gop and l < gop[-1][1]:
            gop[-1] = (gop[-1][0], max(gop[-1][1], r))
        else:
            gop.append((l, r))
    return tuple(gop)


def _khoang_cam(a: Sequence[Lat], b: Sequence[Lat], dy: float = 0.0) -> tuple[Khoang, ...]:
    """Các khoảng (mở) dời ngang của `b` làm nó chồng lên `a` đứng yên, sau khi `b` đã lệch `dy` theo khổ vải.

    >>> _khoang_cam(_lat_ngang(((0, 0), (4, 0), (4, 2), (0, 2))), _lat_ngang(((5, 1), (6, 1), (6, 3), (5, 3))))
    ((-6.0, -1.0),)
    """
    cam: list[Khoang] = []
    i = j = 0
    while i < len(a) and j < len(b):
        a0, a1, hinh_a = a[i]
        b0, b1, hinh_b = b[j][0] + dy, b[j][1] + dy, b[j][2]
        y0, y1 = max(a0, b0), min(a1, b1)
        if y1 - y0 > 1e-9:
            p0, p1 = (y0 - a0) / (a1 - a0), (y1 - a0) / (a1 - a0)
            q0, q1 = (y0 - b0) / (b1 - b0), (y1 - b0) / (b1 - b0)
            for (al0, al1, ar0, ar1), (bl0, bl1, br0, br1) in product(hinh_a, hinh_b):
                dal, dar, dbl, dbr = al1 - al0, ar1 - ar0, bl1 - bl0, br1 - br0
                cam.append((min(al0 + dal * p0 - br0 - dbr * q0, al0 + dal * p1 - br0 - dbr * q1),
                            max(ar0 + dar * p0 - bl0 - dbl * q0, ar0 + dar * p1 - bl0 - dbl * q1)))
        if a1 < b1:
            i += 1
        else:
            j += 1
    return _gop(cam)


def _doi_it_nhat(tu: float, cam: Sequence[Khoang], giu_0: bool) -> float:
    """Độ dời nhỏ nhất không dưới `tu` mà không nằm trong khoảng cấm; `giu_0`: dời 0 luôn được (bố cục cũ hợp lệ).

    >>> _doi_it_nhat(1.0, ((-6.0, 2.5), (4.0, 5.0)), False), _doi_it_nhat(-3.0, ((-6.0, 2.5),), True)
    (2.5, 0.0)
    """
    for l, r in cam:
        if l + SAI_SO < tu < r - SAI_SO:
            tu = 0.0 if giu_0 and tu <= 0.0 < r else r
    return tu


class _Cach(NamedTuple):
    """Một cách đặt mảnh: vải dài thêm (mm), mảnh dời (dx, dy), độ dời ngang của các mảnh khác bị đẩy theo."""
    them: float
    dx: float
    dy: float
    day: Mapping[int, float]

    @property
    def gia(self) -> float:
        """Vải dài thêm cộng quãng mảnh phải đi quy ra vải."""
        return self.them + GIA_DOI_CHO * math.hypot(self.dx, self.dy)


class _BoCuc(NamedTuple):
    """Bố cục đang có, mọi hình đã nới nửa khe nên chỉ còn phải xét chồng nhau."""
    lat: Sequence[tuple[Lat, ...]]
    hop: Sequence[tuple[float, float, float, float]]
    manh: int  # mảnh cần tìm chỗ
    mep: float  # phần nới của mảnh đó: hình nới được thò khỏi mép vải đúng bằng này
    kho: float
    dai_toi_da: float

    @property
    def dai_khac(self) -> float:
        """Mép phải xa nhất của các mảnh khác."""
        return max(h[2] for i, h in enumerate(self.hop) if i != self.manh)


def _doi_rieng_manh(bc: _BoCuc) -> list[_Cach]:
    """Mọi chỗ chỉ cần dời riêng mảnh đó: sát mép các mảnh khác, dò theo khổ vải rồi dò mịn quanh chỗ tốt nhất."""
    x0, y0, x1, y1 = bc.hop[bc.manh]
    trai, thap, cao = -bc.mep - x0, -bc.mep - y0, bc.kho + bc.mep - y1
    if thap > cao:
        return []
    cu = bc.dai_khac

    def tai(dy: float) -> list[_Cach]:
        cam = _gop(k for i, h in enumerate(bc.hop) if i != bc.manh and h[1] < y1 + dy and h[3] > y0 + dy
                   for k in _khoang_cam(bc.lat[i], bc.lat[bc.manh], dy))
        cho = {_doi_it_nhat(v, cam, False) for v in (trai, 0.0) if v >= trai}
        cho.update(v for k in cam for v in k if v >= trai)
        return [_Cach(max(0.0, x1 + dx - cu), dx, dy, {}) for dx in cho if x1 + dx <= bc.dai_toi_da + bc.mep]

    so = max(1, math.ceil((cao - thap) / BUOC_NGANG))
    ra = [c for dy in {min(max(0.0, thap), cao), *(thap + (cao - thap) * k / so for k in range(so + 1))} for c in tai(dy)]
    for c in sorted(ra, key=lambda c: c.gia)[:3]:
        ra += [m for k in range(-6, 7) if k and thap <= (dy := c.dy + k * BUOC_NGANG / 7) <= cao for m in tai(dy)]
    return ra


def _day_manh_vuong(bc: _BoCuc, khoa: set[int]) -> list[_Cach]:
    """Giữ mảnh gần chỗ cũ, đẩy các mảnh vướng sang phải: xét lần lượt từ trái qua, mỗi mảnh dời ít nhất có thể."""
    lat, hop, p = bc.lat, bc.hop, bc.manh
    thu_tu = sorted(range(len(hop)), key=lambda i: (i not in khoa, hop[i][0] + hop[i][2]))
    cu = bc.dai_khac
    nho: dict[tuple[int, int, float], tuple[Khoang, ...]] = {}

    def thu(dy: float, lui: float, tran: float) -> _Cach | None:
        doi: dict[int, float] = {}
        dai = cu
        for i in thu_tu:
            d, yi = (lui, dy) if i == p else (0.0, 0.0)
            con = i not in khoa
            while con:
                con = False
                for a, da in doi.items():
                    if d == da and p not in (i, a):
                        continue  # hai mảnh cùng dời như nhau thì vẫn như bố cục cũ
                    y = yi - (dy if a == p else 0.0)
                    if (hop[i][0] + d >= hop[a][2] + da or hop[i][2] + d <= hop[a][0] + da
                            or hop[i][1] + y >= hop[a][3] or hop[i][3] + y <= hop[a][1]):
                        continue
                    if (a, i, y) not in nho:
                        nho[a, i, y] = _khoang_cam(lat[a], lat[i], y)
                    moi = _doi_it_nhat(d - da, nho[a, i, y], p not in (i, a))
                    if moi > d - da:
                        d, con = da + moi, True
            doi[i] = d
            dai = max(dai, hop[i][2] + d)
            if dai > tran:
                return None
        return _Cach(dai - cu, doi[p], dy, {i: d for i, d in doi.items() if d and i != p})

    ra: list[_Cach] = []
    tran = bc.dai_toi_da + bc.mep
    for dy, lui in product(LECH_DAY, (0.0, -30.0)):
        trong_vai = hop[p][1] + dy >= -bc.mep - 1e-9 and hop[p][3] + dy <= bc.kho + bc.mep + 1e-9
        if trong_vai and hop[p][0] + lui >= -bc.mep - 1e-9 and (c := thu(dy, lui, tran)):
            ra.append(c)
            tran = min(tran, cu + c.them + 20.0)  # dài hơn bản tốt nhất quá 20 mm thì khỏi tính tiếp
    return ra


def tim_cho(rap: Mapping[str, Sequence[ChiTiet]], sd: SoDo, chi_so: int, cfg: CauHinh, *,
            khoa: Sequence[int] = ()) -> SoDo | None:
    """Sơ đồ trong đó mảnh `chi_so` giữ góc đang xoay và không còn chồng mảnh nào; None nếu không có chỗ.

    Mảnh trong `khoa` không bị dời. Chỉ kiểm hình học: góc của mảnh `chi_so` có thể ngoài luật canh sợi, nơi gọi tự báo.
    Vải có lưới sọc hoặc vùng lỗi thì không làm, vì dời ngang sẽ sai pha sọc hoặc đè lên lỗi.
    """
    if cfg.vung_loi_vai or co_canh_soc(cfg) or len(sd.vi_tri) < 2 or not 0 <= chi_so < len(sd.vi_tri):
        return None
    goc = hinh_theo_ma(rap)
    no = [(cfg.bien_khe + cfg.khe_rieng.get(ten_tu_ma(vt.ma), 0.0)) / 2 + DU_KHE for vt in sd.vi_tri]
    hinh = [noi_da_giac(dinh_dat(goc[vt.ma], vt), e) for vt, e in zip(sd.vi_tri, no)]
    bc = _BoCuc([_lat_ngang(h) for h in hinh], [hop_bao(h) for h in hinh], chi_so, no[chi_so],
                float(cfg.kho_vai), float(cfg.dai_toi_da))
    # Bộ kiểm hình học chung quyết định cuối cùng: thử từ cách rẻ nhất, cách nào đạt thì lấy
    kiem = replace(cfg, che_do_canh_soi="tu_do", goc_chi_tiet={})
    for c in sorted(_doi_rieng_manh(bc) + _day_manh_vuong(bc, set(khoa) - {chi_so}), key=lambda c: c.gia)[:6]:
        vi_tri = tuple(replace(vt, tx=vt.tx + c.dx, ty=vt.ty + c.dy) if i == chi_so
                       else replace(vt, tx=vt.tx + c.day[i]) if i in c.day else vt for i, vt in enumerate(sd.vi_tri))
        dai = max(x for vt in vi_tri for x, _ in dinh_dat(goc[vt.ma], vt))
        moi = SoDo(sd.ty_le, dai, dien_tich(rap, sd.ty_le, cfg) / (dai * cfg.kho_vai), vi_tri)
        if kiem_so_do_chi_tiet(rap, moi, kiem)["hop_le"]:
            return moi
    return None
