# Hướng dẫn dựng Dashboard Power BI (bản gọn `t3`)

Toàn bộ dữ liệu 24 tháng đã được block `export_parquet` xuất ra thư mục `data/export_parquet/` (14 file Parquet nén ZSTD, tổng chỉ **~6,9 MB**), giúp Power BI Desktop nạp trong vài giây và trả lời đủ cả **14 câu BQ01–BQ14**.

---

## 1. Danh sách file nạp vào Power BI (`Get Data → Parquet`)

| File Parquet | Số dòng | Dung lượng | Dùng cho |
|---|---:|---:|---|
| `cube_taxi_trip.parquet` | 34.387 | 2,2 MB | **BQ01, BQ02, BQ03, BQ07 (borough), BQ08, BQ09, BQ10, BQ11, BQ13 (tháng), BQ14** + trang demo OLAP `ROLLUP`/`CUBE` |
| `pbi_daily.parquet` | 228.336 | 2,8 MB | **BQ01** (số chuyến, hành khách theo ngày), **BQ02** (doanh thu borough × Vendor theo ngày, giờ) |
| `pbi_hourly.parquet` | 61.569 | 442 KB | **BQ04** (khung giờ & thứ đón/trả), **BQ13** (xu hướng doanh thu theo giờ) |
| `pbi_trip_profile.parquet` | 340 | 5 KB | **BQ05** (nhóm khách × Rate Code × khoảng cách) |
| `pbi_od_routes.parquet` | 105.023 | 907 KB | **BQ06** (Top N tuyến `zone đón → zone trả`) |
| `pbi_zone_map.parquet` | 682 | 9 KB | **BQ07** (top zone), **BQ12** (bản đồ đón/trả theo 263 zone + ngoài bản đồ) |
| `dim_location.parquet`, `dim_location_geometry.parquet` | 266 / 263 | 644 KB | Tên zone/borough, tọa độ `centroid_lat`/`centroid_lon`, cờ `has_geometry` |
| `dim_date.parquet`, `dim_time.parquet`, `dim_vendor.parquet`, `dim_rate_code.parquet`, `dim_payment_type.parquet`, `dim_trip_profile.parquet` | 5–1.441 | 22 KB | Bảng chiều tra tên và lọc |

> **Quy tắc bắt buộc khi dùng `cube_taxi_trip` trên các trang báo cáo thường:**
> Vì `cube_taxi_trip` chứa sẵn các dòng tổng `ROLLUP` (`All`/`Year`/`Quarter`/`Month`) và `CUBE` (`'ALL'`), trong Power Query hãy **nhân đôi (Duplicate)** `cube_taxi_trip` thành một bảng `cube_monthly_detail` và lọc:
> - `time_level = "Month"`
> - `borough_name <> "ALL"`, `vendor_label <> "ALL"`, `payment_type_name <> "ALL"`, `rate_code_name <> "ALL"`
>
> Khi đó Power BI tự cộng dồn đúng từ cấp tháng lên Quý/Năm/Tổng mà **không bao giờ bị cộng đúp dòng `ALL`**. Bảng `cube_taxi_trip` gốc giữ nguyên để trình diễn trực tiếp `ROLLUP`/`CUBE` ở Trang 6 (OLAP Demo).

---

## 2. Thiết lập quan hệ trong Model View

