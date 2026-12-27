"""Nối bộ lập kế hoạch cả đơn của đội (`chung_ket/`, `ke_hoach/`, lõi `nest so-do`) vào phần mềm.

Mỗi đơn chạy trong một tiến trình con, vì `ke_hoach/` giữ vài giá trị chung cho cả tiến trình và vì như vậy mới dừng được
ngay. Sau mỗi lượt giác, tiến trình con gửi về một dòng JSON; tiến trình cha giữ kho sơ đồ ngắn nhất nên bấm dừng, quá giờ
hay tiến trình con hỏng thì vẫn còn mọi sơ đồ đã giác. Kho đó giao cho `danh_doi.toi_uu_dan` giác thêm bản ít bàn, bản rẻ
nhất và ghép phương án. Đơn mà lõi này không nhận thì `toi_uu_dan` làm từ đầu.
"""
from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .cau_hinh import GOC_REPO, CauHinh
from .danh_doi import PHAN_PHU, PhuongAn, giai, rong_ban, tom_tat
from .doc_rap import ChiTiet
from .giac import SoDo, ViTri, co_canh_soc, dinh_dat, goc_cua_de
from .kiem_tra import kiem_so_do
from .ty_le import TyLe, dien_tich

HUONG = {"mot_chieu": "one_way", "cung_chieu_ao": "set_way", "hai_chieu": "free"}
# Phần của `so_lan_giac` x `giay_moi_so_do`, còn lại để `toi_uu_dan` giác bản ít bàn và bản rẻ nhất. Đo 11 đề: so với giao hết
# (0,75), bản ít vải nhất ngang nhau (6.978 và 6.977 m), bản ít bàn nhất bớt được 26 m vải và 4 bàn, cả lượt không lâu hơn
PHAN_GIO = 0.55
GIAY_IT_NHAT = 5.0     # ít giờ hơn thì bộ lập kế hoạch chưa kịp thử sơ đồ dài
GIAY_CHO_THEM = 10.0   # quá hạn bấy nhiêu giây thì dừng tiến trình con, lấy kho đang có
CHANG = ((0.22, "mo"), (0.47, "tim"), (1.0, "ky"))  # mốc theo phần giờ, khớp `Planner.share`
NEST = GOC_REPO / "solver_cpp" / "bin" / ("nest.exe" if os.name == "nt" else "nest")


def giay_chay(cfg: CauHinh) -> float:
    """Số giây giao cho bộ lập kế hoạch.

    >>> giay_chay(CauHinh(giay_moi_so_do=6, so_lan_giac=8))
    26.4
    """
    return round(PHAN_GIO * cfg.so_lan_giac * cfg.giay_moi_so_do, 3)


def nhan_duoc(cfg: CauHinh) -> bool:
    """Lõi này chỉ biết luật của đề: ba chế độ hướng, cắt đúng đơn, khe đều. Quy tắc riêng của xưởng thì để bộ giác cũ.

    >>> de = CauHinh(che_do_canh_soi="hai_chieu", buoc_lop=1, cat_du=0.0, dau_ban=0.0, giay_moi_so_do=6, so_lan_giac=8)
    >>> import dataclasses
    >>> [nhan_duoc(dataclasses.replace(de, **x)) for x in ({}, {"goc_chi_tiet": {"A": (0.0,)}}, {"goc_chi_tiet": {"A": (90.0,)}}, {"so_lan_giac": 1})]
    [True, True, False, False]
    """
    return (cfg.che_do_canh_soi in HUONG and cfg.buoc_lop == 1 and cfg.cat_du == 0 and cfg.dau_ban == 0
            and cfg.nghieng_toi_da == 0 and giay_chay(cfg) >= GIAY_IT_NHAT
            and not (co_canh_soc(cfg) or cfg.vung_loi_vai or cfg.khe_rieng or cfg.nhom_ep_keo or cfg.chong_lech_mau)
            and goc_cua_de(cfg))


# --- Tiến trình cha ---

def _yeu_cau(rap: Mapping[str, Sequence[ChiTiet]], cfg: CauHinh) -> dict[str, Any]:
    return {"W": cfg.kho_vai, "don": {s: cfg.don_hang[s] for s in cfg.sizes}, "huong": HUONG[cfg.che_do_canh_soi],
            "khe": cfg.bien_khe, "lop": cfg.lop_toi_da, "bo": cfg.ao_toi_da, "dai": cfg.dai_toi_da,
            "ghim": {ten: int(g[0]) for ten, g in cfg.goc_chi_tiet.items() if len(set(g)) == 1},
            "giay": giay_chay(cfg), "luong": max(1, cfg.luong), "seed": cfg.seed,
            "manh": [[c.ten, s, c.so_luong, c.hinh] for s in cfg.sizes for c in rap[s]]}


