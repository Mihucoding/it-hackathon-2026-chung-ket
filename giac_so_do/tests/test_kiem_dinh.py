"""Phòng kiểm định: file đúng thì đạt cả tám điều kiện, sai chỗ nào thì báo đúng chỗ đó.

Đề thử là hai hình chữ L đối đầu nên mọi con số đều tính tay được.
"""
import copy
import doctest
import json
import math
import random
import time
import tracemalloc
import unittest

import numpy as np

from giac import kiem_dinh as kd
from giac.doc_de import LoiDe, doc_de

L = [[0, 0], [400, 0], [400, 100], [100, 100], [100, 300], [0, 300]]
DE = doc_de({"W": 600, "order": {"M": 4}, "pieces": [
    {"id": "THAN", "size": "M", "quantity": 1, "vertices": L},
    {"id": "TUI", "size": "M", "quantity": 2, "vertices": [[0, 0], [100, 0], [100, 50], [0, 50]]}]})


def _dat(hinh, tx, ty, do=0):
    c, s = math.cos(math.radians(do)), math.sin(math.radians(do))
    return [[round(x * c - y * s + tx, 6), round(x * s + y * c + ty, 6)] for x, y in hinh]


def ket_qua():
    """Một sơ đồ hai bộ, trải 2 lớp: hai chữ L ôm nhau, bộ 2 xoay 180°. Đúng đơn 4 sản phẩm."""
    tui = [[0, 0], [100, 0], [100, 50], [0, 50]]
    dat = [(1, "THAN", _dat(L, 0, 0)), (1, "TUI", _dat(tui, 0, 400)), (1, "TUI", _dat(tui, 100, 400)),
           (2, "THAN", _dat(L, 500, 400, 180)), (2, "TUI", _dat(tui, 500, 500, 180)), (2, "TUI", _dat(tui, 400, 500, 180))]
    return {"markers": [{"marker_id": 1, "spreads": [2]}],
            "placements": [{"marker_id": 1, "set_id": bo, "size": "M", "piece_id": ten, "vertices": v} for bo, ten, v in dat]}


