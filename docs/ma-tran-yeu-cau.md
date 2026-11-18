# Ma trận yêu cầu → thiết kế DDS (NYC Yellow Taxi 2024–2025)

> Nhóm 9 · CSC12107 · Task 4 · **Bản nháp 19/11, chờ nhóm chốt ở buổi họp 20/11**
> Đầu vào: đề `BI_PROJECT_LAB_2627.pdf` mục 3; báo cáo `BaoCao_DataProfiling_NYC_YellowTaxi_v1.1`.
> Thiết kế bảng và cột chi tiết: [thiet-ke-dds.md](thiet-ke-dds.md). Mọi bảng dưới đây nằm trong schema `dwh` của `warehouse/taxi.duckdb`.
> Số liệu đều lấy từ báo cáo profiling (ghi rõ mục). Chỗ chưa có số ghi **cần kiểm tra**.

## Quy ước dùng chung cho mọi KPI

| Ký hiệu | Định nghĩa | Ghi chú |
|---|---|---|
| **Chuyến** | `COUNT(*)` trên `fact_trip` hoặc `SUM(trip_count)` trên bảng `agg_*` | Fact chỉ chứa chuyến hợp lệ (ước tính 84.419.386 dòng, 93,91%, profiling mục 4.2) |
| **Doanh thu** | `SUM(revenue_amount)` | Định nghĩa `revenue_amount` phụ thuộc **Quyết định 1** (thiet-ke-dds.md mục 7). `total_amount` gốc vẫn giữ để đối chiếu |
| **Số khách** | `SUM(passenger_count)` | Chuyến Flex có passenger_count NULL (15.703.126 dòng, 17,47%, mục 3.1). Hiển thị kèm `passenger_known_trip_count` để người xem biết độ phủ |
| **Thời điểm của chuyến** | Theo **giờ đón** (`pickup_date_key`, `pickup_hour_key`) | Riêng yêu cầu "lượt trả" dùng `dropoff_*` |
| **Borough/zone** | Mặc định theo **điểm đón** (`pickup_zone_key`) | Phân bố đón và trả khác nhau đáng kể (Queens: 8,53 triệu lượt đón so với 4,96 triệu lượt trả, mục 3.6), nên dashboard có nút chọn đón/trả |
| **Tip** | Chỉ tính trên chuyến `payment_type_code = 1` (thẻ) | Tip tiền mặt không được ghi (mục 2.3, 3.4) |

## A. Yêu cầu cơ bản (80%)

