"""Phần web của vòng chung kết: xem máy chạy trực tiếp, đánh đổi, báo giá, kiểm định; cả máy chủ lẫn giao diện.

Chạy (trong `giac_so_do/`):
    .venv/bin/python -m unittest tests.test_chung_ket_web -v
"""
from __future__ import annotations

import copy
import http.client
import itertools
import json
import os
import random
import re
import subprocess
import threading
import time
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

from giac import danh_doi, xuat
from giac.cau_hinh import NEST, NEST_NFP, CauHinh
from tests.test_doc_de import de_mau
from tests.test_wave3_web import JSC, STATIC, _CayId
from web import app, chung_ket, viec_nen
from web.app import tao_server

NEN = {"giay_moi_so_do": 0.5, "so_lan_giac": 6}


class ViecNen(unittest.TestCase):
    def cho(self, viec: viec_nen.ViecNen, giay: float = 5.0) -> dict[str, Any]:
        han = time.monotonic() + giay
        while not (kq := viec.xem())["xong"]:
            self.assertLess(time.monotonic(), han, "việc chạy mãi không xong")
            time.sleep(0.01)
        return kq

    def test_tin_hinh_va_ket_qua(self) -> None:
        """Tin lấy tiếp từ chỗ đã đọc, hình chỉ gửi khi mới hơn, kết quả chỉ có khi xong."""
        di_tiep = threading.Event()

        def lam(viec: viec_nen.ViecNen) -> str:
            viec.bao({"n": 1}, "hình 1")
            viec.bao({"n": 2})
            viec.bao({"n": 3}, "hình 2")
            di_tiep.wait(5)
            return "kq"

        viec = viec_nen.KhoViec().chay(lam, lambda e: (500, str(e)))
        while viec.xem()["so_tin"] < 3:
            time.sleep(0.01)
        kq = viec.xem(1, 1)
        self.assertEqual((kq["tin"], kq["so_hinh"], kq["hinh"], kq["xong"]), ([{"n": 2}, {"n": 3}], 2, "hình 2", False))
        self.assertNotIn("hinh", viec.xem(3, 2))
        self.assertNotIn("ket_qua", viec.xem())
        di_tiep.set()
        self.assertEqual(self.cho(viec)["ket_qua"], "kq")

    def test_loi_nao_cung_toi_trang(self) -> None:
        kq = self.cho(viec_nen.KhoViec().chay(lambda v: 1 / 0, lambda e: (422, type(e).__name__)))
        self.assertEqual((kq["loi"], kq["ma_loi"]), ("ZeroDivisionError", 422))

    def test_dung_khi_bi_thay_het_cho_hoac_khong_ai_hoi(self) -> None:
        """Chạy lượt mới thì lượt cũ của cùng trang dừng; đầy kho thì việc cũ nhất dừng; đóng tab lâu thì tự dừng."""
        def lam(viec: viec_nen.ViecNen) -> None:
            while not viec.phai_dung():
                time.sleep(0.005)
        kho, loi = viec_nen.KhoViec(2), lambda e: (500, "")
        a = kho.chay(lam, loi)
        b = kho.chay(lam, loi, thay=a.ma)
        self.assertTrue(self.cho(a)["dang_dung"])
        c = kho.chay(lam, loi)                       # kho chỉ giữ hai việc nên a bị bỏ, b và c còn chạy
        self.assertIsNone(kho.lay(a.ma))
        self.assertFalse(b.xem()["xong"])
        kho.chay(lam, loi).dung()
        self.assertTrue(self.cho(b)["dang_dung"])
        with mock.patch.object(viec_nen, "GIAY_IM_LANG", 0.05):
            time.sleep(0.2)
            self.assertFalse(c.bi_bo())                # chỉ dừng; trang hỏi lại sau khi máy ngủ dậy thì vẫn có kết quả
            self.assertTrue(c.xem()["xong"])

    def test_day_kho_thi_bo_viec_da_xong_truoc(self) -> None:
        """Người khác chạy nhiều lượt ngắn không được làm dừng lượt dài đang chạy."""
        kho, loi, mo = viec_nen.KhoViec(3), lambda e: (500, ""), threading.Event()
        dai = kho.chay(lambda v: mo.wait(5), loi)
        for _ in range(6):
            self.cho(kho.chay(lambda v: 1, loi))
        self.assertIs(kho.lay(dai.ma), dai)
        self.assertFalse(dai.phai_dung())
        mo.set()

    def test_bam_dung_khac_bi_bo(self) -> None:
        """Bấm "Đủ rồi" thì vẫn cần kết quả; bị thay hoặc đóng trang thì không, khỏi ghép phương án cho không ai xem."""
        a, b = viec_nen.ViecNen("a"), viec_nen.ViecNen("b")
        a.dung()
        b.bo()
        self.assertEqual([(v.phai_dung(), v.bi_bo()) for v in (a, b)], [(True, False), (True, True)])


