"""Báo giá biết thương lượng: đối chiếu bảng chỉnh đơn với vét cạn viết tay, không dùng CP-SAT.

Chạy (trong `giac_so_do/`):
    .venv/bin/python -m unittest tests.test_bao_gia -v
"""
from __future__ import annotations

import doctest
import itertools
import random
import unittest

from giac import bao_gia as bg
from giac import danh_doi as dd
from giac.cau_hinh import CauHinh
from giac.doc_rap import ChiTiet

O = ((0.0, 0.0), (500.0, 0.0), (500.0, 1000.0), (0.0, 1000.0))
RAP = {s: [ChiTiet("THAN", s, tuple((x * k, y) for x, y in O), 1)] for s, k in (("S", 1.0), ("M", 1.2))}


def don(s, m, **them):
    return CauHinh(don_hang={"S": s, "M": m}, kho_vai=1000.0, **{"lop_toi_da": 4, "ao_toi_da": 3, "buoc_lop": 1,
                   "cat_du": 0.0, "dau_ban": 0.0, "ban_toi_da": 12, **them})


def cat_ra(dai, cfg, moi_don):
    """Mọi kế hoạch cho một đơn cụ thể: [(vải mm, số bàn)]."""
    cot = list(dai)
    ra = []
    for x in itertools.product(*(range(min(n // a for n, a in zip(moi_don, r) if a) + 1) for r in cot)):
        if all(sum(r[k] * v for r, v in zip(cot, x)) == n for k, n in enumerate(moi_don)):
            ra.append((sum(dai[r] * v for r, v in zip(cot, x)), sum(-(-v // cfg.lop_toi_da) for v in x)))
    return [(v, b) for v, b in ra if b <= cfg.ban_toi_da]


def cac_don(cfg, them, bot):
    """Mọi đơn cách khách đặt đúng `them` cái thêm và `bot` cái bớt, mỗi cỡ chỉ đi một chiều."""
    s, m = cfg.don_hang.values()
    for ds, dm in itertools.product(range(-bot, them + 1), repeat=2):
        if max(ds, 0) + max(dm, 0) == them and -min(ds, 0) - min(dm, 0) == bot and (s + ds > 0 or not s) and (m + dm > 0 or not m):
            yield s + ds, m + dm


class Bang(unittest.TestCase):
    def test_dung_nhu_vet_can(self) -> None:
        """Mức chỉnh nào, số bàn nào cũng ra đúng cách ít lãng phí nhất so với vải chuẩn; mức nào vắng là không ghép được."""
        rd, so_o = random.Random(5), 0
        for lan in range(5):
            cfg = don(rd.randint(4, 9), rd.randint(4, 9))
            dai = {r: round((r[0] + 1.2 * r[1]) * 500 * rd.uniform(1.1, 1.25), 2) for r in ((1, 1), (2, 1), (1, 0), (0, 2))[:rd.choice((3, 4))]}
            chuan = bg.vai_chuan(RAP, cfg, 0.85)
            ds = bg.bang(RAP, dai, cfg, 0.85, 2, 1)
            for them, bot in itertools.product(range(3), range(2)):
                het = [(v - chuan["S"] * d[0] - chuan["M"] * d[1], b) for d in cac_don(cfg, them, bot) for v, b in cat_ra(dai, cfg, d)]
                cach = [c for c in ds if (c.them, c.bot) == (them, bot)]
                with self.subTest(lan=lan, them=them, bot=bot):
                    self.assertEqual(bool(cach), bool(het))
                    if not het:
                        continue
                    so_o += 1
                    it_ban = min(b for _, b in het)
                    self.assertEqual(cach[0].so_ban, it_ban)
                    for tran in range(it_ban, it_ban + bg.THEM_BAN + 1):
                        thay = min(bg.lang_phi(c, chuan) for c in cach if c.so_ban <= tran)
                        self.assertAlmostEqual(thay, min(p for p, b in het if b <= tran), delta=1.1)
                    for c in cach:
                        self.assertTrue(c.chac)
                        d = [c.don["S"] - cfg.don_hang["S"], c.don["M"] - cfg.don_hang["M"]]
                        self.assertEqual((sum(x for x in d if x > 0), -sum(x for x in d if x < 0)), (them, bot))
                        self.assertEqual([sum(r[k] * lop for r, (lop, _) in c.ke_hoach.items()) for k in range(2)], list(c.don.values()))
                        self.assertAlmostEqual(c.vai_mm, sum(dai[r] * lop for r, (lop, _) in c.ke_hoach.items()), places=3)
                        for lop, ban in c.ke_hoach.values():
                            self.assertLessEqual(-(-lop // ban), cfg.lop_toi_da)
        self.assertGreater(so_o, 15)

    def test_khong_bot_het_mot_co(self) -> None:
        """Khách đặt 1 cái thì không gợi ý bỏ luôn cỡ đó, đơn 1 cái cũng không gợi ý thành đơn 0 cái."""
        dai = {(1, 1): 1100.0, (1, 0): 500.0, (0, 1): 600.0}
        for c in bg.bang(RAP, dai, don(10, 1), 0.85, 1, 3):
            self.assertGreaterEqual(min(c.don.values()), 1, c.don)
        mot = CauHinh(don_hang={"S": 1}, kho_vai=1000.0, lop_toi_da=4, ao_toi_da=3, buoc_lop=1, cat_du=0.0, dau_ban=0.0, ban_toi_da=12)
        self.assertEqual([c.don for c in bg.bang({"S": RAP["S"]}, {(1,): 500.0}, mot, 1.0, 1, 1)], [{"S": 1}, {"S": 2}])

    def test_khong_trai_du_ban(self) -> None:
        """Số bàn báo ra đúng bằng số bàn cần cho số lớp, không phải số bàn được phép."""
        cfg = don(10, 11, lop_toi_da=10)
        for c in bg.bang(RAP, {(1, 1): 1100.0, (1, 0): 500.0, (0, 1): 600.0}, cfg, 1.0, 0, 0):
            self.assertEqual([ban for _, ban in c.ke_hoach.values()], [-(-lop // 10) for lop, _ in c.ke_hoach.values()])

    def test_khong_tiet_kiem_bang_cach_doi_co(self) -> None:
        """Đổi một cái cỡ lớn lấy một cái cỡ nhỏ luôn ít vải hơn, nhưng không phải là cắt giỏi hơn: không được chọn vì lẽ đó."""
        cfg = don(8, 8)
        dai = {(1, 0): 500 / 0.85, (0, 1): 600 / 0.85}  # hai cỡ cùng hiệu suất: đổi kiểu gì cũng không bớt lãng phí
        chuan = bg.vai_chuan(RAP, cfg, 0.85)
        for c in bg.bang(RAP, dai, cfg, 0.85, 1, 1):
            self.assertAlmostEqual(bg.lang_phi(c, chuan), 0.0, delta=0.5)

    def test_gia_goc_khong_cao_hon_phuong_an_dang_bay(self) -> None:
        """Phí bàn gần bằng 0 thì bản rẻ nhất là bản ít vải nhất, dù nó cần nhiều bàn hơn hẳn mức ít bàn nhất."""
        cfg = dd.rong_ban(don(24, 24, lop_toi_da=3))
        dai = {(1, 1): 1100.0, (1, 0): 548.0, (0, 1): 549.0, (2, 1): 1640.0, (1, 2): 1642.0, (3, 0): 1600.0, (0, 3): 1610.0}
        goc = [c for c in bg.bang(RAP, dai, cfg, 0.85, 1, 0) if (c.them, c.bot) == (0, 0)]
        re = dd.tom_tat(dd.giai(dai, cfg, "tien", gia=dd.Gia(60_000.0, 1.0)), dai)
        self.assertAlmostEqual(min(c.vai_mm * 60 + c.so_ban for c in goc), re.vai_mm * 60 + re.so_ban, delta=60 * 10)

    def test_gia_theo_so_luong(self) -> None:
        """Mức gấp đôi đơn thì vải mỗi cái không thể nhiều hơn mức gốc: cứ trải gấp đôi số lớp là được."""
        cfg = don(6, 5)
        dai = {(1, 1): 1290.0, (1, 0): 610.0, (0, 1): 730.0}
        ra = dict(bg.theo_so_luong(RAP, dai, cfg, 0.85, (1.0, 2.0)))
        self.assertEqual(list(ra), [11, 22])
        it = {n: min(c.vai_mm for c in ds) / n for n, ds in ra.items()}
        self.assertAlmostEqual(it[11], min(v for v, _ in cat_ra(dai, cfg, (6, 5))) / 11, delta=0.2)
        self.assertLessEqual(it[22], it[11] + 0.01)
        for n, ds in ra.items():
            self.assertEqual({sum(c.don.values()) for c in ds}, {n})


def load_tests(loader, tests, _):
    tests.addTests(doctest.DocTestSuite(bg))
    return tests


if __name__ == "__main__":
    unittest.main()
