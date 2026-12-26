"""API riêng của vòng chung kết: xem máy tối ưu trực tiếp, đánh đổi vải và số bàn, báo giá, kiểm định file kết quả.

Tách khỏi `web/app.py` để phần viết mới trong giờ thi nằm gọn một chỗ. Phần tính nằm ở `giac/danh_doi.py`,
`giac/bao_gia.py`, `giac/kiem_dinh.py`; ở đây chỉ đọc yêu cầu, gọi hàm và đóng gói câu trả lời.
"""
from __future__ import annotations

import dataclasses
import math
from http import HTTPStatus
from typing import Any, Callable, Mapping, Sequence

from giac import bao_gia, danh_doi
from giac.danh_doi import Gia, PhuongAn
from giac.doc_de import LoiDe, doc_de, gon, la_so
from giac.kiem_dinh import kiem_dinh
from giac.ty_le import TyLe

from . import app
from .app import KhoPhien, LoiYeuCau, PhienLamViec
from .viec_nen import KhoViec, ViecNen

GIAY_NHANH = 0.5   # trần cho một lần chọn kế hoạch khi người dùng đang chờ
GIAY_BANG = 0.15   # như trên, cho từng ô của bảng báo giá

GIA_TOI_DA = 1e9


# --- Đọc yêu cầu ---

def _phien(payload: Mapping[str, Any], kho_phien: KhoPhien) -> PhienLamViec:
    """Phiên của một kế hoạch cả đơn từ file đề."""
    phien = kho_phien.lay(str(payload.get("session_id") or ""))
    if phien is None:
        raise LoiYeuCau("Không tìm thấy phiên làm việc (có thể đã hết hạn). Hãy bấm Chạy chia đơn lại.", HTTPStatus.NOT_FOUND)
    if not phien.cac_phuong_an:
        raise LoiYeuCau("Phần này chỉ dùng cho kế hoạch cả đơn của file đề")
    return phien


def doc_gia(payload: Mapping[str, Any]) -> Gia:
    """Đơn giá người dùng đang đặt, thiếu thì lấy giá mẫu."""
    raw = payload.get("gia") or {}
    if not isinstance(raw, Mapping):
        raise LoiYeuCau("Trường 'gia' phải là bảng {vai_m, ban}")
    gia = {}
    for khoa, ten in (("vai_m", "Giá vải"), ("ban", "Chi phí mỗi bàn")):
        x = raw.get(khoa, getattr(Gia(), khoa))
        if not la_so(x) or not 0 <= x <= GIA_TOI_DA:
            raise LoiYeuCau(f"{ten} phải là số từ 0 đến 1 tỷ, nhận {gon(x)}")
        gia[khoa] = float(x)
    return Gia(**gia)


def _so_nguyen(payload: Mapping[str, Any], khoa: str) -> int | None:
    x = payload.get(khoa)
    if x is None:
        return None
    if not isinstance(x, int) or isinstance(x, bool) or not 1 <= x <= 100_000:
        raise LoiYeuCau(f"Trường '{khoa}' phải là số nguyên từ 1 trở lên, nhận {gon(x)}")
    return x


def dai_dung(phien: PhienLamViec) -> dict[TyLe, float]:
    """{tỷ lệ: mm} của các sơ đồ dùng được trong phiên: có hình, vừa bàn và qua bộ kiểm. Lấy bố cục gốc, chưa chỉnh tay."""
    with phien.lock:
        if phien.kho_dai is None:
            phien.kho_dai = app._dai_dung(phien.rap_cat, phien.cfg_chay, {**phien.da_giac, **phien.so_do_goc})
        return dict(phien.kho_dai)


def kho_nhanh(phien: PhienLamViec, dai_td: float | None = None) -> dict[TyLe, float]:
    """Kho cho các thao tác phải trả lời ngay (kéo giới hạn, đổi giá, báo giá): đơn nhiều cỡ thì chỉ giữ sơ đồ có triển vọng.

    Sơ đồ của các phương án đang bày luôn được giữ. `dai_td`: chỉ lấy sơ đồ dài tới chừng đó (mm). Kho rút gọn mà không ghép
    nổi đơn thì dùng kho đủ, nên gọi qua `_giai_nhanh`.
    """
    dai = {r: d for r, d in dai_dung(phien).items() if dai_td is None or d <= dai_td}
    return danh_doi.rut_gon(dai, phien.cfg_chay, {r for p in phien.cac_phuong_an for r in p.ke_hoach})