@unittest.skipUnless(NEST.exists() and NEST_NFP.exists(), "chưa biên dịch lõi")
class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.srv = tao_server("127.0.0.1", 0)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.de = de_mau()
        ma, cls.kq = cls.goi("/api/plan", {"de": cls.de, "ten_file": "mau.json", **NEN})
        assert ma == 200, cls.kq

    @classmethod
    def tearDownClass(cls) -> None:
        cls.srv.shutdown()
        cls.srv.server_close()

    @classmethod
    def goi(cls, duong: str, du_lieu: Any = None) -> tuple[int, dict[str, Any]]:
        kn = http.client.HTTPConnection("127.0.0.1", cls.srv.server_address[1], timeout=60)
        try:
            if du_lieu is None:
                kn.request("GET", duong)
            else:
                kn.request("POST", duong, json.dumps(du_lieu), {"Content-Type": "application/json"})
            r = kn.getresponse()
            return r.status, json.loads(r.read())
        finally:
            kn.close()

    def ok(self, duong: str, du_lieu: Any = None) -> dict[str, Any]:
        ma, kq = self.goi(duong, du_lieu)
        self.assertEqual(ma, 200, kq)
        return kq

    def theo_doi(self, ma: str, dung_khi: Any = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Hỏi tin như trang web; `dung_khi(tin)` đúng thì bấm dừng một lần."""
        tin: list[dict[str, Any]] = []
        for _ in range(600):
            r = self.ok(f"/api/chay/{ma}?tu={len(tin)}&hinh=0")
            tin += r["tin"]
            if dung_khi and dung_khi(tin):
                self.ok(f"/api/chay/{ma}/dung", {})
                dung_khi = None
            if r["xong"]:
                return tin, r
            time.sleep(0.05)
        self.fail("việc chạy mãi không xong")

    def test_chay_truc_tiep(self) -> None:
        """Tin tới dần, bản tốt nhất không tệ đi, kết quả cuối giống /api/plan và khớp tin cuối."""
        ma = self.ok("/api/chay", {"de": self.de, "ten_file": "mau.json", **NEN})["ma"]
        tin, r = self.theo_doi(ma)
        self.assertEqual(r["ket_qua"].keys(), self.kq.keys())
        self.assertTrue(r["ket_qua"]["erp"]["hop_le"])
        self.assertEqual(tin[-1], {"pha": "chot"})
        vai = [t["tot"]["vai_m"] for t in tin if t.get("tot")]
        self.assertEqual(vai, sorted(vai, reverse=True))
        self.assertAlmostEqual(vai[-1], r["ket_qua"]["erp"]["tong_vai_m"], places=2)
        self.assertEqual(sum(len(m) > 1 for m in r["hinh"]["manh"]), len(r["hinh"]["manh"]))
        for t in tin[:-1]:
            self.assertEqual(set(t["ty_le"]), {"S", "M"})
        # Phiên lưu lại dùng được cho mọi khu khác
        self.assertEqual(self.goi("/api/danh-doi", {"session_id": r["ket_qua"]["session_id"]})[0], 200)

    def test_bam_dung(self) -> None:
        """Bấm dừng ngay khi đủ đơn: trả kế hoạch hợp lệ, xong sớm hơn hẳn giờ đã đặt."""
        dau = time.monotonic()
        ma = self.ok("/api/chay", {"de": self.de, "giay_moi_so_do": 1, "so_lan_giac": 60})["ma"]
        _, r = self.theo_doi(ma, lambda tin: any(t.get("tot") for t in tin))
        self.assertLess(time.monotonic() - dau, 20)
        self.assertTrue(r["ket_qua"]["erp"]["hop_le"], r)
        self.assertGreaterEqual(len(r["ket_qua"]["phuong_an"]), 3)

    def test_dong_trang_thi_khong_luu_phien(self) -> None:
        """Trang báo đã đóng: dừng và không ghép phương án, không để lại phiên cho ai xem."""
        truoc = len(self.srv.kho_phien._du_lieu)
        ma = self.ok("/api/chay", {"de": self.de, "giay_moi_so_do": 1, "so_lan_giac": 60})["ma"]
        while not any(t.get("tot") for t in self.ok(f"/api/chay/{ma}")["tin"]):
            time.sleep(0.05)
        self.ok(f"/api/chay/{ma}/dung", {"bo": True})
        _, r = self.theo_doi(ma)
        self.assertEqual(r["ma_loi"], 409, r)
        self.assertEqual(len(self.srv.kho_phien._du_lieu), truoc)

    def test_loi_moi_hong_thi_ve_bo_toi_uu_dan(self) -> None:
        """Đủ giờ thì dùng bộ lập kế hoạch cả đơn; nó không trả gì thì bộ tối ưu dần làm từ đầu, người dùng không thấy lỗi."""
        for kho, co_san in (({}, False), (None, True)):
            goi, that = [], app.toi_uu_dan

            def gia(rap, cfg, *a, **kw):
                goi.append(kw.get("kho_san"))
                return that(rap, cfg, *a, **kw)

            nguon = mock.patch.object(app, "giac_ca_don", return_value=kho) if kho is not None else mock.patch.object(app, "MAX_SESSIONS", app.MAX_SESSIONS)
            with self.subTest(co_san=co_san), nguon, mock.patch.object(app, "toi_uu_dan", gia):
                kq = self.ok("/api/plan", {"de": self.de, "giay_moi_so_do": 1, "so_lan_giac": 10})
            self.assertTrue(kq["erp"]["hop_le"], kq["erp"]["loi"])
            self.assertEqual([bool(k) for k in goi], [co_san])
            self.assertGreaterEqual(len(kq["phuong_an"]), 3)

    def test_gioi_han_chat_van_du_ba_phuong_an(self) -> None:
        """Mỗi sơ đồ một bộ, hoặc trải rất ít lớp: vẫn đủ ba bản khác nhau, bản nào mở ra cũng hợp lệ và trong giới hạn."""
        for gioi_han in ({"ao_toi_da": 1}, {"ao_toi_da": 1, "lop_toi_da": 5}, {"lop_toi_da": 1}, {"ao_toi_da": 2, "lop_toi_da": 3}):
            with self.subTest(gioi_han=gioi_han):
                kq = self.ok("/api/plan", {"de": self.de, **NEN, **gioi_han})
                ds = kq["phuong_an"]
                if gioi_han != {"lop_toi_da": 1}:
                    self.assertGreaterEqual(len(ds), 3)
                self.assertEqual(len({(p["so_ban"], p["lop_nhat"], p["khoa"]) for p in ds}), len(ds))
                for p in ds:
                    mo = self.ok("/api/phuong-an", {"session_id": kq["session_id"], "khoa": p["khoa"]})
                    self.assertTrue(mo["erp"]["hop_le"], mo["erp"]["loi"])
                    self.assertLessEqual(p["lop_nhat"], gioi_han.get("lop_toi_da", 99))
                    self.assertTrue(all(sum(sd["ty_le"].values()) <= gioi_han.get("ao_toi_da", 99) for sd in mo["so_do"]))

    def test_so_khong_lo(self) -> None:
        """Số dài hàng trăm chữ số là đầu vào sai, phải báo 400 với câu lỗi ngắn chứ không phải lỗi máy chủ."""
        to, sid = 10**400, self.kq["session_id"]
        for duong, goi in (("/api/plan", {"de": self.de, "lop_toi_da": to}), ("/api/plan", {"de": {**self.de, "W": to}}),
                           ("/api/de", {"de": {**self.de, "order": {"S": to}}}), ("/api/plan", {"de": self.de, "khe": to}),
                           ("/api/danh-doi", {"session_id": sid, "gia": {"vai_m": to}}), ("/api/danh-doi", {"session_id": sid, "dai_mm": to})):
            with self.subTest(duong=duong, khoa=list(goi)[-1]):
                ma, kq = self.goi(duong, goi)
                self.assertEqual(ma, 400, str(kq)[:200])
                self.assertLess(len(kq["loi"]), 200)

    def test_chay_sai_thi_bao_ngay(self) -> None:
        for goi, ma in (({}, 400), ({"de": self.de, "ty_le": {"S": 1}}, 400), ({"de": {**self.de, "W": 0}}, 400), ({"de": self.de, "lop_toi_da": 0}, 400)):
            with self.subTest(goi=list(goi)):
                self.assertEqual(self.goi("/api/chay", goi)[0], ma)
        self.assertEqual(self.goi("/api/chay/khong-co")[0], 404)
        self.assertEqual(self.goi("/api/chay/khong-co/dung", {})[0], 404)

    def mo(self, sid: str, ke_hoach: Any) -> dict[str, Any]:
        """Mở một kế hoạch rồi soi lại từng con số từ hình thật."""
        mo = self.ok("/api/mo-ke-hoach", {"session_id": sid, "ke_hoach": ke_hoach})
        self.assertTrue(mo["erp"]["hop_le"], mo["erp"]["loi"])
        cat: Counter[str] = Counter()
        for sd in mo["so_do"]:
            self.assertTrue(sd["hop_le"], sd["loi"])
            cat.update({co: n * sd["lop"] for co, n in sd["ty_le"].items()})
        self.assertEqual(+cat, Counter(mo["don"]))
        self.assertAlmostEqual(mo["phuong_an"]["tong_vai_m"], sum(sd["dai_mm"] * sd["lop"] for sd in mo["so_do"]) / 1000, places=3)
        return mo

    def test_danh_doi(self) -> None:
        """Mỗi mốc trên đường đánh đổi mở ra được đúng số vải, số bàn; kéo giới hạn thì kết quả nằm trong giới hạn."""
        sid, gia = self.kq["session_id"], {"vai_m": 50_000, "ban": 100_000}
        kq = self.ok("/api/danh-doi", {"session_id": sid, "gia": gia, "kem_duong": True})
        duong = kq["duong"]
        self.assertEqual(kq["it_ban_nhat"], duong[0]["so_ban"])
        for p, q in itertools.pairwise(duong):
            self.assertLess(p["so_ban"], q["so_ban"])
            self.assertGreater(p["tong_vai_m"], q["tong_vai_m"])
        for p in duong:
            self.assertAlmostEqual(p["tien"], p["tong_vai_m"] * 50_000 + p["so_ban"] * 100_000, delta=10)
            mo = self.mo(sid, p["ke_hoach"])
            self.assertFalse(mo["don_da_chinh"])
            self.assertEqual({k: mo["phuong_an"][k] for k in ("khoa", "so_ban", "tong_vai_m")}, {k: p[k] for k in ("khoa", "so_ban", "tong_vai_m")})
        lop = max(1, duong[-1]["lop_nhat"] - 1)
        p = self.ok("/api/danh-doi", {"session_id": sid, "lop": lop, "ban": 40})["phuong_an"]
        self.assertLessEqual(p["lop_nhat"], lop)
        khong = self.ok("/api/danh-doi", {"session_id": sid, "dai_mm": 10, "kem_duong": True})
        self.assertEqual((khong["phuong_an"], khong["it_ban_nhat"], khong["duong"]), (None, None, []))
        for sai in ({"gia": {"vai_m": -1}}, {"gia": {"ban": "x"}}, {"gia": 5}, {"ban": 0}, {"lop": 1.5}, {"dai_mm": 0}, {"dai_mm": True}):
            with self.subTest(sai=sai):
                self.assertEqual(self.goi("/api/danh-doi", {"session_id": sid, **sai})[0], 400)

    def test_doi_gia(self) -> None:
        """Bàn thật đắt thì bản rẻ nhất là bản ít bàn nhất; bàn miễn phí thì là bản ít vải nhất. Bản đầu không đổi."""
        sid = self.ok("/api/plan", {"de": self.de, **NEN})["session_id"]
        for ban, cung in ((10**8, "ban"), (0, "vai")):
            ds = self.ok("/api/phuong-an-gia", {"session_id": sid, "gia": {"vai_m": 60_000, "ban": ban}})["phuong_an"]
            self.assertEqual(ds[0]["nhan"][0], "vai")
            self.assertIn(cung, next(p for p in ds if "tien" in p["nhan"])["nhan"])
            for i, p in enumerate(ds):               # mở bằng số thứ tự hay bằng khóa đều ra đúng bản
                for cach in ({"so": i}, {"khoa": p["khoa"], "so": 99}):
                    mo = self.ok("/api/phuong-an", {"session_id": sid, **cach})
                    self.assertEqual((len(mo["so_do"]), mo["erp"]["so_ban"]), (p["so_so_do"], p["so_ban"]))

    def test_mo_bang_khoa_sau_khi_doi_gia(self) -> None:
        """Bấm thẻ đúng lúc danh sách mới chưa về tới trang: khóa của danh sách trước vẫn mở đúng bản đó."""
        dau = self.ok("/api/plan", {"de": self.de, **NEN})
        sid = dau["session_id"]
        for ban in (10**8, 0, 500_000):
            self.ok("/api/phuong-an-gia", {"session_id": sid, "gia": {"vai_m": 60_000, "ban": ban}})
            for p in dau["phuong_an"]:
                mo = self.ok("/api/phuong-an", {"session_id": sid, "khoa": p["khoa"]})
                self.assertAlmostEqual(mo["erp"]["tong_vai_m"], p["tong_vai_m"], places=2)
        for sai in ({"khoa": "9,9x1/1"}, {"khoa": ""}, {"so": 99}, {"so": True}, {}):
            self.assertEqual(self.goi("/api/phuong-an", {"session_id": sid, **sai})[0], 404, sai)

    def test_mo_ke_hoach_bay_ba(self) -> None:
        """Trang gửi kế hoạch không có trong phiên thì từ chối, không tin số của trình duyệt."""
        sid = self.kq["session_id"]
        r, lop, ban = self.ok("/api/danh-doi", {"session_id": sid})["phuong_an"]["ke_hoach"][0]
        for sai in (None, [], "x", [[r, lop]], [[r, 0, 1]], [[r, lop, lop + 1]], [[[9, 9], 1, 1]], [[r, True, 1]], [[r, 10**6, 1]], [[r, lop, ban]] * 201):
            with self.subTest(sai=str(sai)[:40]):
                self.assertEqual(self.goi("/api/mo-ke-hoach", {"session_id": sid, "ke_hoach": sai})[0], 400)
        self.assertEqual(self.goi("/api/mo-ke-hoach", {"session_id": "khong-co", "ke_hoach": [[r, lop, ban]]})[0], 404)

    def test_bao_gia_den_file_nop(self) -> None:
        """Mỗi cách chỉnh đơn mở ra đúng đơn đó; bản khác đơn gốc không xuất được file nộp, bản đúng đơn thì được."""
        sid = self.kq["session_id"]
        kq = self.ok("/api/bao-gia", {"session_id": sid})
        self.assertEqual((kq["don"], kq["tong"]), ({"S": 12, "M": 7}, 19))
        muc = {(c["them"], c["bot"]) for c in kq["bang"]}
        self.assertIn((0, 0), muc)
        # Mức nào có, mức nào vắng: đối chiếu với số bàn ít nhất của mọi đơn (S, M), tính riêng từ kho sơ đồ của phiên
        phien = self.srv.kho_phien.lay(sid)
        lop, it_ban = phien.cfg_chay.lop_toi_da, {(0, 0): 0}
        for r in chung_ket.dai_dung(phien):
            for (a, b), ban in list(it_ban.items()):
                for x in range(1, 24):
                    o = (a + r[0] * x, b + r[1] * x)
                    if max(o) <= 23:
                        it_ban[o] = min(it_ban.get(o, 99), ban + -(-x // lop))
        ghep_duoc = {(max(s - 12, 0) + max(m - 7, 0), max(12 - s, 0) + max(7 - m, 0)) for (s, m), ban in it_ban.items()
                     if s and m and ban <= phien.cfg_chay.ban_toi_da}
        self.assertEqual(muc, {(t, g) for t, g in ghep_duoc if t <= 4 and g <= 1})
        khac = False
        for c in [next(c for c in kq["bang"] if (c["them"], c["bot"]) == m) for m in sorted(muc)[:6]]:
            with self.subTest(them=c["them"], bot=c["bot"]):
                mo = self.mo(sid, c["ke_hoach"])
                self.assertEqual(mo["don"], c["don"])
                self.assertEqual(sum(max(0, c["don"][co] - n) for co, n in kq["don"].items()), c["them"])
                self.assertEqual(mo["don_da_chinh"], c["don"] != kq["don"])
                self.assertAlmostEqual(mo["phuong_an"]["tong_vai_m"], c["vai_m"], places=3)
                vi_tri = [[{k: ct[k] for k in ("ma", "goc", "tx", "ty")} for ct in sd["chi_tiet"]] for sd in mo["so_do"]]
                ma, nop = self.goi("/api/export-de", {"session_id": mo["session_id"], "vi_tri": vi_tri})
                self.assertEqual(ma, 400 if mo["don_da_chinh"] else 200, nop)
                if mo["don_da_chinh"] and not khac:  # mở tiếp từ bản đã chỉnh: vẫn phải nhớ đơn gốc của đề
                    lai = self.mo(mo["session_id"], c["ke_hoach"])
                    self.assertTrue(lai["don_da_chinh"])
                    self.assertEqual(self.goi("/api/export-de", {"session_id": lai["session_id"], "vi_tri": vi_tri})[0], 400)
                    ve = self.ok("/api/phuong-an", {"session_id": mo["session_id"], "so": 0})
                    self.assertFalse(self.srv.kho_phien.lay(ve["session_id"]).thong_tin_de["don_chinh"])
                    self.ok("/api/phuong-an-gia", {"session_id": mo["session_id"], "gia": {"vai_m": 60_000, "ban": 10**7}})
                    ve = self.ok("/api/phuong-an", {"session_id": mo["session_id"], "so": 0})  # đổi giá xong vẫn là đơn gốc
                    self.assertTrue(ve["erp"]["hop_le"], ve["erp"]["loi"])
                khac |= mo["don_da_chinh"]
        self.assertTrue(khac)
        for ds in kq["so_luong"]:
            self.assertEqual({sum(c["don"].values()) for c in ds["cach"]}, {ds["tong"]})

    def test_can_phien_cua_ke_hoach_ca_don(self) -> None:
        mot = self.ok("/api/plan", {"de": self.de, "ty_le": {"S": 1}, **NEN})["session_id"]
        for duong in ("/api/danh-doi", "/api/bao-gia", "/api/phuong-an-gia", "/api/mo-ke-hoach"):
            with self.subTest(duong=duong):
                self.assertEqual(self.goi(duong, {"session_id": mot})[0], 400)
                self.assertEqual(self.goi(duong, {"session_id": "khong-co"})[0], 404)
                self.assertEqual(self.goi(duong, {})[0], 404)

    def test_kiem_dinh_file_minh_xuat_ra(self) -> None:
        """File nộp của chính phần mềm phải đạt; dời cặp sát nhau nhất 0,05 mm thì bắt được, đúng chỗ, đúng độ sâu."""
        vi_tri = [[{k: c[k] for k in ("ma", "goc", "tx", "ty")} for c in sd["chi_tiet"]] for sd in self.kq["so_do"]]
        nop = self.ok("/api/export-de", {"session_id": self.kq["session_id"], "vi_tri": vi_tri})
        kd = self.ok("/api/kiem-dinh", {"de": self.de, "kq": nop, "huong": "moi_bo", "tim_cap_sat": True})
        self.assertTrue(kd["dat"], kd["loi"])
        self.assertAlmostEqual(kd["chi_tieu"]["tong_vai_m"], self.kq["erp"]["tong_vai_m"], places=2)
        self.assertEqual(kd["chi_tieu"]["so_ban"], self.kq["erp"]["so_ban"])
        sat, so_do = kd["so_do"][0]["cap_sat"], kd["so_do"][0]
        hong = copy.deepcopy(nop)
        p = hong["placements"][so_do["chi_tiet"][sat["manh"]]["muc"]]
        p["vertices"] = [[x + sat["huong"][0] * (sat["khe"] + 0.05), y + sat["huong"][1] * (sat["khe"] + 0.05)] for x, y in p["vertices"]]
        kd = self.ok("/api/kiem-dinh", {"de": self.de, "kq": hong, "huong": "moi_bo"})
        chong = [x for x in kd["loi"] if x["dieu_kien"] == "khong_chong"]
        self.assertFalse(kd["dat"])
        gan = min(chong, key=lambda x: abs(x["diem"][0] - sat["diem"][0]) + abs(x["diem"][1] - sat["diem"][1]))
        self.assertEqual(sorted(gan["manh"]), sorted((sat["manh"], sat["sat"])))
        self.assertTrue(0.01 < gan["sau"] <= 0.051, gan)
        for sai in ({"de": self.de}, {"kq": nop}, {"de": self.de, "kq": []}, {"de": self.de, "kq": nop, "huong": "x"}, {"de": 5, "kq": nop}):
            with self.subTest(sai=list(sai)):
                self.assertEqual(self.goi("/api/kiem-dinh", sai)[0], 400)


class KhoNhanh(unittest.TestCase):
    """Đơn nhiều cỡ: các thao tác phải trả lời ngay dùng kho rút gọn, nhưng không vì thế mà mất kế hoạch."""

    @staticmethod
    def phien(dai: dict[tuple[int, ...], float], cfg: CauHinh, bay: tuple[Any, ...] = ()) -> Any:
        return SimpleNamespace(lock=threading.Lock(), kho_dai=dai, cfg_chay=cfg, cac_phuong_an=bay)

    def test_rut_gon_mat_so_do_can_thi_lay_kho_du(self) -> None:
        """Mỗi cỡ một cái, 66 sơ đồ khít đều hai bộ một cỡ: chỉ sơ đồ kém khít nhất cắt đúng đơn được."""
        doi = {tuple(2 * (k in (i, j)) for k in range(12)): 380.0 for i, j in itertools.combinations(range(12), 2)}
        cfg = CauHinh(don_hang={str(26 + i): 1 for i in range(12)}, lop_toi_da=10, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=9)
        ph = self.phien({**doi, (1,) * 12: 1200.0}, cfg)
        self.assertNotIn((1,) * 12, chung_ket.kho_nhanh(ph))
        giai = lambda kho: danh_doi.giai(kho, cfg, giay=0.5)  # noqa: E731
        self.assertEqual(chung_ket._giai_nhanh(ph, giai), {(1,) * 12: (1, 1)})
        self.assertIsNone(chung_ket._giai_nhanh(ph, giai, 400.0))

    def test_kho_rut_gon_cho_ket_qua_gan_nhu_kho_du(self) -> None:
        """8 cỡ, 200 sơ đồ: kho rút gọn giữ sơ đồ đang bày và cho kế hoạch tốn thêm không quá 1% vải."""
        rd = random.Random(3)
        cfg = CauHinh(don_hang={str(26 + i): rd.randint(20, 90) for i in range(8)}, lop_toi_da=60, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=30)
        dai = {tuple(int(i == k) for k in range(8)): 800.0 + 15 * i for i in range(8)}
        while len(dai) < 200:
            r = tuple(rd.choice((0, 0, 1, 1, 2)) for _ in range(8))
            if 1 < sum(r) <= 8:
                dai[r] = sum(n * (690 + 13 * i) for i, n in enumerate(r)) * rd.uniform(1.0, 1.08)
        du = danh_doi.tom_tat(danh_doi.giai(dai, cfg), dai)
        kem = max((r for r in dai if sum(r) > 1), key=lambda r: dai[r] / sum(r))
        bay = danh_doi.tom_tat({kem: (1, 1)}, dai)
        gon = chung_ket.kho_nhanh(self.phien(dai, cfg, (bay,)))
        self.assertLessEqual(len(gon), 60 + 8 + 1)
        self.assertIn(kem, gon)
        self.assertLessEqual(danh_doi.tom_tat(danh_doi.giai(gon, cfg), gon).vai_mm, 1.01 * du.vai_mm)


class GiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html, cls.app, cls.js, cls.css = ((STATIC / t).read_text(encoding="utf-8")
                                              for t in ("index.html", "app.js", "chung_ket.js", "chung_ket.css"))

    def test_rang_buoc_tinh(self) -> None:
        cay = _CayId(self.html)
        self.assertEqual(set(re.findall(r'\$\("([\w-]+)"\)', self.js)) - set(cay.id), set())
        for ma in ("bg-vai", "bg-ban", "dd-ban", "dd-lop", "dd-dai"):      # id ghép từ tên ô
            self.assertTrue(any(f"{ma}{duoi}" in cay.id for duoi in ("-keo", "-so")), ma)
        cong = re.search(r"window\.GiacSoDo = \{(.*?)\};", self.app, re.S).group(1)
        self.assertEqual(set(re.findall(r"\bG\.(\w+)", self.js)) - set(re.findall(r"\w+", cong)), set())
        for chu in (self.js, self.css):
            self.assertEqual(re.findall(r"https?://(?!www\.w3\.org)", chu), [])
        self.assertEqual(self.css.count("{"), self.css.count("}"))
        # Nút dựng bằng JS cũng phải có ghi chú khi di chuột vào
        self.assertEqual([n for n in re.findall(r"<button[^`]*?>", self.js) if "data-chu-thich" not in n and "+" not in n], [])

    def test_mau_tung_co_nhu_ban_xuat(self) -> None:
        """Màu một cỡ trên trang phải là màu của nó trong file xuất, và không màu nào lặp."""
        mau = re.findall(r"#[0-9a-f]{6}", re.search(r"const PALETTE = \[(.*?)\];", self.app, re.S).group(1))
        self.assertEqual(tuple(mau), xuat.MAU)
        self.assertEqual(len(set(mau)), len(mau))

    def test_nut_hoan_tac_va_zoom_o_goc_trai_hang_cua_hinh(self) -> None:
        """Hoàn tác, phiên bản, làm lại, % zoom nằm bên trái; vừa khung, toàn màn hình bên phải; cùng một hàng."""
        hang = self.html[self.html.index('class="bao-noi-hang"'):]
        cho = [hang.index(f'id="{ma}"') for ma in ("btn-undo", "lich-su-nhan", "btn-redo", "btn-zoom-out", "zoom-label", "btn-zoom-in",
                                                    "btn-zoom-fit", "btn-fullscreen")]
        self.assertEqual(cho, sorted(cho))
        self.assertTrue(hang.index("nut-goc-trai") < cho[0] < cho[5] < hang.index("nut-goc-phai") < cho[6])
        # Khung hẹp chỉ còn biểu tượng nhưng trình đọc màn hình vẫn phải đọc được tên nút
        css = (STATIC / "style.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"\.nut-goc[^{}]*span\s*\{[^}]*display:\s*none")

    @unittest.skipUnless(os.path.exists(JSC), "không có JavaScriptCore")
    def test_thu_tu_va_nhan_co(self) -> None:
        """JS tự đưa khóa số lên đầu và xếp lại, nên thứ tự cỡ phải theo danh sách máy chủ; cỡ số có dấu × cho khỏi lẫn."""
        ham = "\n".join(re.search(rf"  function {ten}\(.*?\n  }}\n", self.app, re.S).group(0) for ten in ("theoCo", "chuTyLe"))
        ra = subprocess.run([JSC, "-e", ham + """
        const state = { sizes: [], thuTuCo: ["S", "M", "XL"] };
        const kq = [chuTyLe({ XL: 1, M: 0, S: 2 })];
        state.sizes = ["7.5", "8", "28", "S"];
        kq.push(theoCo({ S: 1, 28: 2, 8: 3, "7.5": 4 }).map(([co]) => co), chuTyLe({ 28: 2, 8: 1 }), theoCo(null));
        state.sizes = ["To", "30", "28"];  // kết quả của đề trước vẫn đang mở khi nhập đề mới
        kq.push(chuTyLe({ 28: 2, 30: 1 }, ["28", "30"]), chuTyLe({ 28: 2, 30: 1 }));
        print(JSON.stringify(kq));
        """], capture_output=True, text=True, timeout=30)
        self.assertEqual(ra.returncode, 0, ra.stdout + ra.stderr)
        self.assertEqual(json.loads(ra.stdout), ["2S 1XL", ["7.5", "8", "28", "S"], "1×8 2×28", [], "2×28 1×30", "1×30 2×28"])

    @unittest.skipUnless(os.path.exists(JSC), "không có JavaScriptCore")
    def test_phep_tinh_bao_gia(self) -> None:
        """Phép tính trên trang so với cách tính viết riêng bằng Python, trên bảng có đủ kiểu bẫy."""
        co = {"S": 1.0, "M": 1.2}
        c = lambda s, m, vai, ban: {"don": {"S": s, "M": m}, "them": max(0, s - 10) + max(0, m - 10),  # noqa: E731
                                    "bot": max(0, 10 - s) + max(0, 10 - m), "vai_m": vai, "so_ban": ban, "ke_hoach": []}
        bg = {"tong": 20, "don": {"S": 10, "M": 10}, "vai_chuan_m": co, "bang": [
            c(10, 10, 22.6, 3), c(10, 10, 23.0, 2),             # đơn gốc: ít vải hoặc ít bàn
            c(11, 10, 23.9, 2), c(11, 11, 25.0, 1),             # thêm 2 cái mà bớt được một bàn
            c(12, 11, 26.1, 1), c(14, 10, 27.1, 1),             # thêm toàn cỡ nhỏ: giá mỗi cái giảm nhưng không khít hơn
            c(10, 9, 21.9, 2), c(9, 9, 19.9, 1), c(9, 11, 23.1, 2)],
            "so_luong": [{"tong": 40, "cach": [{"don": {"S": 20, "M": 20}, "vai_m": 44.6, "so_ban": 2}]}]}
        g = {"vai_m": 60_000, "ban": 500_000, "may": 0, "lai": 0}
        gia = lambda x, g: ((x["vai_m"] * g["vai_m"] + x["so_ban"] * g["ban"]) / sum(x["don"].values()) + g["may"]) * (1 + g["lai"] / 100)  # noqa: E731
        ca = [(g, 80_000), ({**g, "ban": 0}, 60_000), ({**g, "may": 30_000, "lai": 10}, 120_000), (g, 10**6), (g, 1000)]
        khoi = self.js[self.js.index("// --- Phép tính báo giá: hàm thuần"):self.js.index("// --- Hết phép tính báo giá ---")]
        theo_co = re.search(r"  function theoCo\(.*?\n  }\n", self.app, re.S).group(0)
        ra = subprocess.run([JSC, "-e", "const state = {sizes: ['S', 'M'], thuTuCo: []};" + theo_co + khoi + f"""
        const bg = {json.dumps(bg)};
        print(JSON.stringify({json.dumps(ca)}.map(([g, muon]) => [false, true].map((bot) => ({{
          goiY: goiYChinhDon(bg, g, bot), nguoc: baoGiaNguoc(bg, g, muon, bot) }})))));
        print(JSON.stringify([chuChinhDon({{S: 11, M: 8}}, bg.don), chuChinhDon({{S: 10, M: 12}}, bg.don), chuChinhDon(bg.don, bg.don)]));
        """], capture_output=True, text=True, timeout=30)
        self.assertEqual(ra.returncode, 0, ra.stdout + ra.stderr)
        kq, chu = (json.loads(d) for d in ra.stdout.splitlines())
        self.assertEqual(chu, ["thêm 1 cái cỡ S, bớt 2 cái cỡ M", "thêm 2 cái cỡ M", ""])
        for (g, muon), hai in zip(ca, kq):
            goc = min(gia(x, g) for x in bg["bang"] if x["don"] == bg["don"])
            chuan = lambda x: (x["vai_m"] * g["vai_m"] + x["so_ban"] * g["ban"]) / sum(co[s] * n for s, n in x["don"].items())  # noqa: E731
            goc_chuan = min(chuan(x) for x in bg["bang"] if x["don"] == bg["don"])
            for bot, o in zip((False, True), hai):
                with self.subTest(gia=g, muon=muon, bot=bot):
                    goi_y, nguoc = o["goiY"], o["nguoc"]
                    self.assertAlmostEqual(goi_y["giaGoc"], goc, places=6)
                    self.assertLessEqual(len(goi_y["ds"]), 3)
                    for x in goi_y["ds"]:                    # rẻ hơn thật trên mỗi cái VÀ khít hơn thật trên mỗi mét chuẩn
                        self.assertAlmostEqual(x["gia"], gia(x, g), places=6)
                        self.assertLess(x["gia"], goc)
                        self.assertLess(chuan(x), goc_chuan * (1 - 0.003))
                        self.assertTrue(bot or not x["bot"])
                    self.assertEqual([x["them"] + x["bot"] for x in goi_y["ds"]], sorted({x["them"] + x["bot"] for x in goi_y["ds"]}))
                    self.assertEqual([x["gia"] for x in goi_y["ds"]], sorted((x["gia"] for x in goi_y["ds"]), reverse=True))
                    self.assertEqual(nguoc["dat"], goc <= muon)
                    if nguoc["chinh"]:
                        self.assertLessEqual(nguoc["chinh"]["gia"], muon)
                    if nguoc["giaVai"] and muon < 10**6:     # mua vải đúng giá đó thì đạt, đắt hơn 200 đ/m thì không
                        dat = lambda v: min(gia(x, {**g, "vai_m": v}) for x in bg["bang"] if x["don"] == bg["don"]) <= muon  # noqa: E731
                        self.assertTrue(dat(nguoc["giaVai"]))
                        self.assertFalse(dat(nguoc["giaVai"] + 200))
                    self.assertEqual((nguoc["nhieuHon"] or {}).get("tong"), 40 if gia(bg["so_luong"][0]["cach"][0], g) <= muon else None)
        # Bàn đắt: thêm 2 cái để bớt một bàn phải được gợi ý. Bàn miễn phí: không còn lý do gì để thêm
        self.assertIn({"S": 11, "M": 11}, [x["don"] for x in kq[0][0]["goiY"]["ds"]])
        self.assertEqual(kq[1][0]["goiY"]["ds"], [])


if __name__ == "__main__":
    unittest.main()
