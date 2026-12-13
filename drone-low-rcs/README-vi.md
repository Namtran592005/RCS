[English](README.md) · **Tiếng Việt**

# drone low RCS

Concept drone cánh bằng UAV, một động cơ phản lực ở đuôi. CAD chỉ vẽ phần
vỏ khí động bên ngoài; bài phân tích radar/IR là những gì sandbox có thể nói
một cách trung thực về khả năng sống sót của nó.

![cánh bằng](output/flying_wing.png)

## CAD

| Đường dẫn | Nội dung |
|---|---|
| `cad/flying_wing.py` | vỏ: thân cánh pha trộn, cửa hút dorsal, thân động cơ, ống xả che khuất |
| `cad/build.ps1` | dựng mô hình và in link viewer |
| `output/flying_wing.png` | render phối cảnh |
| `output/flying_wing_top.png` | hình chiếu bằng (planform) |
| `output/flying_wing_side.png` | hình chiếu cạnh |

Kích thước dựng được: **dài 12.5 m × sải 18.9 m × dày 1.9 m**. Mô hình CAD dùng mm (12.5 m = 12500 mm); tham số trong script viết
bằng mét và được quy đổi.

Cần `.cad-venv` ở thư mục gốc (Python 3.13 với `cad[build123d]`):

```powershell
pwsh -File drone-low-rcs\cad\build.ps1
```

## Thiết kế

- **Cánh bằng pha trộn**: không có chỗ tiếp giáp thân/cánh, không có đuôi đứng,
  nên không có gương phản xạ góc cổ điển.
- **Planform cranked-kite**: mép trước quét ~48° trong và ~39° ngoài; mép sau
  quét tới.
- **Thân động cơ dài**: thân trung tâm kéo dài qua mép sau cánh tới ống xả, vì
  chứa cả một động cơ phản lực.
- **Cửa hút dorsal** trên đỉnh thân động cơ, che mặt quạt khỏi mặt đất.
- **Ống xả che khuất** ở đuôi, nằm trên mặt phẳng cánh và dẹp, để cảm biến IR dưới
  đất chỉ thấy mặt dưới cánh chứ không thấy loa xả.
- **Cửa sổ cảm biến** trên mặt trên mũi.
- Absorber: cùng bộ graphite / EVA / băng keo đồng như flycam (xem
  [`flycam-low-rcs`](../flycam-low-rcs/README.md)), mép trước và môi cửa hút lót RAM.

## Bài phân tích radar / IR

```powershell
python drone-low-rcs\radar_study.py rain
python drone-low-rcs\radar_study.py altitude
python drone-low-rcs\radar_study.py ir
python drone-low-rcs\radar_study.py all
```

Biểu đồ lưu vào `drone-low-rcs/output/`.

### Thông số

| Hạng mục | Giá trị |
|---|---|
| Radar khảo sát | X-band fighter AESA: 10 kW, 35 dBi, 10 GHz, B_eff 1 kHz, NF 4 dB, L 6 dB |
| Radar tầm xa | 1 MW, 40 dBi, 10 GHz, B_eff 1 kHz, NF 4 dB, L 6 dB |
| Cự ly | 200 km, ngưỡng SNR 13 dB |
| Mưa | ITU-R P.838 tại 10 GHz, H pol (`k = 0.0122`, `alpha = 1.257`), lớp mưa 0-4 km, khí quyển 0.008 dB/km |
| RCS mục tiêu | 0.01 m² là mục tiêu thiết kế (dải 0.001-0.1 m²), là giả định chứ không phải RCS tính ra |
| Chân trời | Trái đất 4/3, bán kính 6371 km |
| IR | MWIR 3-5 µm, LWIR 8-12 µm, Planck grey body; plume 900 K ở loa, mixing length 3 m |

### Kết quả

RCS cần thiết để phát hiện ở 200 km (dBsm):

| Mưa [mm/h] | gamma [dB/km] | Fighter AESA | Tầm xa |
|---:|---:|---:|---:|
| 0 | 0.000 | 17.1 | -12.9 |
| 1 | 0.012 | 21.0 | -9.0 |
| 5 | 0.092 | 46.6 | 16.6 |
| 10 | 0.220 | 87.6 | 57.6 |
| 25 | 0.698 | 240.3 | 210.3 |
| 50 | 1.667 | 550.5 | 520.5 |

