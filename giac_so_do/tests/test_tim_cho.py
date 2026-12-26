"""Kiểm thử tìm chỗ cho mảnh vừa xoay tay (`giac/tim_cho.py`), so với phép đo chồng chính xác bằng số nguyên.

Chạy (trong `giac_so_do/`): .venv/bin/python -m unittest tests.test_tim_cho -v
"""
from __future__ import annotations

import doctest
import random
import unittest
from dataclasses import replace

from giac import tim_cho as mod
from giac.cau_hinh import CauHinh
from giac.doc_rap import ChiTiet
from giac.erp import kiem_so_do_chi_tiet
from giac.giac import SoDo, ViTri
from giac.hinh_hoc import doi
from giac.tim_cho import tim_cho

CHU_U = ((0.0, 0.0), (300.0, 0.0), (300.0, 200.0), (200.0, 200.0), (200.0, 80.0), (100.0, 80.0), (100.0, 200.0), (0.0, 200.0))
VUONG = ((0.0, 0.0), (90.0, 0.0), (90.0, 90.0), (0.0, 90.0))
THANH = ((0.0, 0.0), (400.0, 0.0), (400.0, 100.0), (0.0, 100.0))


def _bai(*manh: tuple[str, tuple, float, float, float], kho: float = 300.0, dai: float = 1000.0, khe: float = 0.001):
    """(rập, sơ đồ, cấu hình) từ danh sách (tên, hình, góc, tx, ty)."""
    rap = {"M": [ChiTiet(ten, "M", hinh, 1) for ten, hinh, *_ in manh]}
    vi_tri = tuple(ViTri(f"{ten}|M", g, x, y) for ten, _, g, x, y in manh)
    cfg = CauHinh(don_hang={"M": 1}, kho_vai=kho, dai_toi_da=dai, bien_khe=khe, che_do_canh_soi="hai_chieu")
    return rap, SoDo((1,), dai, 0.5, vi_tri), cfg


class TestTimCho(unittest.TestCase):
    def _dat(self, rap, sd, cfg) -> SoDo:
        self.assertIsNotNone(sd)
        kq = kiem_so_do_chi_tiet(rap, sd, replace(cfg, che_do_canh_soi="tu_do"))
        self.assertTrue(kq["hop_le"], kq["loi"])
        return sd

    def test_doctest(self) -> None:
        self.assertEqual(doctest.testmod(mod).failed, 0)

    def test_dat_vao_hoc_lom(self) -> None:
        """Hốc chữ U rộng 100 mm chứa vừa ô vuông 90 mm: mảnh vào hốc, sơ đồ không dài thêm, chữ U đứng yên."""
        rap, sd, cfg = _bai(("U", CHU_U, 0, 0, 0), ("V", VUONG, 0, 160, 60), ("T", THANH, 0, 0, 200.002), kho=300.002)
        moi = self._dat(rap, tim_cho(rap, sd, 1, cfg), cfg)
        self.assertEqual((moi.vi_tri[0], moi.vi_tri[2]), (sd.vi_tri[0], sd.vi_tri[2]))
        self.assertAlmostEqual(moi.dai, 400.0)
        self.assertTrue(100.0 < moi.vi_tri[1].tx < 110.0 or moi.vi_tri[1].tx > 300.0, moi.vi_tri[1])

    def test_day_manh_ben_canh_khi_chong_it(self) -> None:
        """Hai thanh sát nhau, thanh trái lấn 4 mm: đẩy thanh phải 4 mm chứ không đưa thanh trái đi xa."""
        rap, sd, cfg = _bai(("A", THANH, 0, 0, 0), ("B", THANH, 0, 396, 0), kho=100.0)
        moi = self._dat(rap, tim_cho(rap, sd, 0, cfg), cfg)
        self.assertAlmostEqual(moi.dai, 800.0, delta=0.01)
        self.assertEqual(moi.vi_tri[0], sd.vi_tri[0])

    def test_khong_doi_manh_khoa(self) -> None:
        """Thanh phải bị khóa nên thanh trái phải tự ra chỗ trống phía sau nó."""
        rap, sd, cfg = _bai(("A", THANH, 0, 0, 0), ("B", THANH, 0, 396, 0), kho=100.0, dai=2000.0)
        moi = self._dat(rap, tim_cho(rap, sd, 0, cfg, khoa=[1]), cfg)
        self.assertEqual(moi.vi_tri[1], sd.vi_tri[1])
        self.assertAlmostEqual(moi.vi_tri[0].tx, 796.0, delta=0.01)

    def test_khong_con_cho(self) -> None:
        rap, sd, cfg = _bai(("A", THANH, 0, 0, 0), ("B", THANH, 0, 390, 0), kho=100.0, dai=795.0)
        self.assertIsNone(tim_cho(rap, sd, 0, cfg))
        self.assertIsNone(tim_cho(rap, sd, 0, replace(cfg, dai_toi_da=2000.0, vung_loi_vai=((900.0, 0.0, 950.0, 50.0),))))

    def test_giu_du_khe(self) -> None:
        rap, sd, cfg = _bai(("A", THANH, 30.0, 60, 0), ("B", THANH, 0, 420, 0), ("V", VUONG, 45.0, 300, 100), kho=320.0, khe=3.0)
        moi = self._dat(rap, tim_cho(rap, sd, 0, cfg), cfg)
        self.assertEqual(moi.vi_tri[0].goc, 30.0)

    def test_khoang_cam_khop_phep_thu_tung_vi_tri(self) -> None:
        """Dời ngang từng bước rồi hỏi bộ đếm ô nguyên: trong khoảng cấm thì chồng, ngoài khoảng thì không."""
        rng = random.Random(3)

        def o(hinh: tuple) -> set[tuple[int, int]]:
            """Các ô đơn vị nằm trong đa giác có cạnh song song trục."""
            ra = set()
            for x in range(-40, 80):
                for y in range(-5, 40):
                    px, py, trong = x + 0.5, y + 0.5, False
                    for (ax, ay), (bx, by) in zip(hinh, (*hinh[1:], hinh[0])):
                        if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
                            trong = not trong
                    if trong:
                        ra.add((x, y))
            return ra

        def bac_thang() -> tuple:
            a, b, c, d = (rng.randrange(2, 9) for _ in range(4))
            return ((0, 0), (a + b, 0), (a + b, c), (a, c), (a, c + d), (0, c + d))

        for _ in range(12):
            a, b = bac_thang(), doi(bac_thang(), rng.randrange(-3, 12), rng.randrange(-3, 6))
            cam = mod._khoang_cam(mod._lat_ngang(a), mod._lat_ngang(b))
            oa = o(a)
            for dx in range(-20, 21):
                chong = bool(oa & o(doi(b, dx, 0)))
                self.assertEqual(chong, any(l < dx < r for l, r in cam), (a, b, dx, cam))


if __name__ == "__main__":
    unittest.main()
