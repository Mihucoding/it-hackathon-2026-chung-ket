"""Báo giá biết thương lượng: chỉnh đơn vài cái thì giá mỗi cái đổi ra sao, và muốn đạt một mức giá thì phải làm gì.

Mọi con số lấy từ các sơ đồ đã giác thật nên cách nào cũng mở ra được thành kế hoạch cắt. `bang` và `theo_so_luong` chỉ
trả mét vải và số bàn, không phụ thuộc giá: trang web kéo giá vải hay chi phí bàn thì chỉ cộng nhân lại, không phải giải
lại. Vì chỉ dùng sơ đồ đã giác, mức giá là "rẻ nhất trong kho đang có"; giác thêm thì có thể còn rẻ hơn.
"""
from __future__ import annotations

import dataclasses
import math
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Mapping, NamedTuple, Sequence

from ortools.sat.python import cp_model

from .cau_hinh import CauHinh
from .danh_doi import DON_VI, PhuongAn, bang_nhau, duong, tom_tat
from .doc_rap import ChiTiet
from .ke_hoach import KeHoach
from .ty_le import TyLe, dien_tich

GIAY_O = 1.0       # trần cho một lần giải; thường mất 5–50 ms
THEM_BAN = 3       # với mỗi mức chỉnh, xét từ số bàn ít nhất tới thêm bấy nhiêu bàn


class Cach(NamedTuple):
    """Cắt đơn `don` (thêm `them` cái, bớt `bot` cái so với khách đặt) hết `vai_mm` vải và `so_ban` bàn."""
    don: dict[str, int]
    them: int
    bot: int
    vai_mm: float
    so_ban: int
    ke_hoach: KeHoach
    chac: bool  # đã chứng minh là tốt nhất trong kho, không phải bản tạm khi hết giờ


def vai_chuan(rap: Mapping[str, Sequence[ChiTiet]], cfg: CauHinh, hieu_suat: float) -> dict[str, float]:
    """Vải chuẩn (mm) của một sản phẩm từng cỡ ở hiệu suất đang có: mốc để so công bằng khi đổi cỡ này lấy cỡ kia."""
    k = len(cfg.sizes)
    return {s: dien_tich(rap, tuple(int(i == j) for j in range(k)), cfg) / (cfg.kho_vai * hieu_suat) for i, s in enumerate(cfg.sizes)}