- `pbi_daily[full_date]` (`*`) → `dim_date[full_date]` (`1`)
- `pbi_trip_profile[trip_profile_key]` (`*`) → `dim_trip_profile[trip_profile_key]` (`1`)
- `pbi_trip_profile[rate_code_key]` (`*`) → `dim_rate_code[rate_code_key]` (`1`)
- `pbi_zone_map[location_key]` (`*`) → `dim_location[location_key]` (`1`)
- `dim_location_geometry[location_key]` (`1`) ↔ `dim_location[location_key]` (`1`)
- `pbi_od_routes[pickup_location_key]` (`*`) → `dim_location[location_key]` (`1`, active)
- *(Để hiện tên zone trả cho BQ06 không cần `USERELATIONSHIP`)*: tạo bảng sao `dim_location_dropoff` trong Power Query (Duplicate từ `dim_location`) và nối `pbi_od_routes[dropoff_location_key]` (`*`) → `dim_location_dropoff[location_key]` (`1`).
- `cube_monthly_detail[month_date]` (`*`) → `dim_date[full_date]` (`1`): cột `month_date = #date([calendar_year], [month_number], 1)` (kiểu Date) tạo trong Power Query. `dim_date` lọc bỏ dòng Missing (`date_key <> 0`, ngày trống) và được đánh dấu là bảng ngày (Mark as date table), nên `MoM`/`YoY` dùng `DATEADD(dim_date[full_date], …)` và trục thời gian của biểu đồ phải lấy từ `dim_date`.

---

## 3. Bộ DAX Measures cốt lõi

Mọi tỷ lệ/trung bình đều viết bằng `DIVIDE(SUM(tử số), SUM(mẫu số))` theo đúng mục 6.5 báo cáo:

```dax
// --- Nhóm Tổng quan & Doanh thu (trên cube_monthly_detail) ---
Số chuyến = SUM(cube_monthly_detail[recorded_trip_count])
Số chuyến hợp lệ = SUM(cube_monthly_detail[valid_trip_count])
Số hành khách = SUM(cube_monthly_detail[passenger_sum])
Doanh thu = SUM(cube_monthly_detail[revenue_amount])
Doanh thu mỗi chuyến = DIVIDE([Doanh thu], SUM(cube_monthly_detail[revenue_eligible_count]))
Tiền âm = SUM(cube_monthly_detail[negative_amount])

Độ phủ doanh thu (%) = 100 * DIVIDE(SUM(cube_monthly_detail[revenue_eligible_count]), [Số chuyến])
Độ phủ số khách (%)  = 100 * DIVIDE(SUM(cube_monthly_detail[passenger_eligible_count]), [Số chuyến hợp lệ])
Tỷ lệ không hợp lệ (%) = 100 * DIVIDE([Số chuyến] - [Số chuyến hợp lệ], [Số chuyến])
Tỷ lệ Flex Fare (%)  = 100 * DIVIDE(SUM(cube_monthly_detail[flex_fare_count]), [Số chuyến])

// --- Nhóm theo ngày, giờ (trên pbi_daily, BQ01 & BQ02) ---
// Bảng cube chỉ xuống tới tháng, nên biểu đồ theo ngày/giờ phải dùng 4 measure này.
Số chuyến theo ngày = SUM(pbi_daily[recorded_trip_count])
Số hành khách theo ngày = SUM(pbi_daily[passenger_sum])
Doanh thu theo ngày = SUM(pbi_daily[revenue_amount])
Doanh thu mỗi chuyến theo ngày = DIVIDE(SUM(pbi_daily[revenue_amount]), SUM(pbi_daily[revenue_eligible_count]))

// --- Nhóm Tốc độ & Tip (BQ08) ---
Tốc độ TB (mph) = DIVIDE(SUM(cube_monthly_detail[speed_sum]), SUM(cube_monthly_detail[speed_eligible_count]))
Tip % TB = DIVIDE(SUM(cube_monthly_detail[tip_pct_sum]), SUM(cube_monthly_detail[tip_eligible_count]))
Tip % (tổng/tổng) = 100 * DIVIDE(SUM(cube_monthly_detail[tip_amount_tip_sum]), SUM(cube_monthly_detail[fare_amount_tip_sum]))

// --- Nhóm MoM / YoY & Phân rã doanh thu (BQ09, BQ10, BQ11) ---
Doanh thu tháng trước = CALCULATE([Doanh thu], DATEADD(dim_date[full_date], -1, MONTH))
Doanh thu cùng kỳ năm trước = CALCULATE([Doanh thu], DATEADD(dim_date[full_date], -1, YEAR))
MoM % Doanh thu = 100 * DIVIDE([Doanh thu] - [Doanh thu tháng trước], [Doanh thu tháng trước])
YoY % Doanh thu = 100 * DIVIDE([Doanh thu] - [Doanh thu cùng kỳ năm trước], [Doanh thu cùng kỳ năm trước])

E_volume =
VAR N1 = SUM(cube_monthly_detail[revenue_eligible_count])
VAR N0 = CALCULATE(SUM(cube_monthly_detail[revenue_eligible_count]), DATEADD(dim_date[full_date], -1, MONTH))
VAR A0 = DIVIDE([Doanh thu tháng trước], N0)
RETURN (N1 - N0) * A0

E_amount =
VAR N1 = SUM(cube_monthly_detail[revenue_eligible_count])
VAR A1 = [Doanh thu mỗi chuyến]
VAR N0 = CALCULATE(SUM(cube_monthly_detail[revenue_eligible_count]), DATEADD(dim_date[full_date], -1, MONTH))
VAR A0 = DIVIDE([Doanh thu tháng trước], N0)
RETURN N1 * (A1 - A0)

Tỷ trọng Residual trong ΔA (%) =
VAR N1 = SUM(cube_monthly_detail[revenue_eligible_count])
VAR N0 = CALCULATE(SUM(cube_monthly_detail[revenue_eligible_count]), DATEADD(dim_date[full_date], -1, MONTH))
VAR Res1 = DIVIDE(SUM(cube_monthly_detail[revenue_residual]), N1)
VAR Res0 = DIVIDE(CALCULATE(SUM(cube_monthly_detail[revenue_residual]), DATEADD(dim_date[full_date], -1, MONTH)), N0)
VAR dA = [Doanh thu mỗi chuyến] - DIVIDE([Doanh thu tháng trước], N0)
RETURN 100 * DIVIDE(Res1 - Res0, dA)

// --- Nhóm Bản đồ & Tuyến (pbi_zone_map, pbi_od_routes) ---
Lượt đón bản đồ = CALCULATE(SUM(pbi_zone_map[pickup_count]), dim_location[has_geometry] = 1)
Lượt đón ngoài bản đồ = CALCULATE(SUM(pbi_zone_map[pickup_count]), dim_location[has_geometry] = 0)
Số chuyến tuyến = SUM(pbi_od_routes[valid_trip_count])
Tỷ trọng tuyến (%) = 100 * DIVIDE([Số chuyến tuyến], CALCULATE([Số chuyến tuyến], ALL(dim_location), ALL(dim_location_dropoff)))
```