| Mã | Câu hỏi nghiệp vụ (đề) | KPI và công thức | Dimension và cấp | Bảng / cột / measure dùng | Hình dashboard dự kiến |
|---|---|---|---|---|---|
| **CB1** | Số chuyến và số khách theo ngày → tháng → năm | Chuyến = `SUM(trip_count)`; Số khách = `SUM(passenger_sum)`; Độ phủ số khách = `SUM(passenger_known_trip_count) / SUM(trip_count)` | `dim_date`: full_date → year_month → calendar_year (drill-down) | `agg_trip_day` (trip_count, passenger_sum, passenger_known_trip_count) ⋈ `dim_date` qua `pickup_date_key` | Biểu đồ đường số chuyến và số khách có drill ngày ↔ tháng ↔ năm; thẻ KPI tổng; ghi chú độ phủ số khách theo năm (Flex 9,94% năm 2024, 23,83% năm 2025) |
| **CB2** | Doanh thu theo borough/zone (Manhattan, Brooklyn, Queens, Bronx, Staten Island) theo vendor (CMT, VTS) tại một thời điểm (ngày, giờ, tháng, năm) | Doanh thu = `SUM(revenue_amount)`; phụ: Doanh thu/chuyến = `SUM(revenue_amount)/SUM(trip_count)` | `dim_zone` (vai đón): zone → borough → borough_group; `dim_vendor`: vendor_label_de_bai / vendor_group; `dim_date`: ngày → tháng → năm; `dim_time`: hour_of_day | `agg_trip_hour` (revenue_amount, trip_count) theo `pickup_date_key × pickup_hour_key × pickup_zone_key × vendor_key`; cấp ngày/tháng/năm có thể dùng `agg_trip_day` (nhẹ hơn) | Ma trận borough × vendor có slicer ngày, giờ, tháng, năm; cột chồng doanh thu theo borough tách màu theo vendor; drill-through xuống zone |
| **CB3** | Số chuyến theo hình thức thanh toán (Cash, Credit card, Dispute, No charge…) theo borough/zone theo tháng | Chuyến = `SUM(trip_count)`; Tỷ trọng = chuyến của payment / chuyến của borough | `dim_payment_type`: payment_type_name → payment_group; `dim_zone` (đón): zone → borough; `dim_date`: year_month | `agg_trip_day` (trip_count) theo `pickup_date_key × pickup_zone_key × payment_type_key` | Cột chồng 100% theo tháng, tách theo payment; ma trận borough × payment. Flex Fare (mã 0) là một loại thanh toán riêng (**Quyết định 2**) |
| **CB4** | Số lượt đón và trả theo buổi trong ngày, thứ trong tuần, tháng trong năm | Lượt đón = `SUM(trip_count) WHERE activity_role='Đón'`; Lượt trả = `... 'Trả'` | `dim_time`: hour_of_day → day_part; `dim_date`: day_of_week_name, month_name | `agg_zone_activity_hour` (trip_count, activity_role) theo `date_key × hour_key × zone_key × activity_role` | Heatmap thứ × giờ (đón và trả cạnh nhau); cột theo buổi; đường theo tháng; mốc cao điểm 17–18h (6.104.414 và 6.428.945 chuyến, mục 2.6) |
| **CB5** | Số chuyến theo nhóm số khách (1; 2–4; 5 trở lên) theo rate code và quãng đường | Chuyến = `SUM(trip_count)`; Tỷ trọng theo nhóm | `dim_passenger_group`: passenger_group_name; `dim_rate_code`: rate_code_name; `dim_distance_band`: distance_band_name (có thứ tự) | `agg_trip_profile_month` (trip_count) theo `month_date_key × passenger_group_key × rate_code_key × distance_band_key` | Ma trận nhóm khách × rate code; cột chồng nhóm khách theo khoảng quãng đường; thành viên "Flex – không ghi" và "Không xác định" hiển thị riêng (**Quyết định 2**) |
| **CB6** | Dashboard hiệu quả vận tải theo borough/zone | Chuyến, Doanh thu, Doanh thu/chuyến, Quãng đường TB = `SUM(trip_distance_sum)/SUM(distance_trip_count)` (hai measure này đã bỏ chuyến cờ quãng đường > 100 dặm), Thời lượng TB = `SUM(trip_duration_min_sum)/SUM(distance_trip_count)` | `dim_zone` (đón và trả): borough_group → borough → zone; `dim_date` | `agg_trip_day` + `agg_zone_activity_hour` | Trang tổng quan: thẻ KPI, cột theo borough, bảng top zone, slicer năm/tháng |
| **CB7** | Top n tuyến phổ biến | Chuyến theo cặp (zone đón, zone trả); xếp hạng `RANKX` với tham số n | `dim_zone` hai vai: pickup zone, dropoff zone (cấp zone hoặc borough → borough) | `agg_route_month` (trip_count, revenue_amount) theo `month_date_key × pickup_zone_key × dropoff_zone_key` | Bảng/thanh ngang top n (tham số n có slicer), nhãn "Zone A → Zone B"; tùy chọn bỏ tuyến có zone 264/265 |
| **CB8** | Tổng doanh thu | `SUM(revenue_amount)`; đối chiếu `SUM(total_amount)` | `dim_date`, `dim_zone`, `dim_vendor` | `agg_trip_day` (revenue_amount, total_amount) | Thẻ KPI tổng doanh thu và chênh lệch so với total_amount gốc (minh bạch Quyết định 1) |

## B. Yêu cầu nâng cao (15%)

