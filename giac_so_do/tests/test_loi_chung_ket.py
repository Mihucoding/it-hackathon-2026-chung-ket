"""Bộ lập kế hoạch cả đơn chạy trong tiến trình con: kho sơ đồ hợp lệ, dừng được, hỏng thì trả tay êm.

Chạy (trong `giac_so_do/`):
    .venv/bin/python -m unittest tests.test_loi_chung_ket -v
"""
from __future__ import annotations

import dataclasses
import doctest
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from giac import loi_chung_ket as lck
from giac.cau_hinh import NEST_NFP, CauHinh
from giac.danh_doi import giai, phuong_an, rong_ban, toi_uu_dan
from giac.doc_de import HUONG, doc_de
from giac.giac import SoDo, ViTri
from giac.kiem_tra import kiem_so_do
from tests.test_doc_de import de_mau

DE = doc_de(de_mau())


def cau_hinh(huong: str = "moi_bo", **them) -> CauHinh:
    return CauHinh(don_hang=DE.don_hang, kho_vai=DE.W, che_do_canh_soi=HUONG[huong],
                   **{"bien_khe": 0.001, "buoc_lop": 1, "cat_du": 0.0, "dau_ban": 0.0, "lop_toi_da": 6, "ao_toi_da": 5, "dai_toi_da": 4000.0,
                      "ban_toi_da": 5, "giay_moi_so_do": 1.0, "so_lan_giac": 10, "luong": 4, **them})


@unittest.skipUnless(NEST_NFP.exists(), "chưa biên dịch lõi")
class GiacCaDon(unittest.TestCase):
    def test_ba_che_do(self) -> None:
        """Sơ đồ nào cũng qua bộ kiểm, trong ba giới hạn, ghép đủ đơn; tin tới dần và bản tốt nhất chỉ tốt lên."""
        for huong in HUONG:
            cfg, tin = cau_hinh(huong), []
            with self.subTest(huong=huong):
                kho = lck.giac_ca_don(DE.rap, cfg, bao=lambda t: tin.append({**t, "kho": None}))
                self.assertGreater(len(kho), 5)
                for r, sd in kho.items():
                    self.assertEqual((sd.ty_le, kiem_so_do(DE.rap, sd, cfg)), (r, []))
                    self.assertLessEqual(sum(r), 5)
                    self.assertLessEqual(sd.dai, 4000.0)
                kh = giai({r: sd.dai for r, sd in kho.items()}, rong_ban(cfg), "vai")
                self.assertEqual([sum(r[k] * lop for r, (lop, _) in kh.items()) for k in range(2)], [12, 7])
                giay, phan = [t["giay"] for t in tin], [t["phan_tram"] for t in tin]
                self.assertEqual((giay, phan), (sorted(giay), sorted(phan)))
                self.assertLessEqual(phan[-1], 80.0)  # phần còn lại để giác bản ít bàn và bản rẻ nhất
                vai = [t["tot"].vai_mm for t in tin if t["tot"]]
                self.assertEqual(vai, sorted(vai, reverse=True))
                self.assertGreater(len(vai), 3)
                self.assertGreaterEqual(len(phuong_an({r: sd.dai for r, sd in kho.items()}, rong_ban(cfg))), 2)

    def test_goc_dat_rieng(self) -> None:
        """Ở Tự do, chi tiết đã đặt góc thì mọi bản trên mọi sơ đồ đều theo góc đó, chi tiết khác vẫn được tự chọn."""
        for goc in ({"THAN": (180.0,)}, {"THAN": (0.0,), "TAY-DX": (0.0, 180.0)}, {"THAN": (180.0,), "TAY-DX": (0.0,)}):
            cfg = cau_hinh("tu_do", goc_chi_tiet=goc)
            with self.subTest(goc=goc):
                kho = lck.giac_ca_don(DE.rap, cfg)
                self.assertGreater(len(kho), 5)
                self.assertEqual([loi for sd in kho.values() for loi in kiem_so_do(DE.rap, sd, cfg)], [])
                self.assertLessEqual({(t, v.goc) for sd in kho.values() for v in sd.vi_tri for t in [v.ma.split("|")[0]] if len(goc.get(t, ())) == 1},
                                     {(t, g[0]) for t, g in goc.items()})

    def test_dung_tien_trinh_vua_tu_thoat(self) -> None:
        """Tính xong đúng lúc tiến trình con đang tự thoát: macOS báo PermissionError, lượt tính vẫn phải coi là xong."""
        con = subprocess.Popen([sys.executable, "-S", "-c", ""], start_new_session=True)
        time.sleep(0.5)
        with mock.patch.object(con, "poll", return_value=None):
            lck._dung_han(con)
        self.assertEqual(con.returncode, 0)

    def test_dung_giua_chung(self) -> None:
        """Bấm dừng khi đã đủ đơn: trả kho ngay và không để sót tiến trình nào."""
        cfg, tin, bat_dau = cau_hinh(so_lan_giac=60), [], time.monotonic()
        con: list[subprocess.Popen] = []
        that = subprocess.Popen

        def mo(*a, **kw):
            con.append(that(*a, **kw))
            return con[-1]

        with mock.patch.object(lck.subprocess, "Popen", mo):
            kho = lck.giac_ca_don(DE.rap, cfg, bao=tin.append, dung=lambda: any(t["tot"] for t in tin))
        self.assertLess(time.monotonic() - bat_dau, 15)
        self.assertIsNotNone(giai({r: sd.dai for r, sd in kho.items()}, rong_ban(cfg)))
        self.assertIsNotNone(con[0].poll())
        self.assertEqual(subprocess.run(["pgrep", "-g", str(con[0].pid)], capture_output=True).stdout, b"")

    def test_het_gio_van_giu_so_do_da_giac(self) -> None:
        """Tiến trình con chạy quá hạn thì bị dừng, nhưng các sơ đồ nó đã gửi về vẫn dùng được."""
        with mock.patch.object(lck, "GIAY_CHO_THEM", -2.0):
            kho = lck.giac_ca_don(DE.rap, cau_hinh())
        self.assertIsNotNone(giai({r: sd.dai for r, sd in kho.items()}, rong_ban(cau_hinh())))

    def test_khong_dung_duoc_thi_tra_kho_rong(self) -> None:
        """Thiếu lõi, đơn có quy tắc riêng, ít giờ quá, hay tiến trình con hỏng: trả kho rỗng chứ không ném lỗi."""
        cfg = cau_hinh()
        with mock.patch.object(lck, "NEST", Path("/khong/co")):
            self.assertEqual(lck.giac_ca_don(DE.rap, cfg), {})
        for them in ({"goc_chi_tiet": {"THAN": (0.0,)}}, {"so_lan_giac": 2}, {"cat_du": 0.05}, {"dau_ban": 20.0},
                     {"vung_loi_vai": ((0.0, 0.0, 10.0, 10.0),)}, {"che_do_canh_soi": "tu_do"}):
            with self.subTest(them=them), mock.patch.object(lck.subprocess, "Popen", side_effect=AssertionError("không được mở")):
                self.assertEqual(lck.giac_ca_don(DE.rap, dataclasses.replace(cfg, **them)), {})
        with mock.patch.object(lck, "_yeu_cau", return_value={"W": 1}):
            self.assertEqual(lck.giac_ca_don(DE.rap, cfg), {})

    def test_bo_so_do_khong_qua_kiem(self) -> None:
        """Kho có sơ đồ chồng nhau thì bỏ sơ đồ đó; bỏ xong không ghép đủ đơn nữa thì báo không đủ."""
        cfg = cau_hinh()
        hong = SoDo((12, 7), 10.0, 0.9, (ViTri("THAN|S", 0.0, 0.0, 0.0),) * 2)
        kho = {(12, 7): hong}
        self.assertFalse(lck._cat_du_don(DE.rap, cfg, kho))
        self.assertEqual(kho, {})

    def test_giac_them_ban_it_ban(self) -> None:
        """Có kho sẵn thì chỉ giác thêm phần cuối: kho không mất sơ đồ nào, không sơ đồ nào dài ra, bản ít vải không tệ đi."""
        cfg = cau_hinh()
        kho = lck.giac_ca_don(DE.rap, cfg)
        tin: list[dict] = []
        kh, moi, _ = toi_uu_dan(DE.rap, cfg, bao=tin.append, kho_san=kho, da_qua=5.0)
        self.assertLessEqual(kho.keys(), moi.keys())
        self.assertTrue(all(moi[r].dai <= sd.dai for r, sd in kho.items()))
        cu = giai({r: sd.dai for r, sd in kho.items()}, rong_ban(cfg))
        self.assertLessEqual(sum(lop * moi[r].dai for r, (lop, _) in kh.items()), sum(lop * kho[r].dai for r, (lop, _) in cu.items()) + 0.1)
        self.assertEqual({t["pha"] for t in tin} - {"phu"}, set())
        self.assertTrue(all(t["giay"] >= 5.0 and 80.0 <= t["phan_tram"] <= 100.0 for t in tin))


