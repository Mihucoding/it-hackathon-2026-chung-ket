"""Tối ưu dần và các phương án có đặc trưng riêng cho file đề (vòng chung kết).

Mọi thứ tính trên một kho sơ đồ đã giác thật {tỷ lệ: sơ đồ}:

1. `toi_uu_dan` giác dần: vài lượt đầu đã có kế hoạch cắt đủ đơn, sau đó thử tỷ lệ mới, rồi dồn sức giác lại các sơ đồ
   mà kế hoạch tốt nhất đang dùng. Lúc nào cũng dừng được và lấy bản tốt nhất đang có.
2. `giai` tìm kế hoạch tốt nhất từ kho dưới các giới hạn số bàn, số lớp, chiều dài; `duong` là đường đánh đổi vải và số bàn.
3. `phuong_an` chọn các phương án mà mỗi bản có một lý do riêng để chọn.
"""
from __future__ import annotations

import dataclasses
import itertools
import math
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from functools import partial
from typing import Any, Callable, Iterable, Mapping, NamedTuple, Sequence

from ortools.linear_solver import pywraplp
from ortools.sat.python import cp_model

from .cau_hinh import CauHinh
from .doc_rap import ChiTiet
from .giac import SoDo, dung_duoc
from .ke_hoach import KeHoach, chon_ke_hoach_lon, ty_le_can_bang
from .kiem_tra import kiem_so_do
from .quy_tac import giac_co_quy_tac
from .ty_le import TyLe, dien_tich
from .uoc_tinh import UocTinhHieuSuat
from .vong_lap import HamGiac, KhongXepVua

DON_VI = 100               # 1 mm = 100 đơn vị nguyên trong CP-SAT
BANG_NHAU = 10.0           # mm; đề coi tổng vải chênh không quá 1 cm là bằng nhau, xem `bang_nhau`
GIAY_GIAI = 2.0            # trần cho một lần giải; thường chỉ mất 10–40 ms
IT_CO = 5                  # đơn tới bấy nhiêu cỡ thì giải nhanh, không phải rút gọn kho
MOI_MOI_VONG = 2           # mỗi vòng thử nhiều nhất bấy nhiêu tỷ lệ mới, để vòng nào cũng ra kế hoạch cắt đủ đơn
LUOT_IT_BAN = 2            # số lượt cuối của phần tìm rộng dành cho mục tiêu ít bàn
PHAN_PHU = 0.25            # phần giờ thêm để giác kỹ bản ít bàn và bản rẻ nhất khi chúng khác bản ít vải nhất
# Giác kỹ lại một sơ đồ lần thứ 1, 2, 3 thì ngắn thêm trung bình bấy nhiêu phần. Mỗi lần dài gấp đôi lần trước và đổi hạt
# giống: đơn ít chi tiết lợi nhờ hạt giống mới, đơn nhiều chi tiết lợi nhờ giờ dài (đo 5 đề, mỗi đề 12 lượt 3, 6 và 12 giây)
LOI_GIAC_LAI = (0.009, 0.005, 0.0035)
GAP_TOI_DA = 4             # lượt giác kỹ dài nhất bằng bấy nhiêu lần `giay_moi_so_do`


class Gia(NamedTuple):
    """Đơn giá dùng để so tiền. Mặc định là giá mẫu, xưởng tự sửa trên trang."""
    vai_m: float = 60_000.0    # đồng một mét vải
    ban: float = 500_000.0     # đồng một bàn trải: trải vải, cắt, đi lại


@dataclasses.dataclass(frozen=True)
class PhuongAn:
    """Một kế hoạch cùng các con số để so với bản khác. `nhan`: mã các đặc trưng của bản này."""
    ke_hoach: KeHoach
    vai_mm: float
    so_ban: int
    dai_nhat: float
    lop_nhat: int
    nhan: tuple[str, ...] = ()

    def tien(self, gia: Gia) -> float:
        return self.vai_mm / 1000 * gia.vai_m + self.so_ban * gia.ban