def doi_so_do(rap: Mapping[str, Sequence[ChiTiet]], cfg: CauHinh, r: TyLe, dat: Sequence[Sequence[float]]) -> SoDo:
    """Sơ đồ từ danh sách [số thứ tự chi tiết, góc, x, y]. Hai bên cùng đặt chi tiết bằng phép xoay quanh gốc rồi dời.

    >>> o = ((0.0, 0.0), (60.0, 0.0), (60.0, 80.0), (0.0, 80.0))
    >>> cfg = CauHinh(don_hang={"S": 1}, kho_vai=100)
    >>> doi_so_do({"S": [ChiTiet("A", "S", o, 1)]}, cfg, (1,), [[0, 180, 60.0, 80.0]])
    SoDo(ty_le=(1,), dai=60.0, hieu_suat=0.8, vi_tri=(ViTri(ma='A|S', goc=180.0, tx=60.0, ty=80.0),))
    """
    manh = [c for s in cfg.sizes for c in rap[s]]
    vi_tri = tuple(ViTri(f"{manh[int(k)].ten}|{manh[int(k)].size}", float(goc), float(x), float(y)) for k, goc, x, y in dat)
    dai = max(x for (k, *_), vt in zip(dat, vi_tri) for x, _ in dinh_dat(manh[int(k)].hinh, vt))
    return SoDo(r, dai, dien_tich(rap, r, cfg) / (dai * cfg.kho_vai), vi_tri)


def _dung_han(con: subprocess.Popen) -> None:
    """Dừng tiến trình con cùng các lượt giác C++ nó đang mở."""
    if con.poll() is None:
        try:
            os.killpg(con.pid, signal.SIGKILL) if os.name == "posix" else con.kill()
        except (ProcessLookupError, PermissionError):  # vừa tự thoát xong; macOS báo PermissionError chứ không báo như Linux
            pass
    con.wait()


def _cat_du_don(rap: Mapping[str, Sequence[ChiTiet]], cfg: CauHinh, kho: dict[TyLe, SoDo]) -> bool:
    """Kho ghép đủ đơn bằng các sơ đồ qua bộ kiểm không; sơ đồ nào có lỗi thì bỏ khỏi kho."""
    while (kh := giai({r: sd.dai for r, sd in kho.items()}, rong_ban(cfg), "vai")) is not None:
        hong = [r for r in kh if kiem_so_do(rap, kho[r], cfg)]
        if not hong:
            return True
        for r in hong:
            del kho[r]
    return False