- Với mục tiêu 0.01 m², biên an toàn khoảng **+37 dB** trước radar fighter và
  khoảng **+7 dB** trước radar tầm xa trong không khí khô; mưa chỉ làm biên tăng
  ở X-band (suy hao giúp mục tiêu, nhưng cũng giết datalink của chính drone).
- Độ cao: radar dưới đất cần drone ở trên **2.35 km** để thấy được ở 200 km;
  dưới đó chính độ cong Trái đất che nó. Phía trên, biên giữ 35-38 dB từ 0.1 km
  tới 15 km.
- Ban đêm không đổi gì với radar. Với IR, nền trời đêm (~250 K) lạnh hơn mốc
  290 K nên tương phản cao hơn chút, nhưng ống xả đã che thì thấy da cánh
  (293 K, +0.5 dB MWIR) thay vì loa xả (900 K, +35 dB).
- Plume nguội nhanh: 900 K ở loa, 514 K ở 3 m, 312 K ở 10 m. Suy hao khí quyển IR
  (0.2 dB/km) đã là 40 dB ở 200 km, nên IR là mối đe dọa tầm gần; giải pháp thiết
  kế là che khuất và trộn khí, không phải tăng tầm. Với cảm biến điểm (NETD
  100 mK, IFOV 2 mrad, 0.1 dB/km, nền trời đêm), cự ly phát hiện biểu kiến là
  43 km cho loa xả lộ, 57 km cho plume nhìn thấy và 11 km khi chỉ thấy da cánh
  (đã che).

### RCS 3D bằng PO trên mesh CAD

`rcs_study.py` chạy quang học vật lý trên vỏ CAD đã tessellate - quét góc 3D thật
của hình dạng thực, không phải công thức chuẩn tắc. Mesh được xuất từ môi trường CAD:

```powershell
.cad-venv\\Scripts\\python.exe drone-low-rcs\\cad\\export_mesh.py
python drone-low-rcs\\rcs_study.py
```

Mesh có 3590 tam giác (tessellation 5 mm). PO monostatic tại 10 GHz:

| Hướng | RCS |
|---|---|
| Mũi (0°) | 46.3 dBsm (glint gương) |
| Cung trước ±30°, trung vị | -4.4 dBsm (0.36 m²) |
| Ngang hông (90°) | 33.4 dBsm |
| Toàn hướng, trung vị | -4.4 dBsm |
| Toàn hướng, nhỏ nhất | -31.5 dBsm |

Trung vị cung trước (0.36 m²) cao hơn mục tiêu thiết kế 0.01 m²: PO trên hình PEC
sạch không có RAM, không có xử lý mép, và các glint đúng hướng gương chi phối. Đây
chính là phần khoảng trống mà absorber và căn chỉnh mép phải lấp - sandbox đo được
khoảng trống đó, không chứng minh được con số cuối cùng.

![PO aspect sweep](output/rcs_aspect.png)

### Ngân sách tàng hình: hạ RCS được đến đâu?

`stealth_study.py` đổi các mốc RCS thành cự ly phát hiện. Cự ly tỉ lệ với căn bậc
4 của RCS, nên giảm cự ly rất đắt:

| Radar | RCS để phát hiện ở 1 km | RCS để phát hiện ở 2 km |
|---|---:|---:|
| X-band fighter AESA | -77.5 dBsm | -65.5 dBsm |
| X-band tầm xa (1 MW) | -107.5 dBsm | -95.5 dBsm |
| Radar chống drone tầm ngắn (10 W, 20 dBi) | -18.5 dBsm | -6.5 dBsm |

Ngân sách xử lý thực tế:

| Biện pháp | dRCS | Cơ sở |
|---|---:|---|
| Nền PO, cung trước | -4.4 dBsm | tính (`rcs_study.py`) |
| RAM: sheet 377 Ω + EVA 7.7 mm trên đồng | -21.3 dB | tính (`radarlab.absorber`) |
| Căn chỉnh mép planform | -8 dB | giả định |
| Mép sau răng cưa / hấp thụ | -4 dB | giả định |
| Cửa hút S-duct + ống xả che | -8 dB | giả định |
| Xử lý khe, anten, dòng mặt | -6 dB | giả định |
| **Tổng** | **-51.7 dBsm** (6.8e-6 m²) | |

