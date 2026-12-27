"""Khung hướng dẫn khi mở trang: nhãn nhắc tới phải có thật trên trang, số mốc trên hình khớp số bước."""
import html
import re
import unittest
from pathlib import Path

THU_MUC = Path(__file__).resolve().parent.parent / "web" / "static"
TRANG = (THU_MUC / "index.html").read_text(encoding="utf-8")
MA = (THU_MUC / "app.js").read_text(encoding="utf-8")
DAU, CUOI = TRANG.index('<div id="intro-modal"'), TRANG.index("<script src=")
KHUNG, CON_LAI = TRANG[DAU:CUOI], TRANG[:DAU] + TRANG[CUOI:]


def _chu(ma: str) -> str:
    """Bỏ thẻ và khoảng trắng thừa, còn lại chữ người dùng nhìn thấy."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", ma)).split())


class HuongDan(unittest.TestCase):
    def test_nhan_co_that(self):
        """Đổi tên một nút trên trang mà quên sửa hướng dẫn thì test này báo."""
        nhan = {_chu(x) for x in re.findall(r"<strong>(.*?)</strong>", KHUNG, re.S)}
        self.assertGreaterEqual(len(nhan), 6)
        trang = _chu(CON_LAI)
        self.assertEqual([x for x in sorted(nhan) if x not in trang], [], "hướng dẫn nhắc nhãn không có trên trang")

    def test_moc_khop_buoc(self):
        """Mỗi bước ở trang đầu có đúng một mốc số trên hình."""
        moc = re.findall(r"<text[^>]*>(\d)</text>", KHUNG.split('class="moc-so"')[1].split("</g>")[0])
        buoc = KHUNG.split('class="intro-buoc"')[1].split("</ol>")[0].count("<li>")
        self.assertEqual(moc, [str(i + 1) for i in range(buoc)])

    def test_du_phan_tu(self):
        """Mọi phần tử mà mã của khung gọi tới đều có trên trang, và các trang đánh số liền nhau."""
        ma = MA[MA.index("function initGioiThieu()"):MA.index("const coKhungMo")]
        can = set(re.findall(r'\$\("([\w-]+)"\)', ma)) | {"btn-open-intro", "btn-welcome-guide"}
        self.assertEqual(can - set(re.findall(r'id="([\w-]+)"', TRANG)), set())
        so = [int(x) for x in re.findall(r'aria-label="Trang (\d+):', KHUNG)]
        self.assertEqual(so, list(range(1, len(so) + 1)))

    def test_tro_ly_chi_hien_khi_da_gan(self):
        """Chưa có mô-đun trợ lý thì nút mở trợ lý ẩn, nhưng chỗ nối vẫn còn để gắn mô-đun vào sau."""
        self.assertIn('id="intro-tro-ly" class="hidden"', KHUNG)
        self.assertIn('id="btn-intro-chat"', KHUNG.split('id="intro-tro-ly"')[1])
        self.assertIn("giac:open-chat", MA)
        self.assertIn("dataset.troLy", MA)


if __name__ == "__main__":
    unittest.main()
