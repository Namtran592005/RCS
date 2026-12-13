[English](README.md) · **Tiếng Việt**

# RCS

Sandbox mô phỏng radar / RF chạy trên máy tính: thư viện `radarlab` (vật liệu,
khí quyển, absorber nhiều lớp, RCS 2D/3D, FDTD 2D) và **hai demo độc lập**.

> Công cụ học tập và so sánh tương đối. Số liệu vật liệu trong thư viện là giá
> trị đại diện, không phải dữ liệu đo.

## Hai demo

### `demo/` -- phản xạ / RCS thuần

Điện từ thuần: vật liệu, khí quyển, absorber, RCS mục tiêu chuẩn tắc, FDTD 2D.
Chạy `python demo\demo.py <phần>`; mô tả đầy đủ và thông số ở
[demo/README.md](demo/README.md).

| Phần | Nội dung | Biểu đồ |
|---|---|---|
| `materials` | eps/mu, tổn hao, độ sâu da theo tần số và nhiệt độ | ![](demo/output/demo_materials.png) |
| `environment` | khí quyển, chiết suất, ống dẫn sóng, link budget | ![](demo/output/demo_environment.png) |
| `absorber` | Salisbury 10 GHz, Jaumann 3 sheet tối ưu | ![](demo/output/demo_absorber.png) |
| `rcs` | cầu Mie, tấm PO, trụ 2D chính xác | ![](demo/output/demo_rcs.png) |
| `fdtd` | FDTD 2D kiểm chứng + shaping + coating | ![](demo/output/demo_fdtd.png) |

### `flycam-low-rcs/` -- thiết kế flycam RCS thấp

Vỏ RCS thấp, CAD 3D, render, và bài test vật liệu vỏ / cự ly phát hiện radar.
Chạy `python flycam-low-rcs\drone_demo.py shell`; chi tiết ở
[flycam-low-rcs/README.md](flycam-low-rcs/README.md).

<p align="center">
  <img src="flycam-low-rcs/output/drone_250g.png" width="32%" alt="flycam RCS thấp">
  <img src="flycam-low-rcs/output/drone_250g_open.png" width="32%" alt="flycam bỏ vỏ">
  <img src="flycam-low-rcs/output/drone_low_rcs.png" width="32%" alt="vỏ flycam">
</p>

### `drone-low-rcs/` -- cánh bằng tầm xa

Vỏ cánh bằng UAV, một động cơ ở đuôi, kèm bài phân tích radar / IR. Chạy
`python drone-low-rcs\radar_study.py rain`; chi tiết ở
[drone-low-rcs/README-vi.md](drone-low-rcs/README-vi.md).


<p align="center">
  <img src="drone-low-rcs/output/flying_wing.png" width="32%" alt="drone cánh bằng">
  <img src="drone-low-rcs/output/flying_wing_top.png" width="32%" alt="planform cánh bằng">
  <img src="drone-low-rcs/output/flying_wing_side.png" width="32%" alt="cạnh cánh bằng">
</p>

## Thư viện `radarlab`

| Module | Nội dung |
|---|---|
| `materials.py` | kim loại, điện môi, vật liệu từ mềm, RAM; eps/mu theo tần số và nhiệt độ |
| `environment.py` | khí quyển chuẩn, chiết suất vô tuyến, ống dẫn sóng, ngân sách radar |
| `absorber.py` | giải đường truyền nhiều lớp, Salisbury, Jaumann, tối ưu độ dày/sheet |
| `rcs2d.py` | nghiệm chính xác tán xạ trụ tròn 2D (PEC và điện môi có mất mát) |
| `rcs3d.py` | cầu PEC (Mie), tấm phẳng (PO), trụ ngang (PO) |
| `po.py` | quang học vật lý trên mesh tam giác: RCS 3D của hình CAD thật |
| `ir.py` | Planck theo dải, plume trộn khí, suy hao IR và cự ly phát hiện |
| `fdtd.py` | FDTD 2D TMz + CPML + nguồn sóng phẳng TF/SF |

## Cấu trúc

```
RCS/
  radarlab/          # thư viện mô phỏng
  tests/             # 34 test pytest
  demo/              # demo RCS thuần: demo.py, output/, README.md
  flycam-low-rcs/    # flycam: drone_demo.py, cad/, output/, README.md
  drone-low-rcs/     # cánh bằng: CAD flying_wing.py, radar_study.py, output/, README.md
```

## Cài đặt

Cần Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Chạy test:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Ghi chú

Vật lý giảm RCS là kiến thức công khai trong điện từ học và kỹ thuật radar; không
có "bí mật" nào ở đây. Sandbox này để bạn tự thử và hiểu trade-off giữa dải tần,
góc tới, độ dày, khối lượng và hiệu năng.

## Giấy phép

Copyright (c) 2026 Namtran592005.

GNU General Public License v3.0 - xem [LICENSE](LICENSE).