def _giai(dai: Mapping[TyLe, float], cfg: CauHinh, chuan: Mapping[str, float], them: int, bot: int,
          ban: int | None, giay: float = GIAY_O) -> Cach | None:
    """Đơn cách khách đặt đúng `them` cái thêm, `bot` cái bớt, số lượng từng cỡ là ẩn. `ban` None: tìm số bàn ít nhất.

    Tối thiểu số vải lãng phí so với `chuan` chứ không phải tổng vải, để khỏi "tiết kiệm" bằng cách đổi cỡ lớn lấy cỡ nhỏ.
    """
    m = cp_model.CpModel()
    cot = [r for r, d in dai.items() if d <= cfg.dai_toi_da]
    tran_lop, tran_ban = sum(cfg.don_hang.values()) + them, cfg.ban_toi_da if ban is None else ban
    x = {r: m.new_int_var(0, tran_lop, "") for r in cot}
    b = {r: m.new_int_var(0, tran_ban, "") for r in cot}
    q, tang, giam = {}, [], []
    for k, (s, dat) in enumerate(cfg.don_hang.items()):
        t, g = m.new_int_var(0, them, ""), m.new_int_var(0, min(bot, dat - 1), "")  # khách đặt cỡ nào thì vẫn còn cỡ đó
        q[s] = dat + t - g
        m.add(sum(r[k] * x[r] for r in cot if r[k]) == q[s])
        tang.append(t)
        giam.append(g)
        if them and bot:  # một cỡ không vừa thêm vừa bớt
            chieu = m.new_bool_var("")
            m.add(t == 0).only_enforce_if(chieu)
            m.add(g == 0).only_enforce_if(~chieu)
    m.add(sum(tang) == them)
    m.add(sum(giam) == bot)
    for r in cot:
        m.add(x[r] <= cfg.lop_toi_da * b[r])
        m.add(b[r] <= x[r])
    m.add(sum(b.values()) <= tran_ban)
    m.minimize(sum(b.values()) if ban is None else sum(round(DON_VI * dai[r]) * x[r] for r in cot)
               - sum(round(DON_VI * chuan[s]) * q[s] for s in q))
    giai = cp_model.CpSolver()
    giai.parameters.max_time_in_seconds = giay
    giai.parameters.num_workers = 1
    kq = giai.solve(m)
    if kq not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    # Mục tiêu không tính bàn khi đã đặt trần, nên số bàn lấy lại từ số lớp: đúng bằng số bàn ít nhất cho số lớp đó
    kh = {r: (giai.value(x[r]), -(-giai.value(x[r]) // cfg.lop_toi_da)) for r in cot if giai.value(x[r])}
    p = tom_tat(kh, dai)
    return Cach({s: giai.value(v) if not isinstance(v, int) else v for s, v in q.items()}, them, bot, p.vai_mm, p.so_ban, kh,
                kq == cp_model.OPTIMAL)


def _cac_ban(dai: Mapping[TyLe, float], cfg: CauHinh, chuan: Mapping[str, float], them: int, bot: int,
             giay: float = GIAY_O) -> list[Cach]:
    """Các cách đáng xét của một mức chỉnh: từ số bàn ít nhất trở lên, chỉ giữ cách mà thêm bàn thì bớt được vải."""
    it_ban = _giai(dai, cfg, chuan, them, bot, None, giay)
    ra: list[Cach] = []
    for ban in range(it_ban.so_ban, min(it_ban.so_ban + THEM_BAN, cfg.ban_toi_da) + 1) if it_ban else ():
        c = _giai(dai, cfg, chuan, them, bot, ban, giay)
        if c and (not ra or (c.so_ban > ra[-1].so_ban and lang_phi(c, chuan) < lang_phi(ra[-1], chuan) - 1.0)):
            ra.append(c)
    return ra


def dung_don(dai: Mapping[TyLe, float], cfg: CauHinh, giay: float | None = None, dang_bay: Sequence[PhuongAn] = ()) -> list[Cach]:
    """Các cách cắt đúng đơn khách, từ ít bàn tới ít vải. Xét rộng hơn các mức chỉnh và gộp cả các phương án `dang_bay`, để giá
    gốc không bao giờ cao hơn phương án trên trang.

    >>> cfg = CauHinh(don_hang={"S": 20, "M": 20}, lop_toi_da=20, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=9)
    >>> bay = [PhuongAn({(2, 1): (10, 1), (0, 1): (10, 1)}, 19700.0, 2, 1500.0, 10), PhuongAn({(1, 1): (9, 1)}, 9.0, 1, 1.0, 9)]
    >>> [(c.so_ban, c.vai_mm) for c in dung_don({(1, 1): 1000.0, (2, 0): 990.0, (0, 2): 990.0}, cfg, None, bay)]
    [(1, 20000.0), (2, 19700.0)]
    """
    du = [p for p in dang_bay if all(sum(r[k] * lop for r, (lop, _) in p.ke_hoach.items()) == cfg.don_hang[s] for k, s in enumerate(cfg.sizes))]
    ra: list[Cach] = []
    for p in sorted([*duong(dai, cfg, 2 * THEM_BAN, giay=giay), *du], key=lambda p: (p.so_ban, p.vai_mm)):
        if not ra or p.vai_mm < ra[-1].vai_mm - bang_nhau(p.vai_mm):
            ra.append(Cach(dict(cfg.don_hang), 0, 0, p.vai_mm, p.so_ban, p.ke_hoach, giay is None))
    return ra


def lang_phi(c: Cach, chuan: Mapping[str, float]) -> float:
    """Số mm vải dùng nhiều hơn mức chuẩn của đúng các cỡ trong đơn đó."""
    return c.vai_mm - sum(chuan[s] * n for s, n in c.don.items())


def bang(rap: Mapping[str, Sequence[ChiTiet]], dai: Mapping[TyLe, float], cfg: CauHinh, hieu_suat: float,
         them_td: int = 8, bot_td: int = 4, giay: float = GIAY_O, goc: Sequence[Cach] | None = None) -> list[Cach]:
    """Mọi cách chỉnh đơn đáng xét, thêm tới `them_td` cái và bớt tới `bot_td` cái; mức (0, 0) là đúng đơn khách.

    Giới hạn số lớp, chiều dài bàn giữ theo đơn khách. `dai`: {tỷ lệ: mm} của các sơ đồ đã qua bộ kiểm. `giay`: trần cho
    một lần giải. `goc`: kết quả `dung_don` nếu đã có sẵn.

    >>> o = ((0.0, 0.0), (500.0, 0.0), (500.0, 1000.0), (0.0, 1000.0))
    >>> rap = {s: [ChiTiet("T", s, o, 1)] for s in "SM"}
    >>> cfg = CauHinh(don_hang={"S": 10, "M": 11}, kho_vai=1000.0, lop_toi_da=10, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=9)
    >>> for c in bang(rap, {(1, 1): 1000.0, (0, 1): 500.0}, cfg, 1.0, 1, 1):
    ...     print(c.them, c.bot, c.don, c.vai_mm, c.so_ban)
    0 0 {'S': 10, 'M': 11} 10500.0 2
    0 1 {'S': 10, 'M': 10} 10000.0 1
    1 0 {'S': 11, 'M': 11} 11000.0 2
    1 1 {'S': 9, 'M': 12} 10500.0 2
    """
    if not dai:
        return []
    chuan = vai_chuan(rap, cfg, hieu_suat)
    o = [(t, g) for t in range(them_td + 1) for g in range(bot_td + 1) if t or g]
    with ThreadPoolExecutor(max(1, cfg.luong)) as tho:
        them_bot = [c for ds in tho.map(lambda v: _cac_ban(dai, cfg, chuan, *v, giay), o) for c in ds]
    return [*(dung_don(dai, cfg) if goc is None else goc), *them_bot]


def theo_so_luong(rap: Mapping[str, Sequence[ChiTiet]], dai: Mapping[TyLe, float], cfg: CauHinh, hieu_suat: float,
                  boi: Sequence[float] = (0.5, 0.75, 1.0, 1.5, 2.0, 3.0), giay: float = GIAY_O,
                  goc: Sequence[Cach] | None = None) -> list[tuple[int, list[Cach]]]:
    """Bảng giá theo số lượng: khách đặt ít đi hay nhiều lên mà giữ tỷ lệ cỡ thì cắt ra sao. Trả về [(số cái, các cách)].

    Mỗi mức cho xê dịch vài cái để tròn lớp; mức không ghép được từ các sơ đồ đang có thì bỏ.
    """
    chuan = vai_chuan(rap, cfg, hieu_suat)

    def lam(b: float) -> tuple[int, list[Cach]]:
        don = {s: max(1, round(n * b)) for s, n in cfg.don_hang.items()}
        tong = sum(don.values())
        c = dataclasses.replace(cfg, don_hang=don, ban_toi_da=math.ceil(cfg.ban_toi_da * max(1.0, b)))
        if b == 1:
            return tong, list(dung_don(dai, cfg) if goc is None else goc)
        return tong, _cac_ban(dai, c, chuan, 0, 0, giay)

    with ThreadPoolExecutor(max(1, cfg.luong)) as tho:
        return [(n, ds) for n, ds in tho.map(lam, boi) if ds]


def dong_goi(c: Cach) -> dict[str, Any]:
    """Một cách ở dạng gửi cho trang web."""
    return {"don": c.don, "them": c.them, "bot": c.bot, "vai_m": round(c.vai_mm / 1000, 4), "so_ban": c.so_ban,
            "ke_hoach": [[list(r), lop, ban] for r, (lop, ban) in c.ke_hoach.items()], "chac": c.chac}