def bang_nhau(vai_mm: float) -> float:
    """Chênh nhau tới mức nào thì coi hai tổng vải là bằng nhau: 1 cm, nhưng đơn nhỏ thì không quá một phần vạn.

    >>> bang_nhau(700_000.0), bang_nhau(4_000.0)
    (10.0, 0.4)
    """
    return min(BANG_NHAU, 1e-4 * vai_mm)


def tom_tat(kh: KeHoach, dai: Mapping[TyLe, float], *nhan: str) -> PhuongAn:
    """Tính các con số so sánh của một kế hoạch.

    >>> tom_tat({(1, 1): (30, 2), (2, 0): (5, 1)}, {(1, 1): 1000.0, (2, 0): 900.0}, "vai")
    PhuongAn(ke_hoach={(1, 1): (30, 2), (2, 0): (5, 1)}, vai_mm=34500.0, so_ban=3, dai_nhat=1000.0, lop_nhat=15, nhan=('vai',))
    """
    return PhuongAn(kh, sum(lop * dai[r] for r, (lop, _) in kh.items()), sum(ban for _, ban in kh.values()),
                    max(dai[r] for r in kh), max(-(-lop // ban) for lop, ban in kh.values()), nhan)


# --- 1. Chọn kế hoạch từ kho ---

def giai(dai: Mapping[TyLe, float], cfg: CauHinh, muc: str = "vai", *, gia: Gia = Gia(), ban: int | None = None,
         lop: int | None = None, dai_td: float | None = None, vai_td: float | None = None,
         giay: float | None = None) -> KeHoach | None:
    """Kế hoạch cắt đúng đơn tốt nhất theo `muc` (vai | ban | tien), chỉ dùng các sơ đồ trong `dai` {tỷ lệ: mm}.

    Giới hạn thêm, để None thì chỉ theo `cfg`: tổng số bàn, số lớp mỗi bàn, chiều dài một sơ đồ, tổng vải (mm).
    `giay` là trần cho một lần giải, để None là `GIAY_GIAI`.
    Cùng mức vải (chênh trong 1 cm) thì lấy bản ít bàn hơn; cùng số bàn hay cùng tiền thì lấy bản ít vải hơn. Cách nào
    cũng không trải dư bàn, kể cả khi chi phí bàn bằng 0.

    >>> cfg = CauHinh(don_hang={"S": 20, "M": 20}, lop_toi_da=20, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=9)
    >>> kho = {(1, 1): 1000.0, (2, 0): 990.0, (0, 2): 990.0, (1, 0): 600.0, (0, 1): 600.0}
    >>> giai(kho, cfg), giai(kho, cfg, "ban"), giai(kho, cfg, lop=5)
    ({(2, 0): (10, 1), (0, 2): (10, 1)}, {(1, 1): (20, 1)}, {(2, 0): (10, 2), (0, 2): (10, 2)})
    >>> giai(kho, cfg, dai_td=700), giai(kho, cfg, ban=1, lop=5)
    ({(1, 0): (20, 1), (0, 1): (20, 1)}, None)
    """
    dai_td, lop = min(dai_td or math.inf, cfg.dai_toi_da), min(lop or cfg.lop_toi_da, cfg.lop_toi_da)
    cot = [r for r, d in dai.items() if d <= dai_td]
    muc_lop, tran_ban = lop // cfg.buoc_lop, max(cfg.ban_toi_da if ban is None else ban, 0)
    if not cot or muc_lop < 1 or tran_ban < 1:
        return None
    m = cp_model.CpModel()
    # Một sơ đồ không thể trải nhiều hơn số lớp mà cỡ ít áo nhất của nó cho phép
    toi_da = {r: min(math.floor(cfg.don_hang[s] * (1 + cfg.cat_du)) // (cfg.buoc_lop * n)
                     for s, n in zip(cfg.sizes, r) if n) for r in cot}
    x = {r: m.new_int_var(0, toi_da[r], "") for r in cot}
    b = {r: m.new_int_var(0, min(tran_ban, -(-toi_da[r] // muc_lop)), "") for r in cot}
    for k, s in enumerate(cfg.sizes):
        tong = sum(cfg.buoc_lop * r[k] * x[r] for r in cot if r[k])
        m.add_linear_constraint(tong, cfg.don_hang[s], math.floor(cfg.don_hang[s] * (1 + cfg.cat_du)))
    for r in cot:
        m.add(x[r] <= muc_lop * b[r])
        m.add(b[r] <= x[r])
    vai = sum(round(DON_VI * cfg.buoc_lop * (dai[r] + cfg.dau_ban)) * x[r] for r in cot)
    so_ban = sum(b.values())
    m.add(so_ban <= tran_ban)
    if vai_td is not None:
        m.add(vai <= math.floor(DON_VI * vai_td))
    # Đồng × DON_VI × 1000, làm tròn tới đồng một mét vải và đồng một bàn
    tien = round(gia.vai_m) * vai + round(gia.ban) * 1000 * DON_VI * so_ban
    bo_giai = cp_model.CpSolver()
    bo_giai.parameters.max_time_in_seconds = giay or GIAY_GIAI
    ra: KeHoach | None = None
    for ham, noi in {"vai": ((vai, 1), (so_ban, 0), (vai, 0)), "ban": ((so_ban, 0), (vai, 0)),
                     "tien": ((tien, 0), (vai, 0), (so_ban, 0))}[muc]:
        m.minimize(ham)
        if bo_giai.solve(m) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        ra = {r: (cfg.buoc_lop * bo_giai.value(x[r]), bo_giai.value(b[r])) for r in cot if bo_giai.value(x[r])}
        tot = round(bo_giai.objective_value)
        m.add(ham <= tot + noi * int(DON_VI * bang_nhau(tot / DON_VI)))
        m.clear_hints()
        for bien in itertools.chain(x.values(), b.values()):
            m.add_hint(bien, bo_giai.value(bien))
    return ra


def rong_ban(cfg: CauHinh) -> CauHinh:
    """Cấu hình với trần số bàn đủ rộng để không chặn kế hoạch nào đáng xem, vì đề không giới hạn số bàn.

    `ban_toi_da` tự đặt trong `doc_de` cố ý hẹp để mô hình đoán tỷ lệ mới còn nhỏ; ghép từ kho thì không cần hẹp.

    >>> rong_ban(CauHinh(don_hang={"S": 200, "M": 90}, lop_toi_da=20, ban_toi_da=9)).ban_toi_da
    42
    """
    return dataclasses.replace(cfg, ban_toi_da=max(cfg.ban_toi_da, 12 + 2 * sum(-(-n // cfg.lop_toi_da) for n in cfg.don_hang.values())))


def rut_gon(dai: Mapping[TyLe, float], cfg: CauHinh, giu: Iterable[TyLe] = (), nhieu: int = 60) -> dict[TyLe, float]:
    """Kho cho các phép tính phải trả lời nhanh. Từ 6 cỡ trở lên bộ giải chậm hẳn, nên chỉ giữ `nhieu` sơ đồ có triển vọng nhất
    (chiều dài so với giá trị các bộ trên nó, theo giá bóng của bài chọn sơ đồ bỏ ràng buộc nguyên), sơ đồ một cỡ một bộ và `giu`.

    >>> cfg = CauHinh(don_hang=dict.fromkeys("ABCDEF", 9))
    >>> le = {tuple(int(i == j) for j in range(6)): 100.0 for i in range(6)}
    >>> kho = {**le, (1,) * 6: 500.0, (2, 2, 0, 0, 0, 0): 390.0, (0, 0, 2, 2, 0, 0): 399.0}
    >>> [r for r in rut_gon(kho, cfg, [(0, 0, 2, 2, 0, 0)], 1) if r not in le]
    [(1, 1, 1, 1, 1, 1), (0, 0, 2, 2, 0, 0)]
    """
    if len(cfg.sizes) <= IT_CO or len(dai) <= nhieu:
        return dict(dai)
    lp = pywraplp.Solver.CreateSolver("GLOP")
    x = {r: lp.NumVar(0, lp.infinity(), "") for r in dai}
    hang = [lp.Add(sum(r[k] * v for r, v in x.items() if r[k]) == cfg.don_hang[s]) for k, s in enumerate(cfg.sizes)]
    lp.Minimize(sum(dai[r] * v for r, v in x.items()))
    if lp.Solve() != pywraplp.Solver.OPTIMAL:
        return dict(dai)
    gia = [h.dual_value() for h in hang]
    kem = {r: d / max(1e-9, sum(g * n for g, n in zip(gia, r))) for r, d in dai.items() if sum(r) > 1}
    chon = {*sorted(kem, key=kem.get)[:nhieu], *giu}
    return {r: d for r, d in dai.items() if r in chon or sum(r) == 1}


def duong(dai: Mapping[TyLe, float], cfg: CauHinh, them: int = 6, **gioi_han: Any) -> list[PhuongAn]:
    """Đường đánh đổi: ít vải nhất với từng trần số bàn, từ mức ít bàn nhất trở lên, chỉ giữ mức có bớt được vải.

    Đi từng bước tới nhiều hơn `them` bàn thì nhảy thẳng tới bản ít vải nhất, để đường luôn kết thúc ở đó.

    >>> cfg = CauHinh(don_hang={"S": 20, "M": 20}, lop_toi_da=20, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=9)
    >>> [(p.so_ban, p.vai_mm) for p in duong({(1, 1): 1000.0, (2, 0): 990.0, (0, 2): 990.0}, cfg)]
    [(1, 20000.0), (2, 19800.0)]
    """
    kh = giai(dai, cfg, "ban", **gioi_han)
    ra: list[PhuongAn] = []
    while kh is not None:
        p = tom_tat(kh, dai)
        if ra and p.vai_mm >= ra[-1].vai_mm - bang_nhau(p.vai_mm):
            break
        ra.append(p)
        if p.so_ban >= cfg.ban_toi_da:
            break
        if p.so_ban >= ra[0].so_ban + them:
            cuoi = giai(dai, cfg, "vai", **gioi_han)
            if cuoi and (q := tom_tat(cuoi, dai)).vai_mm < p.vai_mm - bang_nhau(p.vai_mm):
                ra.append(q)
            break
        # Đòi ít vải hơn hẳn mức đang có: hết cách thì dừng ngay, khỏi thử từng số bàn
        # Bộ giải làm tròn chiều dài tới 0,01 mm nên đơn vài nghìn lớp lệch được cả xăng-ti-mét: trừ thêm phần đó
        du = 0.5 / DON_VI * sum(lop for lop, _ in p.ke_hoach.values()) + 0.01
        kh = giai(dai, cfg, "ban", **{**gioi_han, "vai_td": p.vai_mm - bang_nhau(p.vai_mm) - du})
    return ra


# --- 2. Phương án có đặc trưng ---

def _hon_ro(p: PhuongAn, q: PhuongAn) -> bool:
    """p hơn q rõ ở ít nhất một mặt mà xưởng nhìn thấy được: vải, số bàn, chiều dài bàn hoặc độ dày xấp vải."""
    return (p.vai_mm < q.vai_mm * 0.997 or p.so_ban < q.so_ban or p.dai_nhat <= q.dai_nhat * 0.85
            or p.lop_nhat <= q.lop_nhat * 0.8)


def _nho_nhat(dat: Callable[[Any], KeHoach | None], muc: Sequence[Any]) -> KeHoach | None:
    """Kế hoạch ứng với mức nhỏ nhất trong dãy tăng `muc` mà `dat` còn ra kế hoạch (chia đôi)."""
    trai, phai, tot = 0, len(muc) - 1, None
    while trai <= phai:
        giua = (trai + phai) // 2
        if (kh := dat(muc[giua])) is not None:
            tot, phai = kh, giua - 1
        else:
            trai = giua + 1
    return tot


def phuong_an(dai: Mapping[TyLe, float], cfg: CauHinh, gia: Gia = Gia(), so: int = 4, giay: float | None = None,
              san: KeHoach | None = None) -> list[PhuongAn]:
    """Tối đa `so` phương án, mỗi bản có một lý do riêng để chọn; bản ít vải nhất đứng đầu.

    Mã đặc trưng, xét theo thứ tự: vai (ít vải nhất), ban (ít bàn nhất), tien (rẻ nhất), can_bang (tốn thêm dưới 0,3% vải
    mà bớt bàn), ngan (bàn cắt ngắn), mong (xấp vải mỏng), du_phong (không dùng sơ đồ chính của bản đầu). Một bản thắng
    nhiều mặt thì mang nhiều nhãn. Bản thêm vào phải hơn rõ từng bản đã có ở ít nhất một mặt; chỉ bản dự phòng được miễn,
    để đơn nào ghép được cũng có ít nhất 3 bản. `san`: kế hoạch đã có, bản đứng đầu không được tốn vải hơn nó.

    >>> cfg = CauHinh(don_hang={"S": 20, "M": 20}, lop_toi_da=20, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=9)
    >>> kho = {(1, 1): 1000.0, (2, 0): 990.0, (0, 2): 990.0, (1, 0): 505.0, (0, 1): 505.0}
    >>> for p in phuong_an(kho, cfg):
    ...     print(p.nhan, p.vai_mm, p.so_ban, p.dai_nhat, p.lop_nhat)
    ('vai',) 19800.0 2 990.0 10
    ('ban', 'tien') 20000.0 1 1000.0 20
    ('ngan',) 20200.0 2 505.0 20
    ('mong',) 19860.0 3 1000.0 7
    """
    chon = partial(giai, giay=giay)
    goc = chon(dai, cfg, "vai")
    if san and san.keys() <= dai.keys():
        cu = tom_tat(san, dai).vai_mm
        if goc is None or cu < tom_tat(goc, dai).vai_mm - bang_nhau(cu):
            goc = san
    if goc is None:
        return []
    ds = [tom_tat(goc, dai, "vai")]
    it_vai = ds[0].vai_mm

    def them(kh: KeHoach | None, ma: str, bat_buoc: bool = False) -> None:
        """Trùng bản đã có thì gộp nhãn; hơn rõ mọi bản đã có (hoặc `bat_buoc`) thì thêm."""
        if kh is None:
            return
        p = tom_tat(kh, dai, ma)
        for i, q in enumerate(ds):
            if p.so_ban == q.so_ban and abs(p.vai_mm - q.vai_mm) <= bang_nhau(q.vai_mm) and (p.lop_nhat, p.dai_nhat) == (q.lop_nhat, q.dai_nhat):
                if ma in ("vai", "ban", "tien"):
                    ds[i] = dataclasses.replace(q, nhan=(*q.nhan, ma))
                return
        if len(ds) < so and (bat_buoc or ma in ("ban", "tien") or all(_hon_ro(p, q) for q in ds)):
            ds.append(p)

    ban = chon(dai, cfg, "ban")
    them(ban, "ban")
    them(chon(dai, cfg, "tien", gia=gia), "tien")
    them(chon(dai, cfg, "ban", vai_td=1.003 * it_vai), "can_bang")
    tran = {"ban": min(sum(b for _, b in ban.values()) + 2, cfg.ban_toi_da), "vai_td": 1.02 * it_vai + BANG_NHAU} if ban else {}
    dai_dung = sorted(d for d in dai.values() if d <= ds[0].dai_nhat * 0.85)
    them(_nho_nhat(lambda d: chon(dai, cfg, "vai", dai_td=d, **tran), dai_dung), "ngan")
    them(_nho_nhat(lambda n: chon(dai, cfg, "vai", lop=n, **tran), range(1, int(min(p.lop_nhat for p in ds) * 0.8) + 1)), "mong")
    # Dự phòng: lần lượt bỏ sơ đồ ngốn nhiều vải nhất của từng bản đã có
    for p in list(ds):
        if len(ds) >= max(3, min(so, 3)):
            break
        chinh = {max(q.ke_hoach, key=lambda r: q.ke_hoach[r][0] * dai[r]) for q in (ds[0], p)}
        them(chon({r: d for r, d in dai.items() if r not in chinh}, cfg, "vai"), "du_phong", bat_buoc=True)
    return ds


# --- 3. Giác dần ---

def _loi_neu_giac_lai(p: PhuongAn, dai: Mapping[TyLe, float], so_lan: Mapping[TyLe, int], giay_con: float,
                      giay: Callable[[TyLe, int], float]) -> tuple[float, list[TyLe]]:
    """Đoán số mm vải bớt được nếu dồn `giay_con` giây vào giác kỹ các sơ đồ của kế hoạch, và thứ tự nên giác.

    Lượt nào bớt được nhiều vải nhất trên mỗi giây thì làm trước. `giay(r, n)`: số giây của lượt giác thứ `n` cho `r`.
    """
    nang = {r: lop * dai[r] for r, (lop, _) in p.ke_hoach.items()}
    lan, tong, thu_tu = {r: so_lan[r] for r in nang}, 0.0, []

    def loi(r: TyLe) -> float:
        return nang[r] * LOI_GIAC_LAI[min(lan[r], len(LOI_GIAC_LAI)) - 1]

    while vua := [r for r in nang if giay(r, lan[r]) <= giay_con + 1e-6]:
        r = max(vua, key=lambda r: loi(r) / giay(r, lan[r]))
        giay_con -= giay(r, lan[r])
        tong += loi(r)
        lan[r] += 1
        thu_tu.append(r)
    return tong, thu_tu


def toi_uu_dan(rap: Mapping[str, Sequence[ChiTiet]], cfg: CauHinh, ham_giac: HamGiac = giac_co_quy_tac, *,
               gia: Gia = Gia(), bao: Callable[[dict[str, Any]], None] | None = None, dung: Callable[[], bool] = lambda: False,
               kho_san: Mapping[TyLe, SoDo] | None = None, da_qua: float = 0.0) -> tuple[KeHoach | None, dict[TyLe, SoDo], bool]:
    """Giác dần tới khi hết giờ giác hoặc `dung()` trả True. Trả về (kế hoạch ít vải nhất, kho sơ đồ, đã tìm hết ý tưởng).

    Giờ giác là `so_lan_giac` × `giay_moi_so_do`: nửa đầu tìm rộng bằng các lượt ngắn, nửa sau giác kỹ lại những sơ đồ
    đang dùng. Sơ đồ ít bộ hội tụ nhanh nên được chia ít giây hơn, nhờ vậy thử được nhiều tỷ lệ hơn. Cuối cùng thêm một
    phần tư giờ cho bản ít bàn và bản rẻ nhất, để so với bản ít vải cho công bằng. `bao` nhận một bản tin sau mỗi lượt
    giác. Bấm dừng thì trả ngay, lượt đang chạy bị bỏ.

    Có `kho_san` (sơ đồ do `loi_chung_ket` giác, mất `da_qua` giây) thì chỉ làm phần cuối: tìm thêm cách phối cho kế hoạch
    ít bàn rồi giác kỹ bản ít bàn và bản rẻ nhất.
    """
    giay_du = cfg.giay_moi_so_do
    giay_it = min(1.0, giay_du)
    ngan_sach = cfg.so_lan_giac * giay_du
    so_tho = max(1, min(cfg.song_song_so_do, 4))
    rong = rong_ban(cfg)
    kho: dict[TyLe, SoDo] = dict(kho_san or {})
    so_lan: Counter[TyLe] = Counter(dict.fromkeys(kho, 1))
    da_dung, bat_dau = ngan_sach if kho else 0.0, time.monotonic() - da_qua
    # Đơn nhiều cỡ: các lần giải giữa chừng chỉ để báo tin và chọn sơ đồ giác tiếp nên không chờ tới lời giải tốt nhất
    giay_tam = None if len(cfg.sizes) <= IT_CO else 0.3
    tot: PhuongAn | None = None

    def giay(r: TyLe, lan: int) -> float:
        """Số giây cho lượt giác thứ `lan` (từ 0) của tỷ lệ `r`: theo số bộ, lượt đầu bằng nửa, mỗi lượt sau dài gấp đôi."""
        co = max(0.25, min(1.0, sum(r) / so_bo_lon))
        return max(giay_it, giay_du * co * min(GAP_TOI_DA, 2.0 ** (lan - 1)))

    def dai_dung() -> dict[TyLe, float]:
        return {r: sd.dai for r, sd in kho.items() if sd.vi_tri and sd.dai <= cfg.dai_toi_da}

    def giac(ds: Sequence[TyLe], pha: str) -> None:
        """Giác `ds` song song; tỷ lệ giác lại thì chỉ thay khi ngắn hơn và qua bộ kiểm."""
        nonlocal da_dung, tot
        if not ds or dung():
            return
        luong = max(1, cfg.luong // min(so_tho, len(ds)))
        tho, viec = ThreadPoolExecutor(so_tho), {}

        def mot(*a: Any) -> SoDo:
            with dung_duoc(dung):
                return ham_giac(*a)

        for r in ds:
            c = dataclasses.replace(cfg, giay_moi_so_do=giay(r, so_lan[r]), luong=luong, seed=cfg.seed + 1000 * so_lan[r])
            viec[tho.submit(mot, rap, r, c)] = r, c.giay_moi_so_do
            so_lan[r] += 1
        tho.shutdown(wait=False)
        while viec and not dung():
            for v in sorted(wait(viec, timeout=0.2, return_when=FIRST_COMPLETED).done, key=list(viec).index):
                (r, het_giay), sd = viec.pop(v), v.result()
                cu = kho.get(r)
                da_dung += het_giay
                if cu is None or (sd.dai < cu.dai and not kiem_so_do(rap, sd, cfg)):
                    kho[r] = sd
                if bao:
                    kh = giai(dai_dung(), rong, "vai", giay=giay_tam)
                    tot = min(filter(None, (tot, kh and tom_tat(kh, dai_dung()))), key=lambda p: p.vai_mm, default=None)
                    bao({"giay": time.monotonic() - bat_dau, "pha": pha,
                         "phan_tram": min(100.0, 100 * da_dung / (ngan_sach * (1 + PHAN_PHU))),
                         "ty_le": r, "dai": sd.dai, "hieu_suat": sd.hieu_suat, "truoc": None if cu is None else cu.dai,
                         "tot": tot, "kho": kho})
        for v in viec:  # bấm dừng giữa chừng: lượt còn xếp hàng thì bỏ hẳn, khỏi chạy tiếp cho không ai dùng
            v.cancel()

    def con(han: float) -> int:
        """Còn thử được bao nhiêu sơ đồ lớn mới trước khi dùng hết `han` giây giác."""
        return int((han - da_dung) / giay(dau, 0) + 1e-6)

    def xin(uu_tien: str) -> list[TyLe]:
        """Các tỷ lệ chưa giác của kế hoạch hứa hẹn nhất, ưu tiên kế hoạch cần ít sơ đồ mới."""
        mo_hinh = UocTinhHieuSuat().mo_hinh(rap, kho, cfg)
        cfg_chon = dataclasses.replace(cfg, giay_chon=min(cfg.giay_chon, GIAY_GIAI))
        nhieu = max(MOI_MOI_VONG if kho_san else 1, con(ngan_sach))
        for moi in sorted({min(n, nhieu) for n in (MOI_MOI_VONG, MOI_MOI_VONG + 1, nhieu)}):
            try:
                kh, _ = chon_ke_hoach_lon(rap, {r: sd.dai for r, sd in kho.items()}, lambda r: float(mo_hinh([r])[0]),
                                          cfg_chon, uu_tien, so_moi_toi_da=moi)
            except TimeoutError:
                continue
            if kh is not None:
                return sorted((r for r in kh if r not in kho), key=lambda r: -kh[r][0] * sum(r))
        return []

    def giac_ban_khac() -> None:
        """Giác kỹ bản ít bàn và bản rẻ nhất, khi chúng khác bản ít vải nhất."""
        while not dung():
            dai = dai_dung()
            kh = [giai(dai, rong, "vai", giay=giay_tam), giai(dai, rong, "ban", giay=giay_tam), giai(dai, rong, "tien", gia=gia, giay=giay_tam)]
            if not ky([tom_tat(k, dai) for k in kh[1:] if k and set(k) - set(kh[0] or {})], ngan_sach * (1 + PHAN_PHU), "phu"):
                return

    def ky(p_ds: Sequence[PhuongAn], han: float, pha: str) -> bool:
        """Một đợt giác kỹ cho kế hoạch có triển vọng ít vải nhất sau khi dồn hết phần giờ còn lại."""
        dai = dai_dung()
        doan = [(p.vai_mm - bot, i, thu_tu) for i, p in enumerate(p_ds)
                for bot, thu_tu in [_loi_neu_giac_lai(p, dai, so_lan, han - da_dung, giay)] if thu_tu]
        if doan:  # giao dư một lượt cho mỗi luồng để không luồng nào phải ngồi chờ
            giac(list(dict.fromkeys(min(doan)[2]))[:so_tho * 2], pha)
        return bool(doan)

    dai_nhat = cfg.dai_toi_da * cfg.kho_vai * 0.80
    can_bang = [r for n in range(cfg.ao_toi_da, 0, -1)
                if any(r := ty_le_can_bang(n, cfg)) and dien_tich(rap, r, cfg) <= dai_nhat]
    if not can_bang and kho:  # bàn cắt ngắn mà lõi đã xếp khít hơn mức đoán: lấy cỡ sơ đồ từ chính kho đó
        can_bang = [max(kho, key=sum)]
    if not can_bang:
        raise KhongXepVua("Một áo cũng không xếp vừa. Kiểm tra đơn vị và chiều dài tối đa")
    dau, so_bo_lon = can_bang[0], sum(can_bang[0])
    if kho_san:
        while con(ngan_sach * (1 + PHAN_PHU / 2)) > 0 and not dung() and (moi := xin("it_ban")):
            giac(moi, "phu")
        giac_ban_khac()
        return giai(dai_dung(), rong, "vai"), kho, False
    giac([dau], "mo")
    if not dai_dung() and not dung():
        raise KhongXepVua("Sơ đồ đầu tiên không xếp vừa dai_toi_da; hãy giảm ao_toi_da")
    if con(ngan_sach) >= 6 and not dung():
        # Vài sơ đồ ít bộ, để bộ ước tính biết đơn này sơ đồ nhỏ khít hơn hay sơ đồ lớn khít hơn
        giac([r for r in dict.fromkeys(can_bang) if sum(r) in (2, 3, 4) and r not in kho][:so_tho * 2], "mo")

    # Tìm rộng: nửa đầu thời gian giác, vài lượt cuối tìm kế hoạch ít bàn. Chưa ghép đủ đơn thì còn giờ là còn tìm
    het: set[str] = set()
    while con(ngan_sach) > 0 and not dung():
        con_nua = con(ngan_sach / 2)
        if len(het) == 2 or (con_nua <= 0 and giai(dai_dung(), rong, "ban") is not None):
            break
        uu_tien = "it_ban" if "it_vai" in het or (con_nua <= LUOT_IT_BAN and "it_ban" not in het) else "it_vai"
        if moi := xin(uu_tien):
            het.clear()
            giac(moi, "tim")
        else:
            het.add(uu_tien)

    while not dung() and ky(duong(dai_dung(), rong), ngan_sach, "ky"):
        pass
    giac_ban_khac()
    return giai(dai_dung(), rong, "vai"), kho, len(het) == 2
