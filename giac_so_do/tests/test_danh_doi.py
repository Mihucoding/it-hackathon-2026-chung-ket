"""Các phương án có đặc trưng riêng: đối chiếu với vét cạn viết tay, không dùng CP-SAT.

Chạy (trong `giac_so_do/`):
    .venv/bin/python -m unittest tests.test_danh_doi -v
"""
from __future__ import annotations

import dataclasses
import doctest
import itertools
import random
import subprocess
import sys
import threading
import time
import unittest
import unittest.mock

from giac import danh_doi as dd
from giac import giac
from giac.cau_hinh import CauHinh
from giac.doc_rap import ChiTiet
from giac.giac import SoDo, ViTri
from giac.ty_le import dien_tich
from giac.vong_lap import KhongXepVua

O = ((0.0, 0.0), (500.0, 0.0), (500.0, 1000.0), (0.0, 1000.0))
RAP = {s: [ChiTiet("THAN", s, tuple((x * k, y) for x, y in O), 1)] for s, k in (("S", 1.0), ("M", 1.1), ("L", 1.2))}


def don(so, **them):
    return CauHinh(don_hang=dict(zip("SML", so)), kho_vai=1000.0,
                   **{"lop_toi_da": 4, "ao_toi_da": 4, "buoc_lop": 1, "cat_du": 0.0, "dau_ban": 0.0, "ban_toi_da": 12, **them})