Cự ly phát hiện với RCS đó:

| Radar | Cự ly |
|---|---:|
| X-band fighter AESA | 4.4 km |
| X-band tầm xa | 24.9 km |
| Radar chống drone tầm ngắn | 0.15 km |

Vậy với radar X-band mạnh, drone chỉ xuống dưới mức 1-2 km nếu radar nhỏ: đạt
1-2 km trước radar fighter cần thêm 14 dB (2 km) hoặc 26 dB (1 km) dưới ngân sách
đầy đủ - vượt mọi máy bay đã biết. Xuống 1-2 km trước radar thật không chỉ là bài
toán RCS: cần gây nhiễu, che khuất địa hình, hoặc bay dưới chân trời (41 km ở độ
cao 100 m).

![stealth range](output/stealth_range.png)

### Giới hạn

Sandbox không có bộ giải RCS 3D đầy đủ: RCS của khung là mục tiêu đặt ra, không
tính ra ở đây. Các công cụ vật liệu và 2D trong `radarlab` kiểm tra được bộ RAM và
shaping planform, nhưng con số thật cần bộ giải EM 3D hoặc đo đạc. Suy hao mưa là
xấp xỉ ITU-R một tần số; mô hình IR là tương phản grey-body theo dải, không có mô
hình cảm biến hay nền. Hãy coi các bảng là ước lượng kỹ thuật.

## Hình

| Planform | Cạnh |
|---|---|
| ![top](output/flying_wing_top.png) | ![side](output/flying_wing_side.png) |

| Mưa ở 200 km | Biên theo độ cao | Chữ ký IR |
|---|---|---|
| ![rain](output/rain_200km.png) | ![altitude](output/altitude_margin.png) | ![ir](output/ir_signature.png) |

### Khí quyển thực 0.2-20 km, dải 100 m-200 km

`coverage` dùng hồ sơ ISA (nhiệt độ, áp suất, mật độ từng độ cao) và quét toàn
dải cự ly, có tô vùng ngoài chân trời vô tuyến:

- ISA tại 0.2 / 5 / 20 km: 13.7 / -17.5 / -56.5 °C, 989 / 540 / 55 hPa,
  mật độ 0.981 / 0.601 / 0.072 so với mực biển.
- Cự ly phát hiện của radar fighter X-band (SNR 13 dB):

| Độ cao | RCS cung trước PO (0.36 m²) | Mục tiêu thiết kế (0.01 m²) | Mục tiêu, mưa 10 mm/h |
|---:|---:|---:|---:|
| 0.2 km | 56.9 km (chân trời) | 26.8 km | 17.4 km |
| 5 km | 64.5 km | 26.9 km | 18.5 km |
| 20 km | 65.9 km | 27.2 km | 24.1 km |

Không khí loãng trên cao hầu như không đổi cự ly X-band (số hạng R⁴ chi phối),
trong khi mưa cắt đi một phần ba. Chân trời giới hạn mục tiêu thấp: ở 0.2 km
chân trời vô tuyến là 58 km, nên radar mặt đất không bao giờ thấy drone ở 200 km
khi dưới ~2.4 km.

![coverage](output/coverage_map.png)

### IR theo độ cao

Cự ly phát hiện MWIR với hồ sơ ISA, suy hao phân tử (thang 8 km) và aerosol
(2 km), nền trời đêm 250 K:

| Độ cao | Loa xả 900 K, 0.5 m² | Plume 3 m, 2 m² | Da cánh đã che 293 K, 5 m² |
|---:|---:|---:|---:|
| 0.2 km | 94.6 km | 62.4 km | 13.9 km |
| 5 km | 121.4 km | 73.7 km | 13.9 km |
| 20 km | 184.0 km | 94.6 km | 15.2 km |

Không khí loãng và lạnh trên cao làm nguồn nóng lộ ra dễ thấy hơn nhiều; trường
hợp đã che giữ 14-15 km vì da cánh gần nhiệt độ môi trường. Đó chính là lý do
IR để che ống xả sau cánh.

![ir altitude](output/ir_altitude.png)
