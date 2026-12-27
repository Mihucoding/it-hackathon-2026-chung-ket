import React from "react";
import { AbsoluteFill, Sequence, useVideoConfig } from "remotion";
import { CHU, Hien, MAU, Tieng } from "./chung";
import { CanhWeb, KhungWeb } from "./KhungWeb";

export const MoDon: React.FC = () => (
  <CanhWeb tieuDe="Bước 1. Mở đơn hàng" cau="Phần mềm đọc khổ vải, số lượng từng cỡ và vẽ lại từng mảnh rập để xem trước.">
    <KhungWeb clip="a_pieces" thoiGian={[[0.9, 0], [2.2, 33], [3.0, 50], [5.5, 78]]} may={[[0, 0.2, 0.2, 1.8], [2.0, 0.2, 0.2, 1.8], [3.1, 0.5, 0.5, 1]]} />
    <Tieng ten="bam" luc={2.05} />
  </CanhWeb>
);

export const BamChay: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <CanhWeb tieuDe="Bước 2. Bấm chạy, số vải giảm dần trước mắt" cau="Bản đầu tốn 818,5 m vải, bản cuối còn 671 m. Thấy đủ tốt thì dừng lúc nào cũng được."
      ghiChu="Quay thật 92 giây trên máy 4 nhân, tua nhanh hơn 8 lần">
      <Sequence durationInFrames={Math.round(1.5 * fps)} layout="none">
        <KhungWeb clip="b_click" thoiGian={[[0.2, 0], [1.4, 32]]} may={[[0, 0.5, 0.5, 1]]} />
      </Sequence>
      <Sequence from={Math.round(1.5 * fps)} layout="none">
        <KhungWeb clip="c_live" thoiGian={[[0, 0], [10.6, 318]]} may={[[0, 0.5, 0.5, 1], [1.4, 0.62, 0.2, 1.33], [5.4, 0.62, 0.2, 1.33], [6.8, 0.5, 0.5, 1]]} />
      </Sequence>
      <Tieng ten="bam" luc={1.15} />
      {[1.96, 2.78, 3.65, 5.41, 6.74, 8.53].map((x, i) => <Tieng key={x} ten="giam" luc={1.5 + x} to={i ? 0.45 : 0.9} />)}
    </CanhWeb>
  );
};

export const DocKetQua: React.FC = () => (
  <CanhWeb tieuDe="Bước 3. Đọc kết quả trên một màn hình" cau="Không phải mở nhiều cửa sổ. Nhìn từ trái qua phải, từ trên xuống dưới.">
    <KhungWeb clip="e_plans" thoiGian={[[0, 0]]}
      vung={[
        { x: 0.008, y: 0.075, w: 0.235, h: 0.9, tu: 0.9, den: 2.7 },
        { x: 0.247, y: 0.072, w: 0.745, h: 0.19, tu: 2.7, den: 4.5, nhan: "8 con số chính: vải, số bàn, thời gian", duoi: true },
        { x: 0.247, y: 0.268, w: 0.745, h: 0.112, tu: 4.5, den: 6.3, nhan: "Các phương án để so", duoi: true },
        { x: 0.247, y: 0.535, w: 0.745, h: 0.455, tu: 6.3, den: 8.6, nhan: "Hình cắt thật, kéo thả được" },
      ]} />
    <Hien luc={0.9} style={{ position: "absolute", left: 392, top: 60 }}><NhanDon /></Hien>
    {[0.9, 2.7, 4.5, 6.3].map((x) => <Tieng key={x} ten="hien" luc={x} to={0.8} />)}
  </CanhWeb>
);

/** Nhãn của cột trái, đặt ngoài vùng sáng vì cột cao gần hết khung. */
const NhanDon: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <Sequence durationInFrames={Math.round(2.6 * fps)} layout="none">
      <div style={{ background: MAU.chinh, color: "#fff", fontFamily: CHU, fontWeight: 600, fontSize: 32, padding: "8px 20px", borderRadius: 8, whiteSpace: "nowrap" }}>Nhập đơn và bấm chạy</div>
    </Sequence>
  );
};

export const ChonPhuongAn: React.FC = () => (
  <CanhWeb tieuDe="Bước 4. Chọn phương án hợp với xưởng" cau="Thêm 0,57 m vải mà bớt được 3 bàn trải, tính ra rẻ hơn 1,47 triệu đồng."
    ghiChu="Theo giá mẫu: 60.000 đ một mét vải, 500.000 đ một bàn">
    <KhungWeb clip="e_plans" thoiGian={[[0.8, 0], [2.4, 26], [3.2, 50]]} may={[[0, 0.5, 0.5, 1], [1.5, 0.45, 0.25, 1.95]]} />
    <Tieng ten="bam" luc={2.4} />
    <Tieng ten="dat_yeu_cau" luc={2.8} to={0.7} />
  </CanhWeb>
);