---

## 4. Bố cục 7 trang Dashboard (phủ đủ BQ01–BQ14)

| Trang | Tiêu đề | Câu BQ | Visual chính |
|---|---|---|---|
| **Trang 1** | Tổng quan & Tăng trưởng | BQ01 (tháng, năm), BQ11 | 5 Card KPI (`Số chuyến`, `Hành khách`, `Doanh thu`, `Doanh thu/chuyến`, `Độ phủ số khách`), biểu đồ đường doanh thu & số chuyến theo tháng, bảng `MoM %` & `YoY %` (ghi chú phí CBD từ 01/2025). |
| **Trang 2** | Doanh thu theo Borough, Vendor & Giờ | BQ02, BQ07, BQ13 | Cột xếp chồng doanh thu theo `borough_name` × `vendor_label` (CMT/VTS), Top 10 Zone theo doanh thu (`pbi_zone_map`), matrix doanh thu tháng × borough, biểu đồ đường xu hướng doanh thu theo `hour_number` (`pbi_hourly`, lọc `event_type = "Pickup"`). |
| **Trang 3** | Thanh toán, Tốc độ & Tip | BQ03, BQ08 | Cột 100% tỷ trọng `payment_type_name` theo `borough_name` và theo tháng, 2 biểu đồ cột ngang `Tốc độ TB (mph)` và `Tip % TB` theo `rate_code_name`. |
| **Trang 4** | Hành vi đón/trả, Trip Profile & Tuyến | BQ04, BQ05, BQ06 | Matrix nhiệt `day_of_week_name` × `time_period` (`pbi_hourly`, slicer `Pickup`/`Drop-off` tách riêng), cột lượt đón/trả theo tháng, cột nhóm `passenger_group` × `distance_band` (`pbi_trip_profile`, slicer Rate Code), bảng Top 10 tuyến (`pbi_od_routes`). |
| **Trang 5** | Bản đồ & Phân rã Doanh thu + Chất lượng | BQ09, BQ10, BQ12, BQ14 | 2 map chấm tròn (lượt đón, lượt trả) dùng `centroid_lat`/`centroid_lon` (`pbi_zone_map` + card `Lượt đón ngoài bản đồ`), bảng so sánh T5 vs T6 + `E_volume`/`E_amount`/`Tỷ trọng Residual`, biểu đồ `Tỷ lệ không hợp lệ %` và `Tỷ lệ Flex Fare %` năm 2024 vs 2025. |
| **Trang 6** | Demo OLAP Cube (`ROLLUP` × `CUBE`) | Trình diễn OLAP | Slicer `time_level`, `borough_name`, `vendor_label`, `payment_type_name`, `rate_code_name` đọc thẳng từ `cube_taxi_trip` gốc để minh họa thao tác Roll-up / Drill-down / Slice / Dice với giảng viên. |
| **Trang 7** | Theo ngày & giờ | BQ01 (ngày), BQ02 (ngày, giờ) | Đường số chuyến và hành khách theo ngày, matrix drill-down Năm → Tháng → Ngày, matrix borough × Vendor và đường doanh thu theo giờ; 3 slicer Tháng, Ngày, Giờ đón (đều đọc từ `pbi_daily`). |