def _giai_nhanh(phien: PhienLamViec, giai: Callable[[dict[TyLe, float]], Any], dai_td: float | None = None) -> Any:
    """`giai(kho)` trên kho rút gọn; không ra gì thì thử lại trên kho đủ."""
    gon_lai = kho_nhanh(phien, dai_td)
    if ra := giai(gon_lai):
        return ra
    du = {r: d for r, d in dai_dung(phien).items() if dai_td is None or d <= dai_td}
    return giai(du) if len(du) > len(gon_lai) else ra


# --- Xem máy tối ưu trực tiếp ---

def _tin(phien_cfg: Any, rap: Any, t: Mapping[str, Any]) -> dict[str, Any]:
    """Một bản tin gọn cho trang: vừa giác sơ đồ nào, ngắn thêm bao nhiêu, kế hoạch tốt nhất đang có ra sao."""
    p: PhuongAn | None = t["tot"]
    tin = {"giay": round(t["giay"], 2), "pha": t["pha"], "phan_tram": round(t["phan_tram"], 1),
           "ty_le": dict(zip(phien_cfg.sizes, t["ty_le"])), "hop_le": math.isfinite(t["dai"])}
    if tin["hop_le"]:
        tin["dai_m"], tin["hieu_suat_pct"] = round(t["dai"] / 1000, 4), round(100 * t["hieu_suat"], 2)
        # Lượt trước không xếp vừa (dài vô hạn) thì coi như mới giác lần đầu
        truoc = t["truoc"] if t["truoc"] is not None and math.isfinite(t["truoc"]) else None
        tin["ngan_them_mm"] = None if truoc is None else round(max(0.0, truoc - t["dai"]), 1)
    if p is not None:
        chi_tiet = sum(lop * app.dien_tich(rap, r, phien_cfg) for r, (lop, _) in p.ke_hoach.items())
        tin["tot"] = {"vai_m": round(p.vai_mm / 1000, 4), "so_ban": p.so_ban, "so_so_do": len(p.ke_hoach),
                      "hieu_suat_pct": round(100 * chi_tiet / (p.vai_mm * phien_cfg.kho_vai), 2)}
    return tin


def chay_nen(payload: Mapping[str, Any], kho_phien: KhoPhien, kho_viec: KhoViec) -> dict[str, Any]:
    """`POST /api/chay`: như `/api/plan` nhưng trả mã việc ngay, kết quả lấy dần bằng `GET /api/chay/<mã>`."""
    if payload.get("de") is None or payload.get("ty_le") is not None:
        raise LoiYeuCau("Xem trực tiếp chỉ dùng cho kế hoạch cả đơn của file đề")
    app._doc_dau_vao(payload)  # sai đầu vào thì báo ngay, khỏi tạo việc

    def lam(viec: ViecNen) -> dict[str, Any]:
        hinh_cu: list[Any] = [None]

        def bao(t: dict[str, Any] | None, cfg: Any, rap: Any) -> None:
            if t is None:
                viec.bao({"pha": "chot"})
                if viec.bi_bo():
                    raise LoiYeuCau("Lượt này đã bị thay bằng lượt mới hoặc trang đã đóng", HTTPStatus.CONFLICT)
                return
            # Hình đang chiếu: sơ đồ ngốn nhiều vải nhất của kế hoạch tốt nhất, chưa đủ đơn thì là sơ đồ vừa giác
            p, r, hinh = t["tot"], t["ty_le"], None
            if p is not None:
                r = max(p.ke_hoach, key=lambda x: p.ke_hoach[x][0] * t["kho"][x].dai)
            sd = t["kho"].get(r)
            if sd is not None and sd.vi_tri and sd is not hinh_cu[0]:
                hinh_cu[0], hinh = sd, app.hinh_xem_nhanh(rap, sd, cfg)
            viec.bao(_tin(cfg, rap, t), hinh)

        phien, *_ = kq = app._xu_ly_chay_ke_hoach(payload, bao=bao, dung=viec.phai_dung)
        kho_phien.luu(phien)
        return app.tra_loi_ke_hoach(payload, *kq)

    def doc_loi(exc: Exception) -> tuple[int, str]:
        return (int(exc.status), exc.thong_bao) if isinstance(exc, LoiYeuCau) else (500, f"Lỗi xử lý máy chủ: {exc}")

    thay = payload.get("thay")
    return {"ma": kho_viec.chay(lam, doc_loi, thay if isinstance(thay, str) else None).ma}


# --- Phương án và đánh đổi ---

def _goi_phuong_an(phien: PhienLamViec, p: PhuongAn, gia: Gia) -> dict[str, Any]:
    return {**app.so_lieu_phuong_an(phien, p), "tien": round(p.tien(gia)),
            "ke_hoach": [[list(r), lop, ban] for r, (lop, ban) in p.ke_hoach.items()]}


