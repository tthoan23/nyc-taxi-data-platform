# Quy tắc chất lượng dữ liệu – NYC Yellow Taxi (Task 2 / Phần B)

## 0. Nguồn và phạm vi

- Nguồn: `BaoCao_DataProfiling_NYC_YellowTaxi_v1.1 (1).docx`, mục 3.2–3.11, **3.9 (C01–C06)**, **4.1 (ISS-01…ISS-11)**, **4.2 (12 quy tắc làm sạch)** và Phụ lục D.
- Đối chiếu thiết kế: `docs/thiet-ke-dds.md` trên nhánh `taxi/t4-thiet-ke` (tên model, cờ và ba quyết định chờ chốt).
- Quy mô: 24 file Parquet, 01/2024–12/2025, **89.892.322** chuyến. Chạy thử trước với **2024-01 = 2.964.624** chuyến (Phụ lục D: 3,19% vi phạm hợp lệ; 25,70% lệch tổng tiền; 4,73% null nhóm Flex).
- Các con số trong bảng quy tắc là **toàn bộ 24 tháng**. Số của riêng 2024-01 phải đo lại bằng truy vấn ở mục 3; không suy ra bằng cách nhân tỷ lệ phần trăm.

## 1. Quy ước bắt buộc cho Task 3

### 1.1. Tên cột

`staging.yellow_trips` do Mage nạp giữ tên gốc. Mọi điều kiện dưới đây được viết **sau khi đổi tên** trong tầng `intermediate`:

| Tên gốc | Tên snake_case | Tên gốc | Tên snake_case |
| :-- | :-- | :-- | :-- |
| `VendorID` | `vendor_id` | `RatecodeID` | `rate_code_id` |
| `PULocationID` | `pu_location_id` | `DOLocationID` | `do_location_id` |
| `Airport_fee` | `airport_fee` | các cột còn lại | giữ nguyên (đã là snake_case) |

### 1.2. Tầng và model dbt

`taxi_dbt/` hiện chỉ có `.gitkeep`; đây là tên cố định Task 3 cần tạo (không đổi khi chưa trao đổi lại):

| Schema | Model | Vai trò |
| :-- | :-- | :-- |
| `staging` | `yellow_trips` (Mage, không phải dbt) | Giữ **toàn bộ** dòng gốc + `source_file`, `source_batch_id`, `ingested_at` |
| `intermediate` | `int_trip_derived` | Đổi tên cột, tính cột dẫn xuất và các cờ chất lượng |
| `intermediate` | `int_trip_valid` | Áp quy tắc loại R1–R4, khử trùng R3 |
| `dwh` | `fact_trip` | Chỉ chuyến hợp lệ; một dòng = một chuyến |
| `audit` | `trip_reject` (DDL mới, xem mục 3) | Dòng bị loại + `reject_reason` |
| `dwh` | `dim_zone`, `dim_vendor`, `dim_payment_type`, `dim_date` | Gán nhãn mã hiếm, Unknown/Flex, EWR, zone 264/265 |

### 1.3. Cột dẫn xuất dùng chung

```sql
date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0
CASE WHEN trip_duration_min > 0 THEN trip_distance / (trip_duration_min / 60.0) END
coalesce(fare_amount, 0) + coalesce(extra, 0) + coalesce(mta_tax, 0)
  + coalesce(tip_amount, 0) + coalesce(tolls_amount, 0)
  + coalesce(improvement_surcharge, 0) + coalesce(congestion_surcharge, 0)
  + coalesce(airport_fee, 0) + coalesce(cbd_congestion_fee, 0)
abs(total_amount - component_sum_amount) <= 0.01
```

Lần lượt là `trip_duration_min`, `trip_speed_mph`, `component_sum_amount`, `is_total_consistent`.

## 2. Bảng quy tắc (mỗi quy tắc một dòng)

Cột cuối ghi **tên test · mức · số dòng mong đợi**. Với test dạng `assert_...`, kết quả đúng luôn là **0 dòng sai**; số dòng trong ngoặc là số bản ghi bị quy tắc bắt theo profiling, dùng để đối chiếu. Các test là singular test trong `taxi_dbt/tests/` (không cần package mới).

