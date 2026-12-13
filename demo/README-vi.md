[English](README.md) · **Tiếng Việt**

# demo -- mô phỏng RCS / phản xạ thuần

Điện từ thuần trên thư viện `radarlab`: vật liệu, khí quyển, absorber nhiều lớp,
RCS mục tiêu chuẩn tắc và FDTD 2D. Không liên quan đến thiết kế flycam (xem
[`flycam-low-rcs`](../flycam-low-rcs/README.md)).

## Chạy

Từ thư mục gốc của project:

```powershell
python demo\demo.py materials
python demo\demo.py environment
python demo\demo.py absorber
python demo\demo.py rcs
python demo\demo.py fdtd
python demo\demo.py all        # chạy tất cả; fdtd chậm nhất
```

Mỗi phần in bảng thông số ra console và lưu một hình vào `demo/output/`.

## Các phần

### materials

Khảo sát thư viện vật liệu ở 10 GHz, 20 °C: eps/mu phức, tan δ, độ sâu da; đồ thị
độ sâu da kim loại theo tần số, eps của vật liệu tổn hao/tán sắc và ảnh hưởng
nhiệt độ.

![materials](output/demo_materials.png)

### environment

Khí quyển chuẩn ICAO, chiết suất vô tuyến Smith-Weintraub, phát hiện ống dẫn
sóng theo `M = N + 0.157h`, và ngân sách radar (SNR theo cự ly, 3 mức RCS).

![environment](output/demo_environment.png)

### absorber

Salisbury screen tại 10 GHz và chồng Jaumann 3 sheet cách nhau λ/4 sau khi tối
ưu bằng differential evolution; đồ thị suy hao phản xạ theo tần số ở 0° và 30°.

![absorber](output/demo_absorber.png)

### rcs

RCS 3D chuẩn tắc (cầu PEC theo chuỗi Mie, tấm phẳng PO, trụ ngang) và tiết diện
tán xạ 2D chính xác của trụ tròn (PEC và điện môi có mất mát).

![rcs](output/demo_rcs.png)

### fdtd

FDTD 2D TMz + CPML + nguồn sóng phẳng TF/SF: kiểm chứng với nghiệm trụ chính
xác, tấm nghiêng 30° (shaping) và tấm phủ vật liệu mất mát (coating).

![fdtd](output/demo_fdtd.png)

## Thông số chính

| Phần | Thông số |
|---|---|
| `materials` | f = 10 GHz, 20 °C; quét tần số 0.1-300 GHz; nhiệt độ -50..250 °C |
| `environment` | khí quyển ICAO 0-20 km; RH 0-100 %; duct với RH scale height 500 m; link budget 10 kW, 30 dBi, 10 GHz, mục tiêu 1 m², 1 MHz, NF 3 dB |
| `absorber` | Salisbury f0 = 10 GHz, sheet 377 Ω/sq; Jaumann 3 lớp sheet cách λ/4, dải 8-12 GHz, góc 0°/30°; tối ưu differential evolution |
| `rcs` | f = 10 GHz; cầu PEC ka = 0.01..31.6; trụ 2D a = λ/2 |
| `fdtd` | f0 = 10 GHz, dx = λ/25 = 1.2 mm, lưới 240×240, CPML 12 ô, 1200 bước, vòng đo r = λ, 180 điểm đo |

Lưu ý: số liệu vật liệu trong thư viện là giá trị đại diện, không phải dữ liệu đo.