def dat_gia(payload: Mapping[str, Any], kho_phien: KhoPhien) -> dict[str, Any]:
    """`POST /api/phuong-an-gia`: đổi giá vải, chi phí bàn thì bản rẻ nhất có thể khác; chọn lại các phương án."""
    phien, gia = _phien(payload, kho_phien), doc_gia(payload)
    # Danh sách phương án luôn là của đơn gốc trong đề, kể cả khi phiên này mở từ một bản đã chỉnh đơn
    cfg = dataclasses.replace(phien.cfg_chay, don_hang=phien.thong_tin_de["don_goc"])
    moi = _giai_nhanh(phien, lambda kho: app.chon_phuong_an(phien.rap_cat, cfg, phien.da_giac, gia, dai=kho, giac_them=False,
                                                            giay=GIAY_NHANH)) or phien.cac_phuong_an
    with phien.lock:
        # Bản của mức giá trước vẫn mở được: người dùng có thể bấm vào thẻ ngay trước khi danh sách mới về tới trang
        phien.phuong_an_cu = {**phien.phuong_an_cu, **{app.khoa_ke_hoach(p.ke_hoach): p.ke_hoach for p in phien.cac_phuong_an}}
        phien.cac_phuong_an, phien.gia = moi, gia
        return {"session_id": phien.session_id, "phuong_an": app._tom_tat_phuong_an(phien)}


def danh_doi_nhanh(payload: Mapping[str, Any], kho_phien: KhoPhien) -> dict[str, Any]:
    """`POST /api/danh-doi`: ít vải nhất dưới ba giới hạn đang kéo (số bàn, số lớp, chiều dài bàn), kèm đường đánh đổi."""
    phien, gia = _phien(payload, kho_phien), doc_gia(payload)
    cfg, dai_td = phien.cfg_chay, payload.get("dai_mm")
    if dai_td is not None and not (la_so(dai_td) and dai_td > 0):
        raise LoiYeuCau(f"Trường 'dai_mm' phải là số dương, nhận {gon(dai_td)}")
    dai, kem, ban = dai_dung(phien), {"lop": _so_nguyen(payload, "lop"), "giay": GIAY_NHANH}, _so_nguyen(payload, "ban")
    # Kéo ít lớp lại thì cần nhiều bàn hơn hẳn, nên bản ít bàn và đường đánh đổi không giữ trần số bàn của kế hoạch chính
    vua, rong = (dataclasses.replace(cfg, ban_toi_da=n) for n in (max(cfg.ban_toi_da, ban or 0), app.BAN_DE_TOI_DA))
    kh = _giai_nhanh(phien, lambda kho: danh_doi.giai(kho, vua, "vai", ban=ban, **kem), dai_td)
    it_ban = _giai_nhanh(phien, lambda kho: danh_doi.giai(kho, rong, "ban", **kem), dai_td)
    ra: dict[str, Any] = {
        "phuong_an": kh and _goi_phuong_an(phien, danh_doi.tom_tat(kh, dai), gia),
        "it_ban_nhat": it_ban and sum(b for _, b in it_ban.values()),
    }
    if payload.get("kem_duong") is True:
        ra["duong"] = [_goi_phuong_an(phien, p, gia) for p in _giai_nhanh(phien, lambda kho: danh_doi.duong(kho, rong, **kem), dai_td)]
        ra["khoang"] = {"lop": [1, cfg.lop_toi_da], "dai_mm": [math.ceil(min(dai.values())), math.ceil(max(dai.values()))]}
    return ra