| Mã quy tắc | Điều kiện SQL (snake_case) | Hành động | Tầng / model dbt | Test dbt · mức · số dòng mong đợi |
| :-- | :-- | :-- | :-- | :-- |
| `R1 · ISS-04` | `tpep_pickup_datetime < TIMESTAMP '2024-01-01' OR tpep_pickup_datetime >= TIMESTAMP '2026-01-01' OR tpep_dropoff_datetime < tpep_pickup_datetime OR date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 86400` | **Loại** → `audit.trip_reject`, `reject_reason='R1_TIME'` | `intermediate.int_trip_valid` | `assert_reject_counts` · `error` · 0 fail; 4.451 reject (59 ngoài kỳ + 3.810 dropoff trước pickup + 582 > 24h) |
| `R2 · ISS-03` | `trip_distance <= 0 OR fare_amount < 0 OR total_amount <= 0` | **Loại** → `audit.trip_reject`, `reject_reason='R2_AMOUNT'` | `intermediate.int_trip_valid` | `assert_reject_counts` · `error` · 0 fail; 5.468.851 reject (distance=0: 2.179.263; fare<0: 3.579.644, 100% `vendor_id=2`; total≤0: 1.594.928) |
| `R3 · ISS-09` | `row_number() over (partition by vendor_id, tpep_pickup_datetime, tpep_dropoff_datetime, pu_location_id, do_location_id, fare_amount, total_amount order by ingested_at) > 1` | **Loại** bản sao, giữ một bản; ghi reject `R3_DUP` | `intermediate.int_trip_valid` | `assert_unique_trip_business_key` · `error` · 0 fail; 16 dòng trùng khóa 7 cột (trùng 20 cột: 5, là tập con) |
| `R4 · §3.10 (QĐ1)` | `total_amount > 1000 OR fare_amount > 1000` | **Loại** nếu QĐ1 chọn chuẩn hóa doanh thu; nếu không, chỉ gắn cờ | `intermediate.int_trip_valid` | `assert_reject_counts` · `error` sau QĐ1 · 0 fail; 128 dòng `total_amount > 1000`, 91 dòng `fare_amount > 1000` (phần giao chưa đo) |
| `R5 · ISS-07` | `trip_distance > 100` | **Gắn cờ** `is_distance_outlier`; loại khỏi KPI quãng đường | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 4.483 dòng có cờ true |
| `R6 · ISS-06 · C02` | `trip_speed_mph > 80` (với `trip_speed_mph` ở mục 1.3) | **Gắn cờ** `is_speed_outlier`; loại khỏi KPI tốc độ | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 26.945 dòng có cờ true |
| `R7 · §3.10` | `total_amount > 500` | **Gắn cờ** `is_high_amount`; `> 1000` đã bị R4 loại | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 2.041 dòng > 500 (còn 1.913 nếu R4 loại 128) |
| `R8 · §3.2` | `trip_duration_min > 180` | **Gắn cờ** `is_duration_outlier`; loại khỏi KPI thời lượng/tốc độ | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 43.750 dòng (582 > 24h đã thuộc R1) |
| `R9 · C01 · ISS-05` | `abs(total_amount - component_sum_amount) > 0.01` | **Gắn cờ** `is_total_consistent`; giữ số gốc; `revenue_amount` theo QĐ1 | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 28.848.843 dòng không nhất quán |
| `R10 · ISS-01 (QĐ2)` | `payment_type = 0` | **Gắn cờ** `is_flex_fare`; **gán nhãn** `Unknown`/`Flex fare` cho `passenger_count`, `rate_code_id`, `store_and_fwd_flag`, `congestion_surcharge`, `airport_fee`; **không loại** | `intermediate.int_trip_derived`, `dwh.dim_*` | `assert_flag_counts` · `warn` · 0 fail; 15.703.126 dòng (17,47%), trùng 100% 5 cột null |
| `R11 · ISS-02` | `vendor_id NOT IN (1, 2) OR rate_code_id = 99 OR payment_type = 5` | **Gán nhãn** trong dimension, giữ nguyên mã nguồn | `dwh.dim_vendor`, `dwh.dim_payment_type` | `assert_code_labels` · `warn` với mã hiếm, `error` với mã ngoài dictionary · 0 fail; 1.833.560 dòng (562.182 + 1.271.371 + 7) |
| `R12 · ISS-10` | `year(tpep_pickup_datetime) = 2024 AND cbd_congestion_fee IS NULL` | **Gán** `cbd_congestion_fee = 0` (cột chỉ có từ 2025; không tính là lỗi) | `intermediate.int_trip_derived` | `assert_cbd_fee_2024_not_null` · `error` · 0 fail; 41.169.720 dòng được gán 0 (2024-01: 2.964.624) |
| `R13 · ISS-08 · ISS-11 (QĐ3)` | `pu_location_id IN (264, 265) OR do_location_id IN (264, 265)` | **Gán nhãn** borough `Unknown` (264) / `Outside NYC` (265); giữ lại; **không lên bản đồ** | `dwh.dim_zone`, `int_trip_derived` | `assert_zone_coverage` · `warn` · 0 fail; 943.768 lượt (đón 249.244 + trả 694.524) |
| `C03` | `airport_fee > 0 AND pu_location_id NOT IN (132, 138)` | **Gắn cờ** `is_airport_fee_anomaly` | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 252.045 dòng |
| `C04` | `rate_code_id = 2 AND NOT (pu_location_id IN (132, 138) OR do_location_id IN (132, 138))` | **Gắn cờ** `is_jfk_ratecode_anomaly` | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 172.788 dòng |
| `C05` | `payment_type = 2 AND tip_amount > 0` | **Gắn cờ** `is_tip_anomaly`; tip chỉ được tính khi `payment_type = 1` | `intermediate.int_trip_derived`, `dwh.fact_trip` | `assert_tip_card_only` · `error` · 0 fail; 3.359 dòng |
| `C06` | `cbd_congestion_fee > 0 AND tpep_pickup_datetime < TIMESTAMP '2025-01-05'` | **Gắn cờ** `is_cbd_fee_anomaly` | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 406 dòng |
| `R14 · §3.4` | `tip_amount < 0 OR (fare_amount > 0 AND tip_amount > fare_amount)` | **Gắn cờ** `is_tip_outlier`; không loại | `intermediate.int_trip_derived` | `assert_flag_counts` · `warn` · 0 fail; 3.024 dòng tip âm, 104.889 dòng tip > fare |
| `R15 · §3.5` | `passenger_count = 0 OR passenger_count > 6 OR passenger_count IS NULL` | **Gán nhãn** `Unknown` trong `dim_*`; không tự điền số | `intermediate.int_trip_derived`, `dwh.dim_*` | `assert_flag_counts` · `warn` · 0 fail; 16.364.972 dòng (661.416 + 430 + 15.703.126) |
| `R16 · §3.6 · ISS-11` | `pu_location_id` và `do_location_id` phải có trong `staging.taxi_zone_lookup` | **Giữ nguyên**; nối theo `LocationID`, không nối theo tên zone | `dwh.dim_zone` | `assert_zone_referential_integrity` · `error` · 0 fail; 0 khóa mồ côi (tên trùng: Corona 56/57; Governor's Island 103/104/105) |

Ánh xạ truy vết: 12 quy tắc làm sạch mục 4.2 = `R1, R2, R3, R5, R6, R7, R15, R10, R11, R13, R9, R12` theo thứ tự 1→12; `C01=R9`, `C02=R6`, `C03`, `C04`, `C05`, `C06`; `ISS-01=R10`, `ISS-02=R11`, `ISS-03=R2`, `ISS-04=R1`, `ISS-05=R9`, `ISS-06=R6`, `ISS-07=R5`, `ISS-08=R13`, `ISS-09=R3`, `ISS-10=R12`, `ISS-11=R13/R16`.

## 3. Đối chiếu số dòng và truy vấn tự kiểm tra

Nguyên tắc: `số dòng staging = số dòng hợp lệ + số dòng reject`, tính riêng theo `source_file`.

- Toàn 24 tháng: `89.892.322 = 84.419.386 + 5.472.936`; trong đó `5.472.936 = 4.451 (R1) + 5.468.851 (R2) − 366` (366 là số dòng vi phạm **cả R1 và R2**, phải đếm lại từ dữ liệu trước khi chốt).
- 2024-01: staging phải ra đúng `2.964.624`; số reject/valid của tháng này chưa có trong báo cáo, phải đếm bằng SQL dưới đây.

```sql
SELECT count(*) AS n_staging FROM staging.yellow_trips;
SELECT source_file, count(*) AS n_rows FROM staging.yellow_trips GROUP BY 1 ORDER BY 1;
SELECT reject_reason, count(*) AS n_reject FROM audit.trip_reject GROUP BY 1 ORDER BY 1;
SELECT count(*) AS n_valid FROM dwh.fact_trip;
```

```sql
WITH flagged AS (
  SELECT
    tpep_pickup_datetime < TIMESTAMP '2024-01-01'
      OR tpep_pickup_datetime >= TIMESTAMP '2026-01-01'
      OR tpep_dropoff_datetime < tpep_pickup_datetime
      OR date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 86400 AS is_r1,
    trip_distance <= 0 OR fare_amount < 0 OR total_amount <= 0 AS is_r2
  FROM staging.yellow_trips
)
SELECT
  count(*) FILTER (WHERE is_r1) AS n_r1,
  count(*) FILTER (WHERE is_r2) AS n_r2,
  count(*) FILTER (WHERE is_r1 AND is_r2) AS n_overlap,
  count(*) FILTER (WHERE is_r1 OR is_r2) AS n_union
FROM flagged;
```

Kết quả mong đợi trên 24 tháng: `n_r1=4451`, `n_r2=5468851`, `n_overlap=366`, `n_union=5472936`. Trên 2024-01: `n_r1+n_r2-n_overlap` phải khớp đúng tổng `audit.trip_reject` của tháng đó.

```sql
SELECT
  count(*) FILTER (WHERE payment_type = 0) AS n_flex,
  count(*) FILTER (WHERE payment_type = 1) AS n_card,
  count(*) FILTER (WHERE trip_distance > 100) AS n_distance_outlier,
  count(*) FILTER (WHERE abs(total_amount - component_sum_amount) > 0.01) AS n_inconsistent
FROM (
  SELECT *,
    coalesce(fare_amount,0) + coalesce(extra,0) + coalesce(mta_tax,0)
      + coalesce(tip_amount,0) + coalesce(tolls_amount,0)
      + coalesce(improvement_surcharge,0) + coalesce(congestion_surcharge,0)
      + coalesce(airport_fee,0) + coalesce(cbd_congestion_fee,0) AS component_sum_amount
  FROM staging.yellow_trips
);
```

Kết quả mong đợi trên 24 tháng: `15.703.126`, `61.506.159`, `4.483`, `28.848.843`. Các truy vấn trên được lưu trong `sql/check_quality.sql`; chạy bằng `docker compose exec mage python scripts/query.py sql/check_quality.sql` (script chỉ đọc). Câu 1, 2, 5, 6 chạy ngay sau khi nạp 2024-01; câu 3, 4 cần `audit.trip_reject` và `dwh.fact_trip` do Task 3 tạo.

## 4. Ba quyết định chờ chốt Thứ Sáu

| Quyết định | Nội dung | Quy tắc bị ảnh hưởng | Khuyến nghị từ profiling / bản thiết kế |
| :-- | :-- | :-- | :-- |
| **QĐ1 – định nghĩa doanh thu** | `revenue_amount = total_amount` hay `CASE WHEN is_flex_fare THEN total_amount ELSE component_sum_amount END` | R4, R9 và mọi KPI doanh thu; 2024-01 vẫn 25,70% dòng lệch sau chuẩn hóa | Chọn B (chuẩn hóa) nhưng phải đo lại `is_total_consistent` trên 2024-01 trước khi chốt |
| **QĐ2 – nhóm Flex** | Giữ payment_type=0 thành nhóm riêng (khóa `-1`) hay lọc khỏi biểu đồ | R10, R11, R15; các biểu đồ payment/rate/số khách | Giữ nhóm riêng, gán nhãn `Flex fare`, không tự điền giá trị |
| **QĐ3 – EWR và zone 264/265** | EWR giữ riêng hay gộp `Other`; 264/265 hiển thị thế nào | R13, R16, GeoJSON, mọi bản đồ | Giữ `borough` gốc + `borough_group`; 264/265 vào bảng riêng, **không vẽ lên bản đồ** |

## 5. Dữ liệu bản đồ

- Script: `scripts/shapefile_to_geojson.py` — đọc `taxi_zones.zip`, đổi EPSG:2263 → **EPSG:4326 (WGS84)** bằng `geopandas`, ghi `data/geo/taxi_zones.geojson`.
- Chạy: `python -m pip install geopandas` (nếu chưa có), rồi `python scripts/shapefile_to_geojson.py`.
- Kết quả: **263 zone**, `LocationID` từ 1 đến 263, không có 264/265; kiểm tra mở được trong Power BI (Shape map) hoặc geojson.io.
- Các chuyến có điểm đón/trả ở zone 264/265 (943.768 lượt) nằm trong bảng riêng, không lên bản đồ; EWR là borough riêng, nằm ngoài 5 borough của đề bài.

## 6. Bàn giao cho Task 3

Task 3 chỉ cần đọc mục 1–4 để code: tên cờ, tên model, tên test, mức `error`/`warn` và số dòng mong đợi đã cố định ở trên. Mọi thay đổi tên phải báo nhóm trước (mục 6 của task).