class ChonKeHoachNhieuCo(unittest.TestCase):
    def test_muoi_sau_co(self) -> None:
        """Dải cỡ rộng: chọn kế hoạch phải xong trong hạn giờ và cắt đúng đơn. Thử mọi cách tách nhóm cỡ thì mất hơn một phút."""
        from ke_hoach.chon import chon
        so = [15 * min(i + 1, 16 - i) for i in range(16)]
        dai = [{n: n * (700.0 + 12 * s) + 60 / n for n in range(1, 6)} for s in range(16)]
        bat_dau = time.monotonic()
        ds = chon(dai, so, so, 9000.0, 60, 0.0, 12, 10, han=2.0)
        self.assertLess(time.monotonic() - bat_dau, 8.0)
        vai, kh = ds[-1]
        self.assertEqual([sum(bo[s] * lop for bo, lop in kh) for s in range(16)], so)
        self.assertTrue(all(sum(bo) <= 10 for bo, _ in kh))
        self.assertLessEqual(sum(-(-lop // 60) for _, lop in kh), 12)
        self.assertTrue(all(sum(f.get(n, 0.0) for n, f in zip(bo, dai)) + sum(n > 0 for n in bo) - 1 <= 9001 for bo, _ in kh))
        self.assertGreaterEqual(vai, sum(n * min(d / k for k, d in f.items()) for n, f in zip(so, dai)) - 1)

    def test_co_dat_bang_nhau_nam_hai_dau_dai(self) -> None:
        """Đơn đối xứng, mỗi sơ đồ chỉ hai bộ: phải ghép cỡ nhỏ nhất với cỡ lớn nhất vì chúng đặt bằng nhau."""
        from ke_hoach.chon import chon
        so = [13, 17, 29, 37, 47, 53, 53, 47, 37, 29, 17, 13]
        ds = chon([{1: 700.0 + 12 * s, 2: 1390.0 + 24 * s} for s in range(12)], so, so, 9000.0, 60, 0.0, 6, 2, han=8.0)
        self.assertIsNotNone(ds[6])
        self.assertEqual([sum(bo[s] * lop for bo, lop in ds[6][1]) for s in range(12)], so)


def load_tests(loader, tests, _):
    tests.addTests(doctest.DocTestSuite(lck))
    return tests


if __name__ == "__main__":
    unittest.main()