---

## 5. Bảng số đối chiếu nhanh sau khi dựng xong Power BI

Dùng các số chuẩn dưới đây để kiểm tra ngay trong Power BI (nếu khớp 100% nghĩa là mô hình và DAX đã đúng):

| Kiểm tra (Slicer) | Số chuẩn phải ra |
|---|---|
| Không lọc (Tổng 24 tháng) | Số chuyến = **89.892.258** · Hợp lệ = **83.886.335** · Hành khách = **93.664.542** · Doanh thu = **2.449.337.778,14** · Doanh thu/chuyến = **28,8545** |
| Năm = `2024` | Số chuyến = **41.169.681** · Doanh thu = **1.145.446.436,05** · Tỷ lệ không hợp lệ = **3,5458%** |
| Năm = `2025` | Số chuyến = **48.722.577** · Doanh thu = **1.303.891.342,09** · Tỷ lệ không hợp lệ = **9,3306%** · Flex Fare = **23,8327%** |
| Tháng `2025-06` (so `2025-05`) | `MoM Doanh thu` = **−4,4954%** · `YoY Doanh thu` = **+18,6772%** · `E_volume` = **−6.311.625,51** · `E_amount` = **+791.189,95** · `Residual / ΔA` = **28,17%** |
| Ngày `2025-11-01` (`pbi_daily`) | Số chuyến = **183.035** · Hành khách = **154.073** |
| Ngày `2025-05-14`, giờ `18`, Manhattan (`pbi_daily`) | Doanh thu VTS = **239.948,18** · CMT = **58.752,64** |
| Bản đồ (`pbi_zone_map`) | Lượt đón bản đồ = **89.643.014** · Lượt đón ngoài bản đồ = **249.244** |
| Top 1 tuyến (`pbi_od_routes`, 24 tháng) | `Upper East Side South → Upper East Side North` = **566.134** chuyến (**0,6749%**) |
