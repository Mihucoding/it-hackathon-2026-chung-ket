import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { CHU, EM, Hien, MAU, Tieng } from "./chung";
import { lucDat, SO_MANH, SoDo } from "./SoDo";

const kep = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const dem = { background: MAU.dem, fontFamily: CHU, color: "#fff" } as const;

export const MoDau: React.FC = () => (
  <AbsoluteFill style={dem}>
    <div style={{ position: "absolute", left: 120, top: 120, width: 1680 }}>
      <Hien style={{ fontSize: 46, fontWeight: 500, color: MAU.bacHa }}>Đơn 44720: 530 sản phẩm, 4 cỡ</Hien>
      <Hien luc={0.5} style={{ fontSize: 104, fontWeight: 700, letterSpacing: "-0.03em", lineHeight: 1.14, marginTop: 14 }}>
        Xếp lên vải thế nào<br />cho đỡ tốn nhất?
      </Hien>
    </div>
    <div style={{ position: "absolute", left: 120, top: 560 }}>
      <SoDo rong={1680} batDau={1.2} trong={4} />
    </div>
    <Hien luc={5.2} style={{ position: "absolute", left: 120, top: 930, fontSize: 34, fontWeight: 500, color: MAU.chuPhuToi }}>
      Đây là một sơ đồ thật do phần mềm xếp: 114 mảnh trên tấm vải khổ 1,5 m, dài 7,43 m.
    </Hien>
    {[0, 6, 14, 24, 36, 50, 66, 84, 100, SO_MANH - 1].map((i) => <Tieng key={i} ten="dat" luc={lucDat(i, 1.2, 4)} to={0.55} />)}
  </AbsoluteFill>
);

export const TenSanPham: React.FC = () => (
  <AbsoluteFill style={{ ...dem, justifyContent: "center", paddingLeft: 120, paddingRight: 120 }}>
    <Hien style={{ fontSize: 118, fontWeight: 700, letterSpacing: "-0.03em", lineHeight: 1.12 }}>
      Chia đơn và giác sơ đồ<br />tự động
    </Hien>
    <Hien luc={0.5} style={{ fontSize: 42, fontWeight: 500, color: MAU.chuPhuToi, marginTop: 36, lineHeight: 1.4 }}>
      Giác sơ đồ là xếp các mảnh rập lên vải sao cho phần vải bỏ đi ít nhất.
    </Hien>
    <Hien luc={0.9} style={{ fontSize: 34, fontWeight: 600, color: MAU.bacHa, marginTop: 72 }}>Nhóm KenKyuusha, IT Hackathon 2026</Hien>
    <Tieng ten="luot" luc={0} />
  </AbsoluteFill>
);

const VIEC = [
  ["Cỡ nào cắt chung với cỡ nào, trải mấy lớp?", "Tự chia đơn, cắt đúng số lượng từng cỡ"],
  ["Xếp tay lâu, khó biết đã sát hết mức chưa", "Thử hàng chục cách xếp trong hơn một phút"],
  ["Mảnh chồng lên nhau, mắt thường khó thấy", "Chồng 0,05 mm cũng báo và chỉ đúng chỗ"],
];

export const GiaiQuyet: React.FC = () => (
  <AbsoluteFill style={{ background: MAU.nen, fontFamily: CHU, color: MAU.chu }}>
    <Hien style={{ position: "absolute", left: 120, top: 90, fontSize: 78, fontWeight: 700, letterSpacing: "-0.025em" }}>Phần mềm đỡ việc gì cho xưởng?</Hien>
    <div style={{ position: "absolute", left: 120, right: 120, top: 260 }}>
      {VIEC.map(([kho, giai], i) => (
        <Hien key={kho} luc={0.5 + i * 1.7} style={{ display: "grid", gridTemplateColumns: "1fr 1fr", height: 224, marginBottom: 20, borderRadius: 18, overflow: "hidden", background: MAU.trang, boxShadow: `0 0 0 1px ${MAU.vien}` }}>
          <div style={{ padding: "0 48px", display: "flex", alignItems: "center", fontSize: 42, fontWeight: 500, color: MAU.chuPhu, lineHeight: 1.3, textWrap: "balance" }}>{kho}</div>
          <Phu luc={1.1 + i * 1.7}>{giai}</Phu>
        </Hien>
      ))}
    </div>
    {VIEC.map((_, i) => <Tieng key={i} ten="hien" luc={1.1 + i * 1.7} to={0.8} />)}
  </AbsoluteFill>
);