def giac_ca_don(rap: Mapping[str, Sequence[ChiTiet]], cfg: CauHinh, *, bao: Callable[[dict[str, Any]], None] | None = None,
                dung: Callable[[], bool] = lambda: False) -> dict[TyLe, SoDo]:
    """Kho sơ đồ {tỷ lệ: sơ đồ ngắn nhất} cắt đủ đơn. `bao`, `dung` như ở `danh_doi.toi_uu_dan`.

    Kho rỗng khi máy chưa có lõi, đơn có quy tắc riêng, hoặc hết giờ mà chưa ghép đủ đơn.
    """
    if not nhan_duoc(cfg) or not os.access(NEST, os.X_OK):
        return {}
    kho: dict[TyLe, SoDo] = {}
    tot: PhuongAn | None = None
    bat_dau, giay = time.monotonic(), giay_chay(cfg)
    dong: queue.Queue[str | None] = queue.Queue()
    moi_buoc = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, (str(GOC_REPO), os.environ.get("PYTHONPATH"))))}
    # Bảng va chạm và file tạm của lõi nằm trọn trong thư mục này, dừng ngang cũng không để lại rác
    with tempfile.TemporaryDirectory(prefix="ca-don-", ignore_cleanup_errors=True) as tam:
        con = subprocess.Popen([sys.executable, "-B", "-m", "giac.loi_chung_ket"], cwd=Path(__file__).resolve().parents[1],
                               env={**moi_buoc, "TMPDIR": tam, "TEMP": tam, "TMP": tam}, start_new_session=True, text=True,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8")

        def doc() -> None:
            for s in con.stdout:
                dong.put(s)
            dong.put(None)

        threading.Thread(target=doc, daemon=True).start()
        try:
            con.stdin.write(json.dumps(_yeu_cau(rap, cfg)) + "\n")
            con.stdin.flush()  # để ngỏ: tiến trình cha mất thì tiến trình con thấy ống đóng và tự dừng
            thu_luc = 0.0
            while not dung() and time.monotonic() - bat_dau < giay + GIAY_CHO_THEM:
                try:
                    s = dong.get(timeout=0.2)
                except queue.Empty:
                    continue
                if s is None:
                    break
                tin = json.loads(s)
                r = tuple(tin["r"]) if tin["r"] else None
                truoc = kho[r].dai if r in kho else None
                for r_moi, dat in tin["so_do"]:
                    sd = doi_so_do(rap, cfg, tuple(r_moi), dat)
                    if sum(r_moi) <= cfg.ao_toi_da and sd.dai <= cfg.dai_toi_da and (sd.ty_le not in kho or sd.dai < kho[sd.ty_le].dai):
                        kho[sd.ty_le] = sd
                if not bao:
                    continue
                dai = {q: sd.dai for q, sd in kho.items()}
                da_chay, kh = time.monotonic() - bat_dau, {tuple(q): (lop, -(-lop // cfg.lop_toi_da)) for q, lop in tin["ke_hoach"]}
                if not kh and tot is None and da_chay > thu_luc and all(any(q[i] for q in kho) for i in range(len(cfg.sizes))):
                    kh, thu_luc = giai(dai, rong_ban(cfg), "vai") or {}, da_chay + 1.0
                if kh and kh.keys() <= dai.keys() and (tot is None or tom_tat(kh, dai).vai_mm < tot.vai_mm):
                    tot = tom_tat(kh, dai)
                if r is not None:
                    phan = min(1.0, da_chay / giay)
                    d = tin["dai"] or float("inf")
                    bao({"giay": da_chay, "pha": next(ten for moc, ten in CHANG if phan <= moc), "phan_tram": 100 * phan / (1 + PHAN_PHU), "ty_le": r,
                         "dai": d, "hieu_suat": dien_tich(rap, r, cfg) / (d * cfg.kho_vai), "truoc": truoc, "tot": tot, "kho": kho})
        except BrokenPipeError:
            pass
        finally:
            _dung_han(con)
            con.stdin.close()
            con.stdout.close()
    return kho if _cat_du_don(rap, cfg, kho) else {}


# --- Tiến trình con ---

def _con() -> None:
    """Đọc một yêu cầu từ stdin, chạy `Planner`, mỗi lượt giác xong ghi một dòng JSON ra stdout."""
    ra, sys.stdout = sys.stdout, sys.stderr  # thư viện có in gì thì cũng không lẫn vào ống tin
    y = json.loads(sys.stdin.readline())

    def canh_cha() -> None:
        sys.stdin.read()
        os.killpg(0, signal.SIGKILL) if os.name == "posix" else os._exit(1)

    threading.Thread(target=canh_cha, daemon=True).start()
    from chung_ket.app import nest
    from chung_ket.app.model import Piece, Problem
    from chung_ket.app.plan import Limits, Planner

    khoa, da_gui = threading.Lock(), {}

    def gui(r: TyLe | None, dai: float | None, so_do: Mapping[TyLe, Any], ke_hoach: Mapping[TyLe, int]) -> None:
        with khoa:
            moi = {q: m for q, m in so_do.items() if m.length < da_gui.get(q, float("inf")) and m.length <= y["dai"] + 1e-6}
            da_gui.update({q: m.length for q, m in moi.items()})
            ra.write(json.dumps({"r": r, "dai": dai, "ke_hoach": list(ke_hoach.items()),
                                 "so_do": [[q, [[it.piece, it.rot, it.x, it.y] for it in m.items]] for q, m in moi.items()]}) + "\n")
            ra.flush()

    class LapKeHoach(Planner):
        """Chỉ cần kho sơ đồ, nên bỏ phần ghép phương án ở cuối: `danh_doi.phuong_an` ghép theo tiêu chí của trang."""

        def plans(self) -> list:
            gui(None, None, self.usable_markers(), self.current)
            return []

    def sau_luot(ham: Callable[..., None]) -> Callable[..., None]:
        def chay(viec: Any, *a: Any) -> None:
            ham(viec, *a)
            m, r = viec.marker, tuple(viec.ratio.get(s, 0) for s in y["don"])
            gui(r, m and m.length, {r: m} if m else {}, {})
        return chay

    # Mọi lượt giác của cả hai lõi đều kết thúc ở hai hàm này
    nest.SoDoJob._wait, nest.NestJob._read = sau_luot(nest.SoDoJob._wait), sau_luot(nest.NestJob._read)
    p = Problem(y["W"], y["don"], [Piece(ten, s, n, tuple(map(tuple, hinh))) for ten, s, n, hinh in y["manh"]])
    LapKeHoach(p, nest.Settings(y["huong"], gap=y["khe"], pins=y["ghim"]), Limits(y["lop"], y["bo"], y["dai"]), y["giay"], y["luong"],
               on_change=lambda pl: gui(None, None, pl.usable_markers(), pl.current), seed=y["seed"]).run()


if __name__ == "__main__":
    _con()
    os._exit(0)  # các luồng nền còn chờ stdin