class KiemDinh(unittest.TestCase):
    def cham(self, kq, huong="moi_bo", **gioi_han):
        return kd.kiem_dinh(DE, kq, huong, **gioi_han)

    def sai(self, kq, huong="moi_bo", **gioi_han):
        """Các điều kiện không đạt."""
        return [d["ma"] for d in self.cham(kq, huong, **gioi_han)["dieu_kien"] if d["so_loi"]]

    def test_file_dung(self):
        ra = self.cham(ket_qua(), lop_toi_da=2, ao_toi_da=2, dai_toi_da=500)
        self.assertEqual((ra["dat"], ra["so_loi"], ra["loi"]), (True, 0, []))
        self.assertEqual(ra["chi_tieu"]["dai_mm"], [500.0])
        self.assertAlmostEqual(ra["chi_tieu"]["hieu_suat_pct"], 100 * 2 * (60000 + 2 * 5000) / (500 * 600), places=3)
        self.assertEqual(ra["san_luong"], [{"size": "M", "dat": 4, "cat": 4}])
        self.assertTrue(self.cham(ket_qua(), "tu_do")["dat"])
        json.dumps(ra)

    def test_chong_dung_nguong(self):
        """Chạm nhau và chồng đúng 0,01 mm là đạt; 0,05 mm là lỗi, kèm chỗ chồng và độ sâu."""
        for doi, mong in ((0.0, []), (0.01, []), (0.05, ["khong_chong"])):
            kq = ket_qua()
            kq["placements"][3]["vertices"] = _dat(L, 500 - doi, 400 - doi, 180)  # góc của L này lấn vào đỉnh L kia
            self.assertEqual(self.sai(kq), mong, doi)
        loi = self.cham(kq)["loi"][0]
        self.assertEqual((loi["so_do"], loi["manh"]), (0, [0, 3]))
        self.assertIn("sâu 0,05 mm", loi["cau"])
        self.assertIn([round(v) for v in loi["diem"]], ([100, 300], [400, 100]))  # hai góc lấn nhau sâu như nhau

    def test_chong_trung_khit_va_long_nhau(self):
        """Hai mảnh trùng khít hoặc nằm lọt trong nhau không có cạnh cắt nhau mà vẫn phải bắt được."""
        kq = ket_qua()
        kq["placements"][1]["vertices"] = kq["placements"][2]["vertices"]
        self.assertEqual(self.sai(kq), ["khong_chong"])
        o = np.array(L, float)
        self.assertGreater(kd.do_sau_chong(o, o * 0.5 + (10, 10))[0], 9)
        self.assertEqual(kd.do_sau_chong(o, o + (400, 0))[0], 0)

    def test_khong_bao_chong_gia(self):
        """Đỉnh ngang tầm với cạnh của mảnh bên cạnh mà ở ngoài thì không phải chồng; số lẻ 2e-06 từng gây báo nhầm 47 mm."""
        dai = np.array([(2586.312569, 38.100002), (2586.312569, 2e-06), (3297.512569, 2e-06), (3297.512569, 38.100002)])
        self.assertEqual(kd.do_sau_chong(np.array([(2538.846594, 2e-06), (2586.250594, 3.627002), (2400.0, 40.0)]), dai)[0], 0)
        rng = random.Random(5)
        le = (0.0, 1e-06, 2e-06, 0.1, 0.2, 0.3, 7.7, 19.9, 38.100002)
        cao = sorted({a + b for a in le for b in le})
        for _ in range(1500):
            x, (y0, y1) = rng.uniform(100, 3000), sorted(rng.sample(cao, 2))
            trai = np.array([(x - rng.uniform(1, 90), y) for y in rng.sample(cao, 5)])
            phai = np.array([(x, y1), (x, y0), (x + 700, y0), (x + 700, y1)])
            self.assertEqual(kd.do_sau_chong(trai, phai)[0], 0, (trai, phai))

    def test_hinh_va_goc(self):
        for ten, sua, mong in (
            ("lật", [[-x + 400, y] for x, y in L], "giu_hinh"),
            ("méo", [[x * 1.01, y] for x, y in L], "giu_hinh"),
            ("đổi thứ tự đỉnh", L[1:] + L[:1], "giu_hinh"),
            ("bớt đỉnh", L[:-1], "giu_hinh"),
            ("xoay 3 độ", _dat(L, 20, 0, 3), "huong"),
        ):
            kq = ket_qua()
            kq["placements"][0]["vertices"] = sua
            ra = self.cham(kq)
            self.assertIn(mong, [d["ma"] for d in ra["dieu_kien"] if d["so_loi"]], ten)
        self.assertIn("xoay 3,0°", next(x["cau"] for x in ra["loi"] if x["dieu_kien"] == "huong"))
        kq = ket_qua()  # làm tròn tới 0,01 mm vẫn là đúng hình
        kq["placements"][0]["vertices"] = [[x + 0.009 * (i % 2), y] for i, (x, y) in enumerate(L)]
        self.assertEqual(self.sai(kq), [])

    def test_meo_nhe_khong_duoc_tinh_la_xoay(self):
        """Hình giãn đều 0,036 mm (đỉnh lệch 0,018 mm) là méo; từng bị coi là xoay 0° rồi cho đạt."""
        for gian, mong in ((0.018, []), (0.036, ["giu_hinh"]), (0.05, ["giu_hinh"])):
            kq = ket_qua()
            kq["placements"][3]["vertices"] = [[x - (gian if x == 500 else 0), y] for x, y in _dat(L, 500, 400, 180)]
            self.assertEqual(self.sai(kq), mong, gian)
        kq = ket_qua()
        kq["placements"][0]["vertices"] = _dat(L, 0.01, 0, 0.004)  # xoay rất ít vẫn là xoay, và câu lỗi không ghi 0,0°
        ra = self.cham(kq)
        self.assertIn("0,0040°", next(x["cau"] for x in ra["loi"] if x["dieu_kien"] == "huong"))

    def test_file_co_so_vo_ly(self):
        """Số khổng lồ, hàng vạn đỉnh, mọi mảnh đổ một chỗ: báo lỗi định dạng hoặc lỗi chồng, không treo và vẫn ra JSON."""
        for hong in (10 ** 400, 1e308, 1e200, float("nan"), float("inf")):
            kq = ket_qua()
            kq["placements"][0]["vertices"][0] = [hong, hong]
            self.assertIn("dinh_dang", self.sai(kq), hong)
            kq = ket_qua()
            kq["markers"][0]["spreads"] = [hong]
            self.assertIn("dinh_dang", self.sai(kq), hong)
            json.dumps(self.cham(kq), allow_nan=False)
        kq = ket_qua()
        for p in kq["placements"][:2]:
            p["vertices"] = [[i % 7, i % 5] for i in range(20_000)]
        self.assertIn("dinh_dang", self.sai(kq))
        kq = ket_qua()
        kq["placements"] = [dict(kq["placements"][0], set_id=i) for i in range(3000)]
        self.assertEqual(next(d["so_loi"] for d in self.cham(kq)["dieu_kien"] if d["ma"] == "khong_chong"), kd.SO_CHONG_TOI_DA)

    def test_ma_so_thuc_va_so_nguyen_la_mot(self):
        """Phần mềm khác ghi marker_id 1.0, set_id "2" hay 2 đều chỉ cùng một sơ đồ, một bộ."""
        kq = ket_qua()
        for i, p in enumerate(kq["placements"]):
            p["marker_id"], p["set_id"] = float(p["marker_id"]), (float if i % 2 else str)(p["set_id"])
        self.assertEqual(self.sai(kq), [])

    def test_goc_gan_180_ghi_ro_phan_lech(self):
        """Xoay 179,98° mà câu lỗi ghi "xoay 180,0°; đề chỉ cho 0° hoặc 180°" thì không ai hiểu."""
        kq = ket_qua()
        kq["placements"][0]["vertices"] = _dat(L, 500, 400, 179.98)
        cau = next(x["cau"] for x in self.cham(kq)["loi"] if x["dieu_kien"] == "huong")
        self.assertIn("179,9800°", cau)

    def test_hai_hinh_rang_luoc_khong_ngon_het_bo_nho(self):
        """Hai mảnh 2.000 đỉnh dạng răng lược cắt nhau hàng triệu chỗ: vẫn ra kết quả trong vài giây, bộ nhớ có trần."""
        n = 999
        luoc = [(x, 0.0 if x % 2 else 500.0) for x in range(n)] + [(x, 500.5 if x % 2 else 1000.5) for x in range(n - 1, -1, -1)]
        a = np.array(luoc, float)
        b = a[:, ::-1] * (1, 1) + (0.25, 0.25)
        tracemalloc.start()
        dau = time.monotonic()
        sau, _ = kd.do_sau_chong(a, b)
        giay, (_, dinh) = time.monotonic() - dau, tracemalloc.get_traced_memory()
        tracemalloc.stop()
        self.assertGreater(sau, kd.SAI_SO)
        self.assertLess(giay, 20)
        self.assertLess(dinh, 1.5e9)

    def test_ba_che_do_xoay(self):
        kq = ket_qua()
        self.assertEqual(self.sai(kq, "mot_chieu"), ["huong"])
        kq["placements"][1]["vertices"] = _dat([[0, 0], [100, 0], [100, 50], [0, 50]], 100, 450, 180)
        self.assertEqual(self.sai(kq, "moi_bo"), ["huong"])
        self.assertEqual(self.sai(kq, "tu_do"), [])

    def test_bien_vai_va_gioi_han(self):
        kq = ket_qua()
        for p in kq["placements"]:
            p["vertices"] = [[x - 0.05, y] for x, y in p["vertices"]]
        self.assertEqual(self.sai(kq), ["trong_vai"])
        self.assertEqual(self.sai(ket_qua(), lop_toi_da=1, ao_toi_da=1, dai_toi_da=499), ["gioi_han"])
        self.assertEqual(self.cham(ket_qua(), lop_toi_da=1, ao_toi_da=1, dai_toi_da=499)["so_loi"], 3)
        self.assertTrue(next(d for d in self.cham(ket_qua())["dieu_kien"] if d["ma"] == "gioi_han")["bo_qua"])

    def test_du_bo_va_dung_don(self):
        kq = ket_qua()
        del kq["placements"][2]
        self.assertEqual(self.sai(kq), ["du_bo", "dung_don"])
        loi = self.cham(kq)["loi"][0]
        self.assertIn("thiếu 1 TUI", loi["cau"])
        self.assertEqual((loi["manh"], loi["ca_bo"]), ([0, 1], True))  # hai mảnh còn lại của bộ đều đúng, trang không tô đỏ đặc
        kq = ket_qua()
        kq["markers"][0]["spreads"] = [1]
        self.assertEqual(self.sai(kq), ["dung_don"])
        self.assertIn("thiếu 2", self.cham(kq)["loi"][0]["cau"])

    def test_sai_dinh_dang(self):
        for hong in (None, [], {"markers": []}, {"markers": {}, "placements": []}):
            with self.assertRaises(LoiDe):
                self.cham(hong)
        kq = ket_qua()
        kq["markers"].append({"marker_id": 1, "spreads": [2]})
        kq["markers"].append({"marker_id": 2, "spreads": [0]})
        kq["placements"].append({"marker_id": 9, "set_id": 1, "size": "M", "piece_id": "TUI", "vertices": L})
        kq["placements"].append({"marker_id": 1, "set_id": 3, "size": "M", "piece_id": "LA", "vertices": [[0, 0], [1, 0], [1, 1]]})
        kq["placements"].append({"marker_id": 1, "set_id": 3, "size": "M", "piece_id": "TUI", "vertices": [[0, "a"], [1, 0], [1, 1]]})
        self.assertEqual(next(d for d in self.cham(kq)["dieu_kien"] if d["ma"] == "dinh_dang")["so_loi"], 6)

    def test_cap_sat_doi_vao_la_chong(self):
        """Nút thử phá dời một mảnh 0,05 mm theo hướng gợi ý: mắt thường không thấy, bộ kiểm phải thấy."""
        kq = ket_qua()
        cap = self.cham(kq, tim_cap_sat=True)["so_do"][0]["cap_sat"]
        hong = copy.deepcopy(kq)
        p = hong["placements"][cap["manh"]]
        p["vertices"] = [[x + (cap["khe"] + 0.05) * cap["huong"][0], y + (cap["khe"] + 0.05) * cap["huong"][1]] for x, y in p["vertices"]]
        self.assertIn("khong_chong", self.sai(hong))

    def test_vi_du_trong_tai_lieu(self):
        self.assertEqual(doctest.testmod(kd).failed, 0)


if __name__ == "__main__":
    unittest.main()