/** Ô bên phải kéo ra từ trái sang, chữ hiện theo. */
const Phu: React.FC<{ luc: number; children: React.ReactNode }> = ({ luc, children }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = interpolate(f, [luc * fps, (luc + 0.7) * fps], [0, 1], { ...kep, easing: EM });
  return (
    <div style={{ background: MAU.chinh, clipPath: `inset(0 ${(1 - k) * 100}% 0 0)`, padding: "0 48px", display: "flex", alignItems: "center", color: "#fff", fontSize: 44, fontWeight: 600, lineHeight: 1.3, textWrap: "balance" }}>{children}</div>
  );
};

const VAI = [
  ["Người lập kế hoạch", "Mở đơn hàng", "Nhập số lớp, chiều dài bàn", "Chọn phương án"],
  ["Người giác sơ đồ", "Kéo, xoay từng mảnh", "Khóa mảnh ưng ý", "Cho máy xếp phần còn lại"],
  ["Người báo giá", "Nhập giá vải", "Xem giá vốn mỗi cái", "Thử giá khách muốn"],
  ["Người kiểm tra", "Thả file kết quả vào", "Xem mục nào chưa đạt", "Phóng to chỗ lỗi"],
  ["Tổ cắt", "Nhận báo cáo sản xuất", "Tải file cho máy cắt", "Trải đúng số lớp rồi cắt"],
];
const NHIP = 2.3;

export const VaiTro: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = f / fps - 0.7;
  return (
    <AbsoluteFill style={{ background: MAU.nen, fontFamily: CHU, color: MAU.chu }}>
      <Hien style={{ position: "absolute", left: 120, top: 70, fontSize: 78, fontWeight: 700, letterSpacing: "-0.025em" }}>Mỗi người dùng một phần, ba bước là xong</Hien>
      <div style={{ position: "absolute", left: 120, right: 120, top: 224 }}>
        {VAI.map(([ai, ...buoc], i) => {
          const bat = interpolate(s, [i * NHIP - 0.2, i * NHIP + 0.2, (i + 1) * NHIP - 0.2, (i + 1) * NHIP + 0.2], i === VAI.length - 1 ? [0, 1, 1, 1] : [0, 1, 1, 0], kep);
          return (
            <Hien key={ai} luc={0.2 + i * 0.1} style={{ position: "relative", height: 142, marginBottom: 16 }}>
              <div style={{ position: "absolute", inset: 0, borderRadius: 16, background: MAU.trang, boxShadow: `0 0 0 1px ${MAU.vien}` }} />
              <div style={{ position: "absolute", inset: 0, borderRadius: 16, background: MAU.chinh, opacity: bat }} />
              <div style={{ position: "relative", height: "100%", display: "grid", gridTemplateColumns: "410px 1fr 1fr 1fr", alignItems: "center", paddingLeft: 40 }}>
                <div style={{ fontSize: 38, fontWeight: 700, color: bat > 0.5 ? "#fff" : MAU.chu }}>{ai}</div>
                {buoc.map((b, j) => {
                  const k = interpolate(s, [i * NHIP + 0.15 + j * 0.45, i * NHIP + 0.5 + j * 0.45], [0, 1], { ...kep, easing: EM });
                  return (
                    <div key={b} style={{ display: "flex", alignItems: "center", gap: 18, paddingRight: 22, fontSize: 32, fontWeight: 500, lineHeight: 1.25, color: bat > 0.5 ? "#fff" : MAU.chuPhu, opacity: 0.35 + 0.65 * k }}>
                      <span style={{ flex: "none", width: 46, height: 46, borderRadius: 23, display: "grid", placeItems: "center", fontSize: 26, fontWeight: 700, background: bat > 0.5 ? "#fff" : MAU.bacHaNhat, color: MAU.chinh }}>{j + 1}</span>
                      {b}
                    </div>
                  );
                })}
              </div>
            </Hien>
          );
        })}
      </div>
      {VAI.map((_, i) => <Tieng key={i} ten="hien" luc={0.7 + i * NHIP} to={0.8} />)}
    </AbsoluteFill>
  );
};