| Mã | Câu hỏi nghiệp vụ (đề) | KPI và công thức | Dimension và cấp | Bảng / cột / measure dùng | Hình dashboard dự kiến |
|---|---|---|---|---|---|
| **NC1** | So sánh tỷ lệ tip trung bình và tốc độ trung bình theo rate code | Tỷ lệ tip = `SUM(tip_card_amount) / SUM(fare_card_amount)` (chỉ chuyến thẻ); Tốc độ TB = `SUM(speed_distance_sum) / SUM(speed_hours_sum)` (chỉ chuyến không có cờ quãng đường > 100 dặm, tốc độ > 80 mph, thời lượng > 3 giờ) | `dim_rate_code`: rate_code_name | `agg_trip_profile_month` (tip_card_amount, fare_card_amount, card_trip_count, speed_distance_sum, speed_hours_sum, speed_trip_count) | Biểu đồ cột đôi (tip %, mph) theo rate code; bảng có số chuyến để thấy nhóm nhỏ (rate 6: 127 dòng, mục 2.6). Tỷ lệ tip là non-additive nên lưu tử số và mẫu số |
| **NC2** | Doanh thu tháng 5 tăng hay giảm so với tháng 6? Vì sao? | Δ Doanh thu = DT(6) − DT(5); tách: Doanh thu = Số chuyến × Doanh thu/chuyến, rồi tách Doanh thu/chuyến theo thành phần (như NC3) và theo cơ cấu (rate code, borough, payment) | `dim_date`: calendar_year, month_number; `dim_rate_code`, `dim_payment_type`, `dim_zone` | `agg_trip_day` (đủ cột tiền) + `agg_trip_profile_month` | Thác nước (waterfall) T5 → T6 theo yếu tố. Số chuyến đã biết: 2024: 3.723.833 (T5) và 3.539.193 (T6); 2025: 4.591.845 (T5) và 4.322.960 (T6) (mục 2.2). **Doanh thu từng tháng: cần kiểm tra** sau khi nạp kho |
| **NC3** | Doanh thu tăng khi số chuyến gần như không đổi: yếu tố nào làm tăng doanh thu mỗi chuyến? | Doanh thu/chuyến tách theo: fare_amount, extra, mta_tax, tip_amount, tolls_amount, improvement_surcharge, congestion_surcharge, airport_fee, cbd_congestion_fee (từ 2025), unallocated_amount; mỗi thành phần chia cho số chuyến | `dim_date` (tháng, năm); phụ: `dim_distance_band`, `dim_rate_code`, `dim_zone` (service_zone sân bay) | `agg_trip_day` (đủ 10 cột tiền + unallocated_amount) | Cột chồng "doanh thu/chuyến theo thành phần" theo tháng; đường quãng đường TB. Giả thuyết cần kiểm chứng: phí CBD từ 05/01/2025 (71,64% chuyến 2025 có phí, mục 3.11). Kỳ có "số chuyến gần như không đổi" cụ thể: **cần kiểm tra** |
| **NC4** | So sánh doanh thu và số chuyến cùng kỳ (tháng này/tháng trước; năm nay/năm trước) | MoM % = (X(t) − X(t−1)) / X(t−1); YoY % = (X(t) − X(t−12 tháng)) / X(t−12 tháng); X là Doanh thu hoặc Chuyến | `dim_date` (lịch liên tục, đánh dấu Date table trong Power BI) | `agg_trip_day` + measure DAX `DATEADD` / `SAMEPERIODLASTYEAR` | Bảng tháng × (giá trị, MoM %, YoY %); đường 2024 chồng 2025. 01/2024 không có tháng trước, cả năm 2024 không có năm trước trong phạm vi dữ liệu |
| **NC5a** | Bản đồ lượt đón và trả theo zone | Lượt đón, Lượt trả theo zone | `dim_zone`: location_id (nối shapefile), is_mappable | `agg_zone_activity_hour` (trip_count, activity_role) ⋈ shapefile theo `location_id` | Bản đồ tô màu (choropleth) 263 zone. Zone 264/265 không có trong shapefile (mục 2.5) nên hiện bằng thẻ "Ngoài bản đồ: x lượt" (**Quyết định 3**). Shapefile EPSG:2263 phải đổi sang EPSG:4326 |
| **NC5b** | Bảng doanh thu theo borough và tháng; xu hướng hiệu quả theo giờ trong ngày | Doanh thu; Chuyến; Doanh thu/chuyến theo giờ | `dim_zone`: borough_group/borough; `dim_date`: year_month; `dim_time`: hour_of_day, day_part | `agg_trip_day` (bảng borough × tháng); `agg_trip_hour` (xu hướng theo giờ) | Ma trận borough × tháng có định dạng màu; đường theo giờ (0–23), tách theo ngày thường/cuối tuần |

## C. Kiểm tra độ phủ: yêu cầu → bảng

| Bảng `dwh` | CB1 | CB2 | CB3 | CB4 | CB5 | CB6 | CB7 | CB8 | NC1 | NC2 | NC3 | NC4 | NC5a | NC5b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fact_trip (chi tiết, drill-through) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| agg_trip_day | ✓ | ✓ | ✓ | | | ✓ | | ✓ | | ✓ | ✓ | ✓ | | ✓ |
| agg_trip_hour | | ✓ | | | | | | | | | | | | ✓ |
| agg_zone_activity_hour | | | | ✓ | | ✓ | | | | | | | ✓ | |
| agg_route_month | | | | | | | ✓ | | | | | | | |
| agg_trip_profile_month | | | | | ✓ | | | | ✓ | ✓ | | | | |

Mọi bảng `agg_*` đều tính lại được từ `fact_trip` (cùng bộ cờ, cùng định nghĩa doanh thu), nên số liệu giữa các trang dashboard khớp nhau. Test đối soát: tổng `trip_count` và `revenue_amount` của mỗi bảng tổng hợp bằng tổng trên `fact_trip`.

## D. Điểm còn chờ chốt (ảnh hưởng ma trận)

1. **Quyết định 1 (doanh thu):** đổi cách tính `revenue_amount`; không đổi tên cột, nên ma trận giữ nguyên.
2. **Quyết định 2 (Flex):** ảnh hưởng thành viên hiển thị ở CB3, CB5, NC1.
3. **Quyết định 3 (EWR, 264, 265):** ảnh hưởng `borough_group` ở CB2, CB3, CB6, NC5.
4. Ranh giới **buổi trong ngày** (CB4) và **khoảng quãng đường** (CB5): đề xuất ở thiet-ke-dds.md mục 4.2 và 4.8.