def vet_can(dai, cfg, ban=None, lop=None, dai_td=None):
    """Mọi kế hoạch cắt đúng đơn, thử từng số lớp một: [(vải mm, số bàn, {tỷ lệ: (lớp, bàn)})]."""
    cot = [r for r, d in dai.items() if d <= (dai_td or cfg.dai_toi_da)]
    moi_ban = min(lop or cfg.lop_toi_da, cfg.lop_toi_da)
    ra = []
    for x in itertools.product(*(range(min(n // a for n, a in zip(cfg.don_hang.values(), r) if a) + 1) for r in cot)):
        if any(sum(r[k] * v for r, v in zip(cot, x)) != n for k, n in enumerate(cfg.don_hang.values())):
            continue
        kh = {r: (v, -(-v // moi_ban)) for r, v in zip(cot, x) if v}
        so_ban = sum(b for _, b in kh.values())
        if so_ban <= (cfg.ban_toi_da if ban is None else ban):
            ra.append((sum(dai[r] * v for r, (v, _) in kh.items()), so_ban, kh))
    return ra


def kho_ngau_nhien(rd, so_co, so):
    """Vài tỷ lệ bất kỳ, dài ngắn chênh nhau vài phần trăm như sơ đồ giác thật."""
    moi = [r for r in itertools.product(range(4), repeat=so_co) if 1 <= sum(r) <= 4]
    return {r: round(sum(r) * 500 * rd.uniform(0.97, 1.06), 2) for r in rd.sample(moi, so)}


class Giai(unittest.TestCase):
    def test_dung_nhu_vet_can(self) -> None:
        """Ba mục tiêu và ba giới hạn, 12 đơn nhỏ ngẫu nhiên: lời giải trùng vét cạn, kể cả lúc không ghép được."""
        rd, co_giai = random.Random(7), 0
        for lan in range(12):
            so_co = rd.choice((2, 3))
            cfg = don([rd.randint(3, 11) for _ in range(so_co)])
            dai = kho_ngau_nhien(rd, so_co, 5 if so_co == 3 else 6)
            gia = dd.Gia(rd.choice((40_000.0, 60_000.0)), rd.choice((0.0, 20_000.0, 500_000.0)))
            for gioi_han in ({}, {"ban": 3}, {"lop": 2}, {"dai_td": 1550.0}, {"ban": 5, "lop": 3, "dai_td": 2050.0}):
                het = vet_can(dai, cfg, **gioi_han)
                with self.subTest(lan=lan, gioi_han=gioi_han):
                    ra = {m: dd.giai(dai, cfg, m, gia=gia, **gioi_han) for m in ("vai", "ban", "tien")}
                    if not het:
                        self.assertEqual(set(ra.values()), {None})
                        continue
                    co_giai += 1
                    p = {m: dd.tom_tat(k, dai) for m, k in ra.items()}
                    it_vai = min(v for v, _, _ in het)
                    self.assertLessEqual(p["vai"].vai_mm, it_vai + dd.BANG_NHAU + 0.1)
                    self.assertEqual(p["vai"].so_ban, min(b for v, b, _ in het if v <= it_vai + dd.BANG_NHAU))
                    b, v = min((b, v) for v, b, _ in het)
                    self.assertEqual(p["ban"].so_ban, b)
                    self.assertAlmostEqual(p["ban"].vai_mm, v, delta=0.1)
                    self.assertAlmostEqual(p["tien"].tien(gia), min(v / 1000 * gia.vai_m + b * gia.ban for v, b, _ in het), delta=10)
                    for q in p.values():
                        self.assertLessEqual(q.lop_nhat, gioi_han.get("lop", 4))
                        self.assertLessEqual(q.dai_nhat, gioi_han.get("dai_td", 1e9))
        self.assertGreater(co_giai, 15)

    def test_duong_danh_doi(self) -> None:
        """Mỗi mốc là bản ít vải nhất với trần bàn đó; thêm bàn phải bớt được vải; mức nào vắng là vì thêm bàn vô ích."""
        rd, nhieu_moc = random.Random(11), 0
        for lan in range(10):
            cfg = don([rd.randint(6, 12) for _ in range(2)])
            dai = kho_ngau_nhien(rd, 2, 7)
            het, ds = vet_can(dai, cfg), dd.duong(dai, cfg)
            with self.subTest(lan=lan):
                self.assertEqual(bool(het), bool(ds))
                if not het:
                    continue
                self.assertEqual([p.so_ban for p in ds], sorted({p.so_ban for p in ds}))
                self.assertEqual(ds[0].so_ban, min(b for _, b, _ in het))
                for ban in range(ds[0].so_ban, ds[0].so_ban + 7):
                    thay = min(p.vai_mm for p in ds if p.so_ban <= ban)
                    self.assertLessEqual(thay, min(v for v, b, _ in het if b <= ban) + dd.BANG_NHAU + 0.1)
                nhieu_moc += len(ds) > 1
        self.assertGreater(nhieu_moc, 2)

    def test_don_vai_nghin_lop_khong_lap_mai(self) -> None:
        """Bộ giải làm tròn chiều dài tới 0,01 mm; 2.100 lớp thì lệch hơn 1 cm và từng làm vòng tìm chạy không dừng."""
        cfg = don([2100, 2100], lop_toi_da=100, ban_toi_da=200)
        ds = dd.duong({(1, 1): 1000.0049, (1, 0): 500.0049, (0, 1): 500.0049, (2, 0): 999.99}, cfg)
        self.assertEqual([p.so_ban for p in ds], [21, 32])
        self.assertLess(ds[1].vai_mm, ds[0].vai_mm)

    def test_ban_mien_phi_van_khong_trai_du(self) -> None:
        """Chi phí bàn bằng 0 thì trong các bản cùng tiền vẫn lấy bản ít bàn nhất."""
        dai = {(1, 1): 1000.0, (1, 0): 500.0, (0, 1): 500.0}
        kh = dd.giai(dai, don([10, 11], lop_toi_da=10), "tien", gia=dd.Gia(60_000, 0))
        self.assertEqual(sum(ban for _, ban in kh.values()), 2)


class PhuongAnRieng(unittest.TestCase):
    def test_nhan_noi_dung(self) -> None:
        """Bản mang nhãn "ít vải", "ít bàn", "rẻ nhất" phải thắng thật trên MỌI kế hoạch ghép được từ kho."""
        rd, du_ba = random.Random(3), 0
        for lan in range(12):
            cfg = don([rd.randint(6, 14) for _ in range(2)])
            dai, gia = kho_ngau_nhien(rd, 2, 6), dd.Gia(60_000.0, rd.choice((10_000.0, 100_000.0)))
            het, ds = vet_can(dai, cfg), dd.phuong_an(dai, cfg, gia)
            if not het:
                self.assertEqual(ds, [])
                continue
            with self.subTest(lan=lan):
                nhan = [ma for p in ds for ma in p.nhan]
                self.assertEqual(ds[0].nhan[0], "vai")
                for ma in ("vai", "ban", "tien"):
                    self.assertEqual(nhan.count(ma), 1, ds)
                nhat = {ma: p for p in ds for ma in p.nhan}
                self.assertLessEqual(nhat["vai"].vai_mm, min(v for v, _, _ in het) + dd.BANG_NHAU + 0.1)
                self.assertEqual(nhat["ban"].so_ban, min(b for _, b, _ in het))
                # Bản rẻ nhất gộp chung với bản khác thì được chênh trong mức "coi như bằng" 1 cm vải
                self.assertLessEqual(nhat["tien"].tien(gia), min(v / 1000 * gia.vai_m + b * gia.ban for v, b, _ in het) + 0.011 * gia.vai_m)
                self.assertLessEqual(len(ds), 4)
                self.assertEqual(len({tuple(sorted(p.ke_hoach.items())) for p in ds}), len(ds))
                for p in ds:
                    for k, n in enumerate(cfg.don_hang.values()):
                        self.assertEqual(sum(r[k] * lop for r, (lop, _) in p.ke_hoach.items()), n)
                du_ba += len(ds) >= 3
        self.assertGreater(du_ba, 6)

    def test_doi_gia_thi_ban_re_nhat_doi(self) -> None:
        """Bàn đắt thì bản ít bàn rẻ nhất, bàn gần như miễn phí thì bản ít vải rẻ nhất."""
        cfg = don([20, 20], lop_toi_da=20)
        dai = {(1, 1): 1000.0, (2, 0): 990.0, (0, 2): 990.0, (1, 0): 505.0, (0, 1): 505.0}
        theo_gia = {ban: next(p for p in dd.phuong_an(dai, cfg, dd.Gia(60_000.0, ban)) if "tien" in p.nhan) for ban in (500_000.0, 100.0)}
        self.assertEqual([(p.nhan, p.so_ban) for p in theo_gia.values()], [(("ban", "tien"), 1), (("vai", "tien"), 2)])


    def test_tran_ban_tu_dat_khong_chan_ban_tot_nhat(self) -> None:
        """Trần số bàn trong `doc_de` cố ý hẹp; ghép từ kho phải bỏ trần đó, nếu không mất bản ít vải nhất."""
        dai = {(1, 1): 1000.0, (2, 0): 990.0, (0, 2): 990.0, (1, 0): 505.0, (0, 1): 505.0}
        cfg = don([40, 40], lop_toi_da=5, ban_toi_da=6)
        self.assertIsNone(dd.giai(dai, cfg))
        self.assertEqual(dd.phuong_an(dai, dd.rong_ban(cfg))[0].vai_mm, 40 * 990.0)

    def test_don_nho_khong_mat_ban_ngan_hon(self) -> None:
        """Đơn vài mét vải thì 9 mm đã đáng kể: không được coi là bằng nhau để đổi lấy ít bàn hơn."""
        dai = {(1, 1): 1000.0, (2, 0): 991.0, (0, 2): 991.0}
        self.assertEqual(dd.tom_tat(dd.giai(dai, don([2, 2])), dai).vai_mm, 1982.0)

    def test_duong_ket_thuc_o_ban_it_vai_nhat(self) -> None:
        """Bản ít vải nhất cần nhiều bàn hơn hẳn: đường đánh đổi vẫn phải tới được đó."""
        rd = random.Random(3)
        dai = {r: 1000.0 * sum(r) - 3.0 * k for k, r in enumerate(itertools.product(range(3), repeat=3)) if sum(r)}
        for _ in range(4):
            cfg = dd.rong_ban(don([rd.randint(9, 25) for _ in range(3)], lop_toi_da=3))
            ds = dd.duong(dai, cfg, 1)
            nhat = dd.tom_tat(dd.giai(dai, cfg), dai).vai_mm
            self.assertLessEqual(ds[-1].vai_mm, nhat + dd.bang_nhau(nhat) + 0.1)


class ToiUuDan(unittest.TestCase):
    """Bộ giác giả trả lời tức thì, lần sau ngắn hơn lần trước một chút, nên kiểm được cả vòng tìm trong vài giây."""

    def giac_gia(self, rap, r, cfg):
        with self.khoa:
            lan = self.lan[r] = self.lan.get(r, 0) + 1
            self.giay += cfg.giay_moi_so_do
        dt = dien_tich(rap, r, cfg)
        dai = dt / cfg.kho_vai / (0.80 + 0.01 * min(lan, 3) + 0.01 * (sum(r) >= 3))
        if dai > cfg.dai_toi_da:
            return SoDo(r, float("inf"), 0.0, ())
        return SoDo(r, dai, dt / cfg.kho_vai / dai, (ViTri("S/THAN#1", 0.0, 0.0, 0.0),))

    def chay(self, cfg, **them):
        self.khoa, self.lan, self.giay, self.tin = threading.Lock(), {}, 0.0, []
        with unittest.mock.patch("giac.danh_doi.kiem_so_do", lambda *a: []):
            return dd.toi_uu_dan(RAP, cfg, self.giac_gia, bao=self.tin.append, **them)

    def cfg(self, **them):
        return don([13, 22, 9], lop_toi_da=10, ao_toi_da=4, giay_moi_so_do=4.0, so_lan_giac=8, song_song_so_do=2, **them)

    def test_co_ket_qua_som_roi_chi_tot_len(self) -> None:
        cfg = self.cfg()
        kh, kho, _ = self.chay(cfg)
        self.assertEqual([sum(r[k] * lop for r, (lop, _) in kh.items()) for k in range(3)], [13, 22, 9])
        vai = [t["tot"].vai_mm for t in self.tin if t["tot"]]
        self.assertEqual(vai, sorted(vai, reverse=True))              # bản tốt nhất đang có không bao giờ tệ đi
        self.assertIsNotNone(self.tin[min(len(self.tin) - 1, 6)]["tot"])  # vài lượt đầu đã cắt đủ đơn
        phan_tram = [t["phan_tram"] for t in self.tin]
        self.assertEqual(phan_tram, sorted(phan_tram))
        self.assertLessEqual(phan_tram[-1], 100.0)
        # Không xài quá giờ giác đã hứa: tìm và giác kỹ, thêm phần phụ, thêm nhiều nhất một lượt cho mỗi luồng
        self.assertLessEqual(self.giay, cfg.so_lan_giac * cfg.giay_moi_so_do * (1 + dd.PHAN_PHU) + 2 * dd.GAP_TOI_DA * cfg.giay_moi_so_do)
        self.assertGreater(max(self.lan.values()), 1)                  # có giác kỹ lại chứ không chỉ tìm rộng
        self.assertEqual({r: sd.ty_le for r, sd in kho.items()}, {r: r for r in kho})

    def test_dung_giua_chung(self) -> None:
        """Bấm dừng sau lượt đầu tiên cắt đủ đơn: trả ngay bản đang có, không giác thêm đợt mới."""
        cfg = self.cfg()
        kh, kho, _ = self.chay(cfg, dung=lambda: bool(self.tin and self.tin[-1]["tot"]))
        self.assertIsNotNone(kh)
        self.assertTrue(self.tin[-1]["tot"])
        self.assertLess(self.giay, cfg.so_lan_giac * cfg.giay_moi_so_do)
        kh, kho, _ = self.chay(cfg, dung=lambda: True)                 # dừng ngay từ đầu: không có gì, không treo, không lỗi
        self.assertEqual((kh, kho), (None, {}))

    def test_bam_dung_thi_tat_luot_dang_giac(self) -> None:
        """Bấm dừng thì lượt C++ đang chạy tắt theo, kể cả khi nó nằm trong luồng con: khỏi chiếm máy của lượt sau."""
        het = threading.Event()

        def giac_lau(rap, r, cfg):
            with giac.tho_con(1) as tho:
                try:
                    tho.submit(giac._chay_loi, [sys.executable, "-c", "import time; time.sleep(60)"], 90).result()
                except subprocess.TimeoutExpired:
                    het.set()
            return SoDo(r, float("inf"), 0.0, ())

        bat_dau = time.monotonic()
        dd.toi_uu_dan(RAP, self.cfg(), giac_lau, dung=lambda: time.monotonic() - bat_dau > 0.5)
        self.assertTrue(het.wait(10))
        self.assertLess(time.monotonic() - bat_dau, 10)

    def test_so_do_mot_hai_bo(self) -> None:
        """Chỉ cho ghép một hoặc hai bộ thì không còn sơ đồ nhỏ nào để thử thêm: vẫn phải ra kế hoạch."""
        for bo in (1, 2):
            kh, *_ = self.chay(dataclasses.replace(self.cfg(), ao_toi_da=bo, ban_toi_da=30))
            self.assertEqual([sum(r[k] * lop for r, (lop, _) in kh.items()) for k in range(3)], [13, 22, 9])

    def test_kho_san_khit_hon_muc_doan(self) -> None:
        """Bàn cắt ngắn tới mức chỉ sơ đồ khít trên 80% mới vừa: đã có sẵn sơ đồ như vậy thì dùng, không được báo không vừa."""
        cfg = self.cfg()
        kho = {r: SoDo(r, dien_tich(RAP, r, cfg) / cfg.kho_vai / 0.9, 0.9, (ViTri("S/THAN#1", 0.0, 0.0, 0.0),))
               for r in ((1, 0, 0), (0, 1, 0), (0, 0, 1))}
        chat = dataclasses.replace(cfg, dai_toi_da=min(sd.dai for sd in kho.values()) * 1.05, ban_toi_da=30)
        kho = {r: dataclasses.replace(sd, dai=min(sd.dai, chat.dai_toi_da)) for r, sd in kho.items()}
        with self.assertRaises(KhongXepVua):
            self.chay(chat)
        kh, *_ = self.chay(chat, kho_san=kho)
        self.assertEqual({r: lop for r, (lop, _) in kh.items()}, {(1, 0, 0): 13, (0, 1, 0): 22, (0, 0, 1): 9})

    def test_khong_xep_vua_thi_bao(self) -> None:
        with self.assertRaises(KhongXepVua):
            self.chay(self.cfg(dai_toi_da=300.0))


def load_tests(loader, tests, _):
    tests.addTests(doctest.DocTestSuite(dd))
    return tests


if __name__ == "__main__":
    unittest.main()