const KHOI = [
  ["Trang web", "Mở đơn, xem hình, chỉnh tay", "HTML, JavaScript"],
  ["Máy chủ", "Nhận đơn, giao việc", "Python"],
  ["Chia đơn", "Chọn cỡ cắt chung và số lớp", "Google OR-Tools"],
  ["Xếp mảnh", "Xếp lên vải, ép cho ngắn dần", "C++"],
  ["Kiểm lại", "Soát lỗi bằng phần viết riêng", "Python"],
];

export const BenTrong: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = f / fps;
  const RONG = 304, CACH = 40, X = (i: number) => 120 + i * (RONG + CACH), T = 330, H = 300;
  const vong = interpolate(s, [4.2, 5.2], [0, 1], { ...kep, easing: EM });
  const net = 900;
  return (
    <AbsoluteFill style={dem}>
      <Hien style={{ position: "absolute", left: 120, top: 90, fontSize: 78, fontWeight: 700, letterSpacing: "-0.025em" }}>Bên trong phần mềm có gì?</Hien>
      {KHOI.map(([ten, viec, bang], i) => {
        const nhan = i === 2 || i === 3;
        return (
          <Hien key={ten} luc={0.6 + i * 0.6} style={{ position: "absolute", left: X(i), top: T, width: RONG, height: H, borderRadius: 18, background: nhan ? MAU.chinh : MAU.demNhat, padding: "34px 28px", boxSizing: "border-box" }}>
            <div style={{ fontSize: 42, fontWeight: 700 }}>{ten}</div>
            <div style={{ fontSize: 31, fontWeight: 500, lineHeight: 1.35, marginTop: 16, color: nhan ? "#e6fffa" : "#d5deea" }}>{viec}</div>
            <div style={{ position: "absolute", left: 28, bottom: 28, fontSize: 25, fontWeight: 600, color: nhan ? MAU.bacHaNhat : MAU.bacHa }}>{bang}</div>
          </Hien>
        );
      })}
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {[0, 1, 2, 3].map((i) => {
          const k = interpolate(s, [1.0 + i * 0.6, 1.4 + i * 0.6], [0, 1], { ...kep, easing: EM });
          const a = X(i) + RONG + 5, y = T + H / 2;
          return <path key={i} d={`M${a} ${y}H${a + 28} m-10 -9 l10 9 l-10 9`} fill="none" stroke={MAU.bacHa} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" opacity={k} />;
        })}
        <path d={`M${X(3) + RONG / 2} ${T + H + 10} v46 q0 18 -18 18 H${X(2) + RONG / 2 + 18} q-18 0 -18 -18 v-42`} fill="none" stroke={MAU.bacHa} strokeWidth={4} strokeLinecap="round" strokeDasharray={net} strokeDashoffset={net * (1 - vong)} />
        <path d={`M${X(2) + RONG / 2 - 10} ${T + H + 24} l10 -11 l10 11`} fill="none" stroke={MAU.bacHa} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" opacity={vong > 0.9 ? 1 : 0} />
      </svg>
      <Hien luc={4.6} style={{ position: "absolute", left: X(1), width: X(4) + RONG - X(1), top: T + H + 92, textAlign: "center", fontSize: 32, fontWeight: 500, color: MAU.bacHa }}>
        Xếp xong báo lại chiều dài thật, để lần chia sau tốt hơn
      </Hien>
      <Hien luc={5.8} style={{ position: "absolute", left: 120, right: 120, top: 850, fontSize: 44, fontWeight: 600, lineHeight: 1.35, textWrap: "balance" }}>
        Tất cả chạy trên máy của xưởng. Tính toán không cần mạng, đơn hàng không gửi đi đâu.
      </Hien>
      {KHOI.map((_, i) => <Tieng key={i} ten="hien" luc={0.6 + i * 0.6} to={0.7} />)}
      <Tieng ten="luot" luc={4.2} to={0.7} />
    </AbsoluteFill>
  );
};

