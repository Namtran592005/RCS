[English](README.md) · **Tiếng Việt**

# flycam low RCS

Thiết kế concept flycam quad ~250 g với vỏ RCS thấp: planform superellipse
p = 1.3, tiết diện thấu kính, skin danh nghĩa 1.2 mm; camera trên gymbal 3 trục.
Tay đòn cố định vì vỏ RCS bao quanh khung nên không còn chỗ cho cơ cấu gập.

![drone 250 g](output/drone_250g.png)

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `cad/drone_250g.py` | lắp ráp đầy đủ: `drone_250g`, `drone_250g_open` |
| `cad/drone_low_rcs.py` | chỉ phần vỏ RCS thấp: `drone_low_rcs` |
| `cad/build.ps1` | dựng mô hình và in link viewer |
| `drone_demo.py` | bài test thiết kế: `shell` (vật liệu vỏ) và `altitude` (cự ly phát hiện) |
| `output/` | ảnh render và biểu đồ |

## Chạy CAD

Cần `.cad-venv` ở thư mục gốc (Python 3.13 với `cad[build123d]`):

```powershell
pwsh -File flycam-low-rcs\cad\build.ps1
pwsh -File flycam-low-rcs\cad\build.ps1 -Model flycam-low-rcs\cad\drone_low_rcs.py
```

## Chạy bài test thiết kế

```powershell
python flycam-low-rcs\drone_demo.py shell
python flycam-low-rcs\drone_demo.py altitude
python flycam-low-rcs\drone_demo.py all
```

Kết quả lưu vào `flycam-low-rcs/output/`.

## Kích thước, khối lượng

- Lắp ráp: **177.4 × 121 × 63 mm**; vỏ **150 × 95 × 28 mm**, skin 1.2 mm danh nghĩa.
- Khối lượng dự kiến ~159 g cơ bản; với pin 4S 650 mAh, camera HD và GPS khoảng 200 g
  (dưới 250 g).

## Thiết kế

- **Shaping**: superellipse p = 1.3, tiết diện thấu kính, không có góc 90°, nên
  phản xạ gương đi lên/xuống thay vì quay về radar. FDTD 2D tại 10 GHz (cùng bề
  rộng): chữ nhật -4.8 dB m, ellipse -7.1 dB m, p = 1.35 -15.2 dB m, p = 1.2 -23.3 dB m.
- **Tay đòn cố định**, motor ở góc chéo 123 mm; 4 cánh 2.5". Vỏ che khung, điện tử, pin.
- **Gymbal 3 trục** dưới mũi: yaw (trục đứng) → roll (trục quang học) → pitch
  (trục ngang). Pitch quay **180° (±90°)** mà không chạm vỏ (khoảng hở nhỏ nhất
  2.24 mm), thêm ±90° yaw và ±45° roll.
- **Anten có đế xuyên vỏ**: VTX ở đuôi, 2 anten RX qua lỗ hông sau, pigtail nối từ board.
- **Lớp phủ hấp thụ**: sơn graphite (hoặc bút chì mềm) ~377 Ω/sq + foam EVA
  13.3 mm (5.8 GHz) / 7.7 mm (10 GHz) + băng keo đồng làm mặt phản xạ.
  Băng keo đồng là vật dẫn nên chỉ dùng được ở lớp đáy.
- **Bền hơn**: phủ 50 µm polyurethane trong lên graphite (mất ~0.8 dB) hoặc
  carbon veil ~500 Ω/sq + epoxy 100 µm.

## Kết quả vật liệu vỏ (5.8 GHz, foam 13.3 mm, đế PEC)

| Lớp ngoài | 0° | 30° | 45° |
|---|---:|---:|---:|
| Sơn graphite 377 Ω/sq (hiện tại) | 21.1 | 22.5 | 13.4 dB |
| Graphite + 50 µm PU clearcoat | 20.3 | 22.7 | 13.6 dB |
| Bút chì mềm 500 Ω/sq | 15.3 | 22.9 | 16.3 dB |
| Carbon veil 500 Ω/sq + epoxy | 14.7 | 23.4 | 17.7 dB |
| Băng keo đồng ở lớp ngoài | 0.0 | 0.0 | 0.0 dB |

## Hình

| Vỏ | Bên trong |
|---|---|
| ![shell](output/drone_low_rcs.png) | ![open](output/drone_250g_open.png) |

| Vật liệu vỏ | Phủ sóng radar |
|---|---|
| ![shell study](output/demo_drone_shell.png) | ![altitude](output/demo_altitude_radar.png) |

Mô hình là concept: chưa có dung sai, chi tiết ổ bi/dây tín hiệu của gymbal, hay
động học thực.
