"""Chạy việc lâu ở nền để trang web xem được tiến trình và dừng được giữa chừng.

Trang gọi ba bước: tạo việc, hỏi tin mới mỗi vài trăm mili giây, và (nếu muốn) bấm dừng. Hỏi định kỳ thay vì giữ một kết
nối mở vì cách này không bị ngắt khi đi qua đường hầm công khai. Trang đóng tab thì không hỏi nữa, việc tự dừng.
"""
from __future__ import annotations

import threading
import time
import uuid
from collections import OrderedDict
from typing import Any, Callable

GIU_TOI_DA = 16       # số việc giữ lại, tính cả việc đã xong
GIAY_IM_LANG = 90.0   # không ai hỏi trong bấy nhiêu giây thì coi như trang đã đóng; tab ẩn lâu chỉ hỏi được mỗi phút một lần


class ViecNen:
    """Một việc đang chạy: danh sách tin, hình mới nhất, và kết quả hoặc lỗi khi xong."""

    def __init__(self, ma: str) -> None:
        self.ma = ma
        self._khoa = threading.Lock()
        self._tin: list[dict[str, Any]] = []
        self._hinh: tuple[int, Any] = (0, None)
        self._dung = threading.Event()
        self._bo = threading.Event()
        self._hoi_luc = time.monotonic()
        self._xong = False
        self._ket_qua: Any = None
        self._loi: tuple[int, str] | None = None

    def bao(self, tin: dict[str, Any], hinh: Any = None) -> None:
        """Thêm một tin; `hinh` thay hình đang giữ, vì trang chỉ cần hình mới nhất."""
        with self._khoa:
            self._tin.append(tin)
            if hinh is not None:
                self._hinh = (self._hinh[0] + 1, hinh)

    def dung(self) -> None:
        self._dung.set()

    def bo(self) -> None:
        """Dừng và không cần kết quả nữa, khác với bấm "Đủ rồi" là dừng để lấy bản đang có."""
        self._bo.set()
        self._dung.set()

    def bi_bo(self) -> bool:
        """Chắc chắn không ai cần kết quả nữa: bị lượt mới thay, bị đẩy khỏi kho, hoặc trang báo là đã đóng."""
        return self._bo.is_set()

    def phai_dung(self) -> bool:
        """Người dùng bấm dừng, hoặc trang im lặng quá lâu. Im lặng thì vẫn giữ kết quả: máy vừa ngủ dậy là hỏi tiếp."""
        return self._dung.is_set() or time.monotonic() - self._hoi_luc > GIAY_IM_LANG

    def da_xong(self) -> bool:
        with self._khoa:
            return self._xong

    def chot(self, ket_qua: Any = None, loi: tuple[int, str] | None = None) -> None:
        with self._khoa:
            self._xong, self._ket_qua, self._loi = True, ket_qua, loi

    def xem(self, tu: int = 0, hinh_cu: int = 0) -> dict[str, Any]:
        """Tin từ số `tu`, hình nếu mới hơn số `hinh_cu`, và kết quả nếu đã xong."""
        with self._khoa:
            self._hoi_luc = time.monotonic()
            ra = {"ma": self.ma, "tin": self._tin[max(0, tu):], "so_tin": len(self._tin), "xong": self._xong,
                  "dang_dung": self._dung.is_set()}
            if self._hinh[0] > hinh_cu:
                ra["so_hinh"], ra["hinh"] = self._hinh
            if self._xong:
                ra.update({"loi": self._loi[1], "ma_loi": self._loi[0]} if self._loi else {"ket_qua": self._ket_qua})
            return ra


class KhoViec:
    """Các việc nền của máy chủ; đầy thì bỏ việc đã xong trước, hết việc đã xong mới dừng việc đang chạy lâu nhất."""

    def __init__(self, gioi_han: int = GIU_TOI_DA) -> None:
        self._gioi_han = max(1, gioi_han)
        self._khoa = threading.Lock()
        self._viec: OrderedDict[str, ViecNen] = OrderedDict()

    def lay(self, ma: str) -> ViecNen | None:
        with self._khoa:
            return self._viec.get(ma)

    def chay(self, lam: Callable[[ViecNen], Any], doc_loi: Callable[[Exception], tuple[int, str]], thay: str | None = None) -> ViecNen:
        """Chạy `lam(viec)` ở luồng riêng. `thay`: mã việc trước của cùng một trang, dừng nó để khỏi tranh máy."""
        viec = ViecNen(uuid.uuid4().hex)
        with self._khoa:
            if thay in self._viec:
                self._viec[thay].bo()
            while len(self._viec) >= self._gioi_han:
                cu = next((ma for ma, v in self._viec.items() if v.da_xong()), next(iter(self._viec)))
                self._viec.pop(cu).bo()
            self._viec[viec.ma] = viec

        def than() -> None:
            try:
                viec.chot(lam(viec))
            except Exception as exc:  # lỗi nào cũng phải tới được trang, nếu không trang hỏi mãi
                viec.chot(loi=doc_loi(exc))

        threading.Thread(target=than, name=f"viec-{viec.ma[:6]}", daemon=True).start()
        return viec