// Đội đo ngày 27/12/2026: máy 32 luồng, 10 phút mỗi đơn, chế độ mỗi bộ một chiều
const DO = [["dev3-105-pcs", 96.26], ["Z80252", 92.23], ["IN51", 91.73], ["282626", 91.6], ["44720", 91.32], ["54304", 90.35], ["PPJ-QJM-002", 89.4], ["232161", 88.66], ["V3207-BLUE", 87.3], ["228", 86.56], ["9968", 86.2]] as const;
const so = (x: number) => x.toFixed(2).replace(".", ",");

export const KetQuaDo: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: MAU.nen, fontFamily: CHU, color: MAU.chu }}>
      <div style={{ position: "absolute", left: 120, top: 100, width: 620 }}>
        <Hien style={{ fontSize: 70, fontWeight: 700, letterSpacing: "-0.025em", lineHeight: 1.18, textWrap: "balance" }}>11 đơn thật, đơn nào cũng dùng được trên 86% vải</Hien>
        <Hien luc={0.5} style={{ fontSize: 36, fontWeight: 500, color: MAU.chuPhu, lineHeight: 1.45, marginTop: 36 }}>Phần xanh là vải thành sản phẩm. Phần xám là vải bỏ đi.</Hien>
        <Hien luc={2.6} style={{ marginTop: 56 }}>
          <div style={{ fontSize: 36, fontWeight: 600 }}>Đơn 44720</div>
          <div style={{ fontSize: 128, fontWeight: 700, color: MAU.chinh, letterSpacing: "-0.04em", lineHeight: 1.1 }}>91,32%</div>
        </Hien>
        <Hien luc={0.8} style={{ fontSize: 28, fontWeight: 500, color: MAU.chuPhu, marginTop: 40, lineHeight: 1.45 }}>Máy 32 luồng, 10 phút mỗi đơn, chế độ mỗi bộ một chiều. Đơn của Ban Tổ chức.</Hien>
      </div>
      <div style={{ position: "absolute", left: 830, right: 120, top: 104 }}>
        {DO.map(([ten, hs], i) => {
          const luc = 0.4 + i * 0.12;
          const k = interpolate(f, [luc * fps, (luc + 0.9) * fps], [0, 1], { ...kep, easing: EM });
          const chinh = ten === "44720";
          return (
            <div key={ten} style={{ display: "grid", gridTemplateColumns: "230px 1fr 130px", alignItems: "center", height: 79, fontSize: 30, fontWeight: chinh ? 700 : 500 }}>
              <div>{ten}</div>
              <div style={{ height: 44, background: "#cfd8e3", borderRadius: 6, overflow: "hidden" }}>
                <div style={{ width: `${hs * k}%`, height: "100%", background: chinh ? MAU.chinh : "#5fa8a0" }} />
              </div>
              <div style={{ textAlign: "right", fontVariantNumeric: "tabular-nums", opacity: k }}>{so(hs)}%</div>
            </div>
          );
        })}
      </div>
      <Tieng ten="luot" luc={0.3} to={0.8} />
      <Tieng ten="giam" luc={2.6} />
    </AbsoluteFill>
  );
};

export const Ket: React.FC = () => (
  <AbsoluteFill style={dem}>
    <div style={{ position: "absolute", left: 120, top: 150 }}>
      {["Đỡ tốn vải.", "Cắt đúng đơn.", "Kiểm được ngay."].map((c, i) => (
        <Hien key={c} luc={0.2 + i * 0.5} style={{ fontSize: 112, fontWeight: 700, letterSpacing: "-0.03em", lineHeight: 1.16 }}>{c}</Hien>
      ))}
    </div>
    <Hien luc={1.9} style={{ position: "absolute", left: 120, top: 600 }}><SoDo rong={1680} tinh /></Hien>
    <Hien luc={2.3} style={{ position: "absolute", left: 120, top: 970, fontSize: 36, fontWeight: 500, color: MAU.chuPhuToi }}>Chia đơn và giác sơ đồ tự động. Nhóm KenKyuusha, IT Hackathon 2026.</Hien>
    <Tieng ten="ket" luc={0.2} />
  </AbsoluteFill>
);
