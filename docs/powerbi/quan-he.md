# Quan hệ

Mô hình hình sao: 6 bảng `agg_*` ở giữa, 8 dimension xung quanh. Mọi quan hệ **một-nhiều (1:*)**, hướng lọc **Single** (từ dimension xuống bảng tổng hợp), **Active**. Tạo trong Model view bằng cách kéo cột khóa từ dimension (phía 1) sang bảng tổng hợp (phía *).

| # | Từ (phía 1) | → | Đến (phía *) | Cardinality | Hướng lọc | Trạng thái | Ghi chú |
|---:|---|---|---|---|---|---|---|
| 1 | `dim_date.date_key` | → | `agg_pickup_daily.date_key` | 1:* | single | active | Ngày ĐÓN |
| 2 | `dim_location.location_key` | → | `agg_pickup_daily.location_key` | 1:* | single | active | Zone ĐÓN |
| 3 | `dim_vendor.vendor_key` | → | `agg_pickup_daily.vendor_key` | 1:* | single | active |  |
| 4 | `dim_payment_type.payment_type_key` | → | `agg_pickup_daily.payment_type_key` | 1:* | single | active |  |
| 5 | `dim_rate_code.rate_code_key` | → | `agg_pickup_daily.rate_code_key` | 1:* | single | active |  |
| 6 | `dim_date.date_key` | → | `agg_pickup_hourly.date_key` | 1:* | single | active | Ngày ĐÓN |
| 7 | `dim_time.time_key` | → | `agg_pickup_hourly.time_key` | 1:* | single | active | Giờ ĐÓN (phút đầu giờ) |
| 8 | `dim_location.location_key` | → | `agg_pickup_hourly.location_key` | 1:* | single | active | Zone ĐÓN |
| 9 | `dim_vendor.vendor_key` | → | `agg_pickup_hourly.vendor_key` | 1:* | single | active |  |
| 10 | `dim_date.date_key` | → | `agg_dropoff_hourly.date_key` | 1:* | single | active | Ngày TRẢ, dùng chung dim_date với lượt đón |
| 11 | `dim_time.time_key` | → | `agg_dropoff_hourly.time_key` | 1:* | single | active | Giờ TRẢ (phút đầu giờ), dùng chung dim_time với lượt đón |
| 12 | `dim_location.location_key` | → | `agg_dropoff_hourly.location_key` | 1:* | single | active | Zone TRẢ, dùng chung dim_location với lượt đón (slicer và bản đồ chung) |
| 13 | `dim_date.date_key` | → | `agg_od_monthly.date_key` | 1:* | single | active | Ngày 1 của tháng ĐÓN; chỉ dùng từ cấp tháng trở lên |
| 14 | `dim_location.location_key` | → | `agg_od_monthly.pickup_location_key` | 1:* | single | active | Zone ĐÓN |
| 15 | `dim_location_dropoff.location_key (trả)` | → | `agg_od_monthly.dropoff_location_key` | 1:* | single | active | Zone TRẢ |
| 16 | `dim_date.date_key` | → | `agg_profile_monthly.date_key` | 1:* | single | active | Ngày 1 của tháng ĐÓN; chỉ dùng từ cấp tháng trở lên |
| 17 | `dim_rate_code.rate_code_key` | → | `agg_profile_monthly.rate_code_key` | 1:* | single | active |  |
| 18 | `dim_trip_profile.trip_profile_key` | → | `agg_profile_monthly.trip_profile_key` | 1:* | single | active |  |
| 19 | `dim_date.date_key` | → | `agg_quality_monthly.date_key` | 1:* | single | active | Ngày 1 của tháng ĐÓN; chỉ dùng từ cấp tháng trở lên |
| 20 | `dim_vendor.vendor_key` | → | `agg_quality_monthly.vendor_key` | 1:* | single | active |  |

Tổng cộng 20 quan hệ, đều active, không có quan hệ inactive và không có chu trình.

## Điểm cần nhớ

- **Lượt đón và lượt trả dùng chung dimension.** `agg_dropoff_hourly` nối `dim_date`, `dim_time`, `dim_location` bằng khóa ngày, giờ, zone **trả** (active). Nhờ vậy một slicer năm, tháng, borough và một bản đồ lọc được cả `[Lượt đón]` lẫn `[Lượt trả]`. Hệ quả: slicer ngày lọc `agg_pickup_*` theo ngày **đón** nhưng lọc `agg_dropoff_hourly` theo ngày **trả**; mỗi trang ghi rõ "theo thời điểm đón" hoặc "theo thời điểm trả".
- **`agg_od_monthly` có hai vai trò zone.** `pickup_location_key` → `dim_location` (đón), `dropoff_location_key` → `dim_location_dropoff` (trả, bản Reference có hậu tố ` (trả)`). Nhờ đó Top N tuyến có hai trường tách biệt: `dim_location[zone_label]` và `dim_location_dropoff[zone_label (trả)]`.
- **Bảng theo tháng** (`agg_od_monthly`, `agg_profile_monthly`, `agg_quality_monthly`) nối `dim_date` qua `date_key` của **ngày 1** trong tháng. **Visual của các bảng này chỉ dùng từ cấp tháng trở lên** (trục `year_month`, `month_name`, `calendar_year`, `year_quarter`). Không đặt `full_date` hay `day_of_month` lên trục: toàn bộ số của tháng dồn vào ngày 1; slicer chọn khoảng ngày giữa tháng sẽ làm mất số.
- **Bảng `dim_trip_profile` chỉ lọc được `agg_profile_monthly`.** Muốn cắt theo nhóm khách hay nhóm quãng đường phải dùng các measure có hậu tố `(hồ sơ)`; `[Số chuyến]` không phản ứng với `dim_trip_profile`.
- **`dim_payment_type` chỉ lọc `agg_pickup_daily`.** `agg_pickup_hourly`, `agg_dropoff_hourly` không có Payment Type: không dùng `[Doanh thu theo giờ]` với trục hình thức thanh toán.
- **Khóa 0 (Missing).** Mọi khóa trong `agg_*` đều có trong dimension (đã kiểm: 0 khóa mồ côi), nên không có dòng (Blank) do quan hệ; dòng Missing hiện thành "Missing". Lượt trả có `date_key` = 0 (3 dòng) rơi vào ngày 2023-12-31 của `dim_date`.

## Bảng không nối

| Bảng | Lý do |
|---|---|
| `cube_revenue`, `cube_zone` | Có dòng tổng nhãn `ALL`; nối vào dimension sẽ làm slicer cộng trùng. Chỉ dùng cho trang OLAP, tự có cột năm, quý, tháng, borough, Vendor |
| `Thành phần` | Bảng tính DAX 10 dòng, điều khiển measure `[Tiền mỗi chuyến theo thành phần]` (waterfall BQ10) |
| `Cờ chất lượng` | Bảng tính DAX 13 dòng, điều khiển measure `[Số dòng theo cờ]` và `[Tỷ lệ theo cờ]` (BQ14) |
| `_Measures` | Chỉ chứa measure |

## Mark as date table

Chọn `dim_date` > Table tools > **Mark as date table** > `full_date`. Cần cho `PARALLELPERIOD` trong MoM, YoY. Điều kiện: cột không trống, không trùng, liên tục: đã đảm bảo nhờ Power Query gán 2023-12-31 cho khóa 0.