export const ChinhTay: React.FC = () => (
  <CanhWeb tieuDe="Chỉnh tay mà không sợ hỏng" cau="Đặt chồng lên nhau thì mảnh tự về chỗ cũ. Khóa mảnh ưng ý, máy xếp lại phần còn lại.">
    <KhungWeb clip="h_edit" thoiGian={[[0.6, 4], [1.4, 26], [2.7, 62], [2.9, 66], [4.1, 86], [6.1, 150], [6.8, 170], [7.5, 192], [8.3, 215]]}
      may={[[0, 0.5, 0.5, 1], [1.2, 0.635, 0.7, 1.36]]} />
    <Tieng ten="bam" luc={1.4} to={0.6} />
    <Tieng ten="loi" luc={2.9} />
    <Tieng ten="bam" luc={5.55} />
    <Tieng ten="bam" luc={6.75} />
    <Tieng ten="dat_yeu_cau" luc={7.55} to={0.7} />
  </CanhWeb>
);

export const BaoGia: React.FC = () => (
  <CanhWeb tieuDe="Vải lên giá, giá vốn đổi theo ngay" cau="Khách muốn giá thấp hơn thì biết liền còn thiếu bao nhiêu mỗi cái và phải mua vải giá nào."
    ghiChu="Giá vải trong hình là số thử">
    <KhungWeb clip="f_quote" thoiGian={[[0.4, 0], [1.3, 24], [1.7, 40], [2.4, 59], [4.6, 93], [5.4, 101], [6.6, 125], [7.2, 140]]} may={[[0, 0.5, 0.5, 1], [1.3, 0.5, 0.5, 1], [2.4, 0.52, 0.24, 1.6]]} />
    <Tieng ten="bam" luc={1.25} />
    <Tieng ten="luot" luc={2.6} to={0.6} />
    <Tieng ten="giam" luc={4.6} to={0.7} />
  </CanhWeb>
);

export const KiemDinh: React.FC = () => (
  <CanhWeb tieuDe="Lệch 0,05 mm cũng bị bắt" cau="Dời thử một mảnh là báo ngay chỗ chồng. Kiểm được cả file của phần mềm khác.">
    <KhungWeb clip="g_audit" thoiGian={[[0.4, 0], [1.2, 24], [1.9, 45], [3.0, 68], [3.4, 74], [5.8, 112], [6.6, 130], [7.0, 136], [7.6, 148]]} may={[[0, 0.5, 0.5, 1], [1.9, 0.5, 0.5, 1], [2.8, 0.625, 0.4, 1.32]]} />
    <Tieng ten="bam" luc={1.15} />
    <Tieng ten="bam" luc={3.0} />
    <Tieng ten="loi" luc={3.35} />
    <Tieng ten="bam" luc={6.65} />
    <Tieng ten="dat_yeu_cau" luc={6.95} />
  </CanhWeb>
);

const THEM = ["Đọc rập DXF của xưởng", "Canh cho sọc vải khớp nhau", "Tự né chỗ vải bị lỗi", "Chỉ chỗ nối vải khi hết cuộn", "Bớt quãng dao chạy không: ví dụ này giảm 54%", "Chia đơn theo nhiều cuộn, nhiều loại vải", "Nhận đơn từ phần mềm quản lý (ERP)"];

export const MoRong: React.FC = () => (
  <AbsoluteFill style={{ background: MAU.nen, fontFamily: CHU, color: MAU.chu }}>
    <Hien style={{ position: "absolute", left: 120, top: 70, fontSize: 78, fontWeight: 700, letterSpacing: "-0.025em" }}>Còn làm được thêm những việc này</Hien>
    <Hien luc={0.2} dy={50} style={{ position: "absolute", left: 120, top: 236 }}>
      <KhungWeb rong={1090} clip="i_dxf" thoiGian={[[0.6, 4], [1.2, 26], [2.4, 56], [4.2, 109], [5.4, 132], [6.2, 155]]} may={[[0, 0.5, 0.5, 1], [3.6, 0.5, 0.5, 1], [4.8, 0.64, 0.7, 1.55]]} />
    </Hien>
    <div style={{ position: "absolute", left: 1270, right: 90, top: 236, height: 613, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
      {THEM.map((c, i) => (
        <Hien key={c} luc={0.9 + i * 0.85} style={{ display: "flex", gap: 20, fontSize: 35, fontWeight: 600, lineHeight: 1.28 }}>
          <svg width={36} height={36} viewBox="0 0 24 24" style={{ flex: "none", marginTop: 5 }}><circle cx={12} cy={12} r={12} fill={MAU.chinh} /><path d="M6.8 12.4l3.4 3.4 7-7.4" fill="none" stroke="#fff" strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" /></svg>
          {c}
        </Hien>
      ))}
    </div>
    <Hien luc={0.6} style={{ position: "absolute", left: 120, top: 890, fontSize: 32, fontWeight: 500, color: MAU.chuPhu }}>Hình bên trái chạy trên rập mẫu có sẵn trong phần mềm.</Hien>
    {THEM.map((_, i) => <Tieng key={i} ten="hien" luc={0.9 + i * 0.85} to={0.6} />)}
    <Tieng ten="bam" luc={2.35} to={0.6} />
  </AbsoluteFill>
);