def _doc_ke_hoach(payload: Mapping[str, Any], phien: PhienLamViec) -> dict[TyLe, tuple[int, int]]:
    raw, dai, kh = payload.get("ke_hoach"), dai_dung(phien), {}
    if not isinstance(raw, list) or not raw or len(raw) > 200:
        raise LoiYeuCau("Trường 'ke_hoach' phải là danh sách [tỷ lệ, số lớp, số bàn]")
    for dong in raw:
        if not (isinstance(dong, list) and len(dong) == 3 and isinstance(dong[0], list)):
            raise LoiYeuCau("Mỗi dòng của 'ke_hoach' phải gồm [tỷ lệ, số lớp, số bàn]")
        r, lop, ban = tuple(dong[0]), dong[1], dong[2]
        if r not in dai or not all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in (lop, ban)) or ban > lop:
            raise LoiYeuCau(f"Phiên này không có sơ đồ {dong!r}")
        if -(-lop // ban) > phien.cfg_chay.lop_toi_da:
            raise LoiYeuCau(f"Sơ đồ {list(r)} trải {-(-lop // ban)} lớp một bàn, quá giới hạn {phien.cfg_chay.lop_toi_da}")
        kh[r] = (lop, ban)
    return kh


def mo_ke_hoach(payload: Mapping[str, Any], kho_phien: KhoPhien) -> dict[str, Any]:
    """`POST /api/mo-ke-hoach`: mở một kế hoạch ghép từ các sơ đồ của phiên (từ thanh kéo hoặc gợi ý báo giá).

    Số lượng từng cỡ suy từ chính kế hoạch. Khác đơn khách đặt thì phiên mới mang đơn đã chỉnh, `don_da_chinh` là True.
    """
    phien = _phien(payload, kho_phien)
    kh = _doc_ke_hoach(payload, phien)
    don = {s: sum(r[k] * lop for r, (lop, _) in kh.items()) for k, s in enumerate(phien.cfg_chay.sizes)}
    if not all(don.values()):
        raise LoiYeuCau("Kế hoạch này không cắt đủ các cỡ của đơn")
    ra = app.mo_phien_moi(phien, dict(sorted(kh.items(), key=lambda m: -m[1][0] * phien.da_giac[m[0]].dai)), don, kho_phien)
    return {**ra, "phuong_an": app.so_lieu_phuong_an(phien, danh_doi.tom_tat(kh, dai_dung(phien))), "don": don,
            "don_da_chinh": don != phien.thong_tin_de["don_goc"]}


# --- Báo giá ---

def lap_bao_gia(payload: Mapping[str, Any], kho_phien: KhoPhien) -> dict[str, Any]:
    """`POST /api/bao-gia`: bảng mét vải và số bàn khi chỉnh đơn vài cái và khi khách đặt nhiều lên, chưa có giá."""
    phien = _phien(payload, kho_phien)
    dai, cfg = dai_dung(phien), phien.cfg_chay
    dung_don = _giai_nhanh(phien, lambda kho: bao_gia.dung_don(kho, cfg, GIAY_NHANH, phien.cac_phuong_an))
    if not dung_don:
        raise LoiYeuCau("Chưa có kế hoạch cắt đủ đơn để báo giá", HTTPStatus.UNPROCESSABLE_ENTITY)
    it_vai = min(dung_don, key=lambda c: c.vai_mm).ke_hoach
    hieu_suat = app.so_lieu_phuong_an(phien, danh_doi.tom_tat(it_vai, dai))["hieu_suat_pct"] / 100
    # Bảng có vài chục mức, mỗi mức giải nhiều lần, nên kho còn gọn hơn nữa
    gon_hon = danh_doi.rut_gon(dai, cfg, {r for c in dung_don for r in c.ke_hoach}, 35)
    tong = sum(cfg.don_hang.values())
    them = min(12, max(4, round(tong * 0.1)))
    chuan = bao_gia.vai_chuan(phien.rap_cat, cfg, hieu_suat)
    return {
        "don": cfg.don_hang, "tong": tong, "so_so_do": len(dai_dung(phien)),
        "vai_chuan_m": {s: round(v / 1000, 6) for s, v in chuan.items()},
        "bang": [bao_gia.dong_goi(c) for c in bao_gia.bang(phien.rap_cat, gon_hon, cfg, hieu_suat, them, min(4, max(1, tong // 20)),
                                                           GIAY_BANG, dung_don)],
        "so_luong": [{"tong": n, "cach": [bao_gia.dong_goi(c) for c in ds]}
                     for n, ds in bao_gia.theo_so_luong(phien.rap_cat, gon_hon, cfg, hieu_suat, giay=GIAY_NHANH, goc=dung_don)],
    }


# --- Kiểm định ---

def lap_kiem_dinh(payload: Mapping[str, Any], _kho_phien: KhoPhien) -> dict[str, Any]:
    """`POST /api/kiem-dinh`: chấm file kết quả bất kỳ cho file đề, không cần phiên và không quan tâm phần mềm nào tạo ra."""
    if payload.get("de") is None or payload.get("kq") is None:
        raise LoiYeuCau("Cần cả file đề ('de') và file kết quả ('kq')")
    gioi_han = app._doc_gioi_han_de(payload)
    try:
        return kiem_dinh(doc_de(payload["de"]), payload["kq"], str(payload.get("huong", "moi_bo")), **gioi_han,
                         tim_cap_sat=payload.get("tim_cap_sat") is True)
    except LoiDe as exc:
        raise LoiYeuCau(str(exc)) from exc


POST: dict[str, Callable[[Mapping[str, Any], KhoPhien], dict[str, Any]]] = {
    "/api/phuong-an-gia": dat_gia,
    "/api/danh-doi": danh_doi_nhanh,
    "/api/mo-ke-hoach": mo_ke_hoach,
    "/api/bao-gia": lap_bao_gia,
    "/api/kiem-dinh": lap_kiem_dinh,
}
