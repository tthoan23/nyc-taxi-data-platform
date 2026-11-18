# Thiết kế DDS: NYC Yellow Taxi 2024–2025

> Nhóm 9 · CSC12107 · Task 4 · **Bản nháp 19/11. Nhóm chốt ở buổi họp Thứ Sáu 20/11; bản chốt cập nhật trên nhánh `taxi/t4-thiet-ke` trước 22/11.**
> Đi kèm: [ma-tran-yeu-cau.md](ma-tran-yeu-cau.md) (yêu cầu → bảng/cột), [thiet-ke-dds.drawio](thiet-ke-dds.drawio) (sơ đồ để mở bằng draw.io).
> Mọi số liệu lấy từ báo cáo profiling v1.1 (ghi mục). Chỗ chưa có số ghi **cần kiểm tra**: nhóm sẽ đo trên tháng 2024-01 trước khi chạy đủ 24 tháng.

## Mục lục
1. [Tóm tắt](#1-tóm-tắt)
2. [Kiến trúc và vị trí của DDS](#2-kiến-trúc-và-vị-trí-của-dds)
3. [Bảng fact `fact_trip`](#3-bảng-fact-fact_trip)
4. [Các bảng dimension](#4-các-bảng-dimension)
5. [Bảng tổng hợp cho Power BI](#5-bảng-tổng-hợp-cho-power-bi)
6. [SCD](#6-scd)
7. [Ba quyết định cần chốt Thứ Sáu](#7-ba-quyết-định-cần-chốt-thứ-sáu)
8. [Thứ tự nạp, bảng reject và kiểm thử](#8-thứ-tự-nạp-bảng-reject-và-kiểm-thử)
9. [Truy vấn mẫu](#9-truy-vấn-mẫu)
10. [Việc cần kiểm tra trên 2024-01](#10-việc-cần-kiểm-tra-trên-2024-01)
11. [Dàn ý trình bày 10 phút](#11-dàn-ý-trình-bày-10-phút)

---

## 1. Tóm tắt

| Hạng mục | Thiết kế |
|---|---|
| Quy trình nghiệp vụ | Một chuyến taxi vàng: đón khách → trả khách → thanh toán |
| Grain | **Một dòng `fact_trip` là một chuyến hợp lệ** (đã qua quy tắc loại 1–3 ở profiling mục 4.2) |
| Quy mô | 89.892.322 dòng nguồn; loại ước tính 5.472.936 dòng (6,09%); còn **84.419.386 dòng (93,91%)** (mục 4.2) |
| Loại fact | Transaction fact |
| Dimension | `dim_date`, `dim_time` (giờ, buổi), `dim_zone` (2 vai đón/trả), `dim_vendor`, `dim_payment_type`, `dim_rate_code`, `dim_passenger_group`, `dim_distance_band` |
| Dòng đặc biệt | Mỗi dimension có dòng **Unknown khoá 0** (như bản Olist). Rate code và nhóm khách có thêm thành viên **−1 "Flex – không ghi"** |
| Bảng tổng hợp | 5 bảng `agg_*` để Power BI không phải nạp 84 triệu dòng |
| SCD | `dim_vendor` Type 2 lai cho mã 2 (VTS → Curb Mobility); `dim_zone` Type 1; còn lại Type 0 |
| Lược đồ | Star (không snowflake): phân cấp zone → borough nằm luôn trong `dim_zone` |

![Sơ đồ DDS](thiet-ke-dds.png)

Ảnh trên được xuất từ sơ đồ Mermaid bên dưới. Bản chỉnh sửa được là [thiet-ke-dds.drawio](thiet-ke-dds.drawio) (có thêm khối bảng tổng hợp); mở bằng app.diagrams.net, File → Export as → PNG nếu muốn thay ảnh.

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_TRIP : "pickup_date_key / dropoff_date_key"
  DIM_TIME ||--o{ FACT_TRIP : "pickup_hour_key / dropoff_hour_key"
  DIM_ZONE ||--o{ FACT_TRIP : "pickup_zone_key / dropoff_zone_key"
  DIM_VENDOR ||--o{ FACT_TRIP : vendor_key
  DIM_PAYMENT_TYPE ||--o{ FACT_TRIP : payment_type_key
  DIM_RATE_CODE ||--o{ FACT_TRIP : rate_code_key
  DIM_PASSENGER_GROUP ||--o{ FACT_TRIP : passenger_group_key
  DIM_DISTANCE_BAND ||--o{ FACT_TRIP : distance_band_key

  FACT_TRIP {
    bigint trip_key PK
    int pickup_date_key FK
    int dropoff_date_key FK
    smallint pickup_hour_key FK
    smallint dropoff_hour_key FK
    smallint pickup_zone_key FK
    smallint dropoff_zone_key FK
    smallint vendor_key FK
    smallint payment_type_key FK
    smallint rate_code_key FK
    smallint passenger_group_key FK
    smallint distance_band_key FK
    timestamp pickup_datetime
    timestamp dropoff_datetime
    int passenger_count
    double trip_distance
    double trip_duration_min
    double trip_speed_mph
    decimal fare_amount
    decimal extra
    decimal mta_tax
    decimal tip_amount
    decimal tolls_amount
    decimal improvement_surcharge
    decimal congestion_surcharge
    decimal airport_fee
    decimal cbd_congestion_fee
    decimal total_amount
    decimal component_sum_amount
    decimal revenue_amount
    decimal unallocated_amount
    boolean is_flex_fare
    boolean is_total_consistent
    boolean is_distance_outlier
    boolean is_speed_outlier
    boolean is_duration_outlier
    boolean is_high_amount
    varchar source_file
    varchar batch_id
  }
  DIM_DATE {
    int date_key PK "yyyymmdd"
    date full_date
    varchar day_of_week_name
    varchar year_month
    smallint calendar_year
  }
  DIM_TIME {
    smallint hour_key PK "hour+1"
    smallint hour_of_day
    varchar day_part
    boolean is_peak_hour
  }
  DIM_ZONE {
    smallint zone_key PK "= LocationID"
    varchar zone_name
    varchar borough
    varchar borough_group
    varchar service_zone
    boolean is_mappable
  }
  DIM_VENDOR {
    smallint vendor_key PK
    smallint vendor_code
    varchar vendor_label_de_bai
    varchar vendor_name
    varchar vendor_current_name
    date effective_from
    date effective_to
    boolean is_current
  }
  DIM_PAYMENT_TYPE {
    smallint payment_type_key PK
    smallint payment_type_code
    varchar payment_type_name
    varchar payment_group
  }
  DIM_RATE_CODE {
    smallint rate_code_key PK
    smallint rate_code_id
    varchar rate_code_name
  }
  DIM_PASSENGER_GROUP {
    smallint passenger_group_key PK
    varchar passenger_group_name
  }
  DIM_DISTANCE_BAND {
    smallint distance_band_key PK
    varchar distance_band_name
    double lower_mi
    double upper_mi
  }
```

---

## 2. Kiến trúc và vị trí của DDS

Theo yêu cầu thiết kế của đề (*Source > Staging > DDS*) và quy ước repo (một file `warehouse/taxi.duckdb`, 4 schema):

```
24 file Parquet + taxi_zone_lookup.csv + shapefile
        │  (Mage: ingest, union_by_name cho cbd_congestion_fee)
        ▼
staging.*        giữ toàn bộ dòng nguồn, đổi tên cột snake_case (Airport_fee → airport_fee), thêm source_file, batch_id
        │  (dbt)
        ▼
intermediate.*   tính cờ chất lượng, thời lượng, tốc độ, doanh thu chuẩn hoá; tách dòng hợp lệ / dòng reject
        │
        ├──► audit.trip_reject      dòng bị loại + mã lý do (đối soát: vào = hợp lệ + reject)
        ▼
dwh.*            dimension → fact_trip → bảng agg_* (DDS, phục vụ Power BI)
```

Lý do chọn kiến trúc **Single DDS** (không có NDS): chỉ có một nguồn (TLC) và một data mart. Tầng `intermediate` của dbt làm phần việc làm sạch mà NDS thường đảm nhận, và DDS luôn dựng lại được từ `staging`.

---

## 3. Bảng fact `fact_trip`

### 3.1 Grain và khoá
- **Grain:** một dòng là một chuyến hợp lệ của Yellow Taxi, ghi nhận tại thời điểm đón.
- **Khoá chính `trip_key`:** surrogate BIGINT do ETL sinh ra. Lý do:
  - Nguồn không có mã chuyến.
  - Khoá 5 cột (VendorID, pickup, dropoff, PU, DO) trùng 1.272.454 dòng (1,42%) mà khác số tiền, tức là chuyến khác nhau (mục 3.7). Vì vậy các khoá dimension cộng lại không đủ duy nhất.
- **Truy vết:** `source_file` (tên file Parquet) và `batch_id` để đối soát theo tháng.
- **Ngày giờ:** thời điểm của chuyến lấy theo **giờ đón**. Giờ trả là vai thứ hai (`dropoff_*`), chỉ dùng cho yêu cầu "lượt trả" (CB4, NC5a).

### 3.2 Danh sách cột

Cột "Loại": **K** = khoá, **A** = additive, **N** = non-additive (không cộng; tính tỉ số từ tổng), **F** = cờ, **D** = degenerate/thuộc tính.

| Cột | Kiểu | Loại | Nguồn (staging) | Biến đổi / mô tả |
|---|---|---|---|---|
| trip_key | BIGINT | K | – | Surrogate, `row_number()` theo (source_file, pickup, …) |
| pickup_date_key | INT | K | tpep_pickup_datetime | `yyyymmdd` → `dim_date` |
| dropoff_date_key | INT | K | tpep_dropoff_datetime | `yyyymmdd` → `dim_date` (vai trả) |
| pickup_hour_key | SMALLINT | K | tpep_pickup_datetime | `hour + 1` → `dim_time` |
| dropoff_hour_key | SMALLINT | K | tpep_dropoff_datetime | `hour + 1` → `dim_time` (vai trả) |
| pickup_zone_key | SMALLINT | K | PULocationID | = LocationID; không khớp → 0 (profiling: 0 khoá mồ côi, mục 3.6) |
| dropoff_zone_key | SMALLINT | K | DOLocationID | như trên |
| vendor_key | SMALLINT | K | VendorID + pickup_date | Tra `dim_vendor` theo mã **và** khoảng hiệu lực (SCD2, mục 6) |
| payment_type_key | SMALLINT | K | payment_type | `payment_type + 1` (vì mã 0 là Flex, xem 4.5) |
| rate_code_key | SMALLINT | K | RatecodeID | Mã 1–6, 99 giữ nguyên; NULL (Flex) → −1 |
| passenger_group_key | SMALLINT | K | passenger_count | Ánh xạ theo 4.7 |
| distance_band_key | SMALLINT | K | trip_distance | Ánh xạ theo 4.8 |
| pickup_datetime | TIMESTAMP | D | tpep_pickup_datetime | Giữ nguyên để lọc tới phút khi cần |
| dropoff_datetime | TIMESTAMP | D | tpep_dropoff_datetime | Giữ nguyên |
| is_store_and_forward | BOOLEAN | F | store_and_fwd_flag | Y → true, N → false, NULL (Flex) → NULL |
| passenger_count | SMALLINT | A | passenger_count | Giữ NULL cho Flex; **không** tự điền (mục 3.1) |
| trip_distance | DOUBLE | A | trip_distance | Dặm |
| trip_duration_min | DOUBLE | A | dropoff − pickup | Phút |
| trip_speed_mph | DOUBLE | N | dẫn xuất | `trip_distance / (trip_duration_min/60)`; NULL nếu thời lượng = 0. KPI tốc độ dùng `SUM(distance)/SUM(giờ)`, không lấy trung bình cột này |
| fare_amount | DECIMAL(12,2) | A | fare_amount | Cước theo đồng hồ |
| extra | DECIMAL(12,2) | A | extra | |
| mta_tax | DECIMAL(12,2) | A | mta_tax | |
| tip_amount | DECIMAL(12,2) | A | tip_amount | Chỉ phản ánh tip thẻ (mục 3.4) |
| tolls_amount | DECIMAL(12,2) | A | tolls_amount | |
| improvement_surcharge | DECIMAL(12,2) | A | improvement_surcharge | |
| congestion_surcharge | DECIMAL(12,2) | A | congestion_surcharge | **Giữ NULL** ở chuyến Flex: null ở đây là "chưa ghi", không phải 0 (mục 3.9) |
| airport_fee | DECIMAL(12,2) | A | Airport_fee | Đổi tên snake_case; giữ NULL ở Flex |
| cbd_congestion_fee | DECIMAL(12,2) | A | cbd_congestion_fee | **2024 gán 0** (cột chưa tồn tại, quy tắc 12 mục 4.2) |
| total_amount | DECIMAL(12,2) | A | total_amount | Giữ **số gốc** của nguồn |
| component_sum_amount | DECIMAL(12,2) | A | dẫn xuất | `fare + extra + mta_tax + tip + tolls + improvement + COALESCE(congestion,0) + COALESCE(airport_fee,0) + cbd` |
| revenue_amount | DECIMAL(12,2) | A | dẫn xuất | **Doanh thu dùng cho mọi KPI**; công thức theo Quyết định 1 (mục 7.1) |
| unallocated_amount | DECIMAL(12,2) | A | dẫn xuất | `revenue_amount − component_sum_amount`: phần doanh thu không gán được vào thành phần nào (chủ yếu 2,50 USD congestion của Flex). Cần cho NC3 |
| is_flex_fare | BOOLEAN | F | payment_type | `payment_type = 0` |
| is_total_consistent | BOOLEAN | F | dẫn xuất | `ABS(total_amount − component_sum_amount) <= 0.01` (quy tắc C01) |
| is_distance_outlier | BOOLEAN | F | trip_distance | `> 100` dặm (4.483 dòng, mục 3.3) |
| is_speed_outlier | BOOLEAN | F | dẫn xuất | `trip_speed_mph > 80` (26.945 dòng, quy tắc C02) |
| is_duration_outlier | BOOLEAN | F | dẫn xuất | `trip_duration_min > 180` (43.750 dòng, mục 3.2) |
| is_high_amount | BOOLEAN | F | total_amount | `> 500` USD (2.041 dòng, mục 3.4) |
| source_file | VARCHAR | D | filename | Truy vết file Parquet |
| batch_id | VARCHAR | D | – | Mã lần chạy ETL |
| dw_loaded_at | TIMESTAMP | D | – | Thời điểm nạp |

Mọi cột tiền giữ riêng (không gộp) vì yêu cầu NC3 phải tách doanh thu mỗi chuyến theo thành phần, gồm cả phí CBD từ 2025.

### 3.3 Measure dẫn xuất (định nghĩa ở Power BI / bảng agg)

| Measure | Công thức | Ghi chú |
|---|---|---|
| Số chuyến | `COUNT(*)` / `SUM(trip_count)` | |
| Doanh thu | `SUM(revenue_amount)` | |
| Doanh thu/chuyến | `SUM(revenue_amount) / SUM(trip_count)` | Non-additive |
| Tỷ lệ tip | `SUM(tip_amount) / SUM(fare_amount)` với `payment_type_code = 1` | Profiling: tip TB chuyến thẻ 4,37 USD (2024), 4,34 USD (2025) |
| Tốc độ TB | `SUM(trip_distance) / SUM(trip_duration_min/60)` với 3 cờ ngoại lai = false | Trung vị tốc độ 9,26 mph, P99 34,52 mph (mục 3.3) |
| Quãng đường TB | `SUM(trip_distance) / COUNT(*)` với `is_distance_outlier = false` | Có ngoại lai thì TB 2025 là 6,84 dặm, bỏ ngoại lai còn 3,40 dặm (mục 3.11) |

---

## 4. Các bảng dimension

Quy ước chung (giống `olist_dbt/models/marts/dim_*.sql`):
- Khoá surrogate kiểu số nguyên.
- Dòng **khoá 0 = Unknown** dùng khi tra không khớp, để fact không bao giờ có khoá NULL.
- Mỗi bảng có `source_system = 'nyc_tlc'` và `dw_updated_at`.

### 4.1 `dim_date` (SCD Type 0)
- **Khoá:** `date_key` = `yyyymmdd`.
- **Phạm vi:** lịch liên tục từ **2024-01-01 đến 2026-01-01**. Pickup ngoài 2024–2025 đã bị loại; chuyến > 24 giờ cũng bị loại nên dropoff muộn nhất là 2026-01-01.
- **Thuộc tính:** full_date, day_of_month, day_of_week_number (ISO, thứ Hai = 1), day_of_week_name, is_weekend, week_of_year, month_number, month_name, year_month, quarter_number, year_quarter, calendar_year, month_date_key (date_key của ngày đầu tháng, để bảng agg theo tháng nối được vào `dim_date`).
- **Tuỳ chọn:** `is_us_holiday` cần danh sách ngày lễ NYC (nguồn ngoài, **cần kiểm tra**).
- **Phân cấp:** full_date → year_month → year_quarter → calendar_year; full_date → day_of_week_name.
- **Dòng đặc biệt:** `0 Unknown` (như Olist; ở đây không cần −1 "Not yet happened" vì chuyến luôn có cả giờ đón và giờ trả).
- **Vai:** pickup (mặc định) và dropoff, qua view `dwh.dim_pickup_date` và `dwh.dim_dropoff_date`.

### 4.2 `dim_time`: giờ trong ngày (SCD Type 0)
Lý do tách giờ khỏi ngày: yêu cầu CB2 lọc doanh thu "tại một giờ" và CB4 theo "buổi trong ngày", nhưng không yêu cầu phân tích tới phút. Gộp ngày và giờ thành một dimension sẽ nhân số dòng lên 24 lần mà không thêm thuộc tính mới. Nên dùng `dim_time` cấp giờ (24 dòng), còn giờ chính xác vẫn giữ ở `fact_trip.pickup_datetime`.

| hour_key | hour_of_day | hour_label | day_part (đề xuất) | day_part_order | is_peak_hour |
|---|---|---|---|---|---|
| 0 | NULL | Unknown | Unknown | 0 | false |
| 1–6 | 0–5 | 00:00–00:59 … | Đêm | 4 | false |
| 7–12 | 6–11 | | Sáng | 1 | false |
| 13–17 | 12–16 | | Chiều | 2 | false |
| 18–22 | 17–21 | | Tối | 3 | **true cho giờ 17, 18** |
| 23–24 | 22–23 | | Đêm | 4 | false |

- `hour_key = hour_of_day + 1`, để khoá 0 dành cho Unknown (giờ 0 là giờ thật).
- **Ranh giới buổi** là đề xuất, nhóm chốt ở buổi họp. Căn cứ: giờ cao điểm 17–18h (6.104.414 và 6.428.945 chuyến), thấp nhất 4h sáng (604.740 chuyến) (mục 2.6).
- Vai: pickup và dropoff (view `dim_pickup_time`, `dim_dropoff_time`).

### 4.3 `dim_zone` (SCD Type 1; 2 vai đón/trả)
Nguồn: `taxi_zone_lookup.csv` (265 dòng). Đọc với `keep_default_na=False` (pandas) hoặc đặt nullstr khác rỗng (DuckDB) để "N/A" không bị hiểu thành NULL (mục 2.5).

| Cột | Mô tả |
|---|---|
| zone_key | = LocationID (1–265); 0 = Unknown. Dùng thẳng LocationID vì đây là mã số nguyên ổn định, shapefile cũng nối theo nó. Bảng Type 1 nên không cần khoá surrogate riêng |
| location_id | LocationID gốc (natural key) |
| zone_name | Tên zone gốc |
| zone_display_name | Tên **duy nhất** để hiển thị: zone trùng tên thì thêm mã, ví dụ "Corona (56)", "Corona (57)", và 103/104/105 (mục 2.5) |
| borough | Borough đã làm sạch: Manhattan, Queens, Brooklyn, Bronx, Staten Island, EWR, **Unknown** (264), **Outside NYC** (265, nguồn ghi "N/A") |
| borough_group | Nhóm hiển thị trên dashboard: 5 borough của đề + nhóm còn lại theo **Quyết định 3** |
| service_zone | Boro Zone, Yellow Zone, Airports, EWR, N/A |
| is_airport | true cho zone 1 (EWR), 132 (JFK), 138 (LaGuardia) |
| is_mappable | true nếu LocationID có trong shapefile (1–263). 264, 265 = false (mục 2.5) |
| is_special_zone | true cho 264, 265 (không phải địa điểm thật) |

- **Phân cấp:** zone_display_name → borough → borough_group.
- **Vai:** view `dwh.dim_pickup_zone` và `dwh.dim_dropoff_zone`, cùng nguồn, đổi tên cột có tiền tố `pickup_` và `dropoff_` để Power BI có hai quan hệ cùng active.
- **Nối theo LocationID**, không nối theo tên (tên không duy nhất).
- **Bản đồ:** shapefile EPSG:2263 phải đổi sang EPSG:4326 trước khi đưa vào Power BI.

### 4.4 `dim_vendor` (SCD Type 2 lai, xem mục 6)

| vendor_key | vendor_code | vendor_label_de_bai | vendor_name (Type 2) | vendor_current_name (Type 1) | vendor_group | effective_from | effective_to | is_current |
|---|---|---|---|---|---|---|---|---|
| 0 | NULL | Unknown | Unknown | Unknown | Unknown | 1900-01-01 | 9999-12-31 | true |
| 1 | 1 | CMT | Creative Mobile Technologies | Creative Mobile Technologies | CMT | 1900-01-01 | 9999-12-31 | true |
| 2 | 2 | VTS | VTS (tên theo đề bài) | Curb Mobility | VTS / Curb | 1900-01-01 | *mốc đổi tên* | false |
| 3 | 2 | VTS | Curb Mobility | Curb Mobility | VTS / Curb | *mốc đổi tên* | 9999-12-31 | true |
| 4 | 6 | – | Myle Technologies | Myle Technologies | Khác | 1900-01-01 | 9999-12-31 | true |
| 5 | 7 | – | Helix | Helix | Khác | 1900-01-01 | 9999-12-31 | true |

Cách hiển thị (lưu ý dễ sai số 1 của task):
- Biểu đồ CB2 dùng `vendor_group`, gồm CMT, VTS / Curb và Khác. Mã 6 và 7 chỉ chiếm 562.182 dòng (0,63%, mục 3.8) nên gộp vào "Khác", có chú thích tên.
- Tooltip hiện `vendor_current_name`.

Phân bố theo vendor (mục 2.6): mã 2 là 77,90%, mã 1 là 21,47%, mã 7 là 0,60%, mã 6 là 0,03%. Mã 6 là 100% Flex (mục 3.1).

### 4.5 `dim_payment_type` (Type 0)
`payment_type_key = payment_type_code + 1`. Không dùng thẳng mã nguồn làm khoá vì **mã 0 là Flex Fare** và sẽ đụng dòng Unknown khoá 0.

| payment_type_key | payment_type_code | payment_type_name | payment_group | is_tip_recorded | Số dòng (mục 2.6) |
|---|---|---|---|---|---|
| 0 | NULL | Unknown (không khớp) | Unknown | false | – |
| 1 | 0 | Flex Fare (đặt qua ứng dụng) | Flex Fare | false | 15.703.126 (17,47%) |
| 2 | 1 | Credit card | Thẻ | **true** | 61.506.159 (68,42%) |
| 3 | 2 | Cash | Tiền mặt | false | 10.194.433 (11,34%) |
| 4 | 3 | No charge | Khác | false | 599.890 (0,67%) |
| 5 | 4 | Dispute | Khác | false | 1.888.707 (2,10%) |
| 6 | 5 | Unknown (mã nguồn) | Khác | false | 7 |
| 7 | 6 | Voided trip | Khác | false | 0 (có trong data dictionary, không có trong dữ liệu) |

Số dòng ở đây là trước khi làm sạch. Sau khi loại, các nhóm sẽ giảm; ví dụ 60,7% chuyến cước âm thuộc Flex và 24,7% thuộc Dispute (mục 3.4). Số sau làm sạch: **cần kiểm tra**.

### 4.6 `dim_rate_code` (Type 0)

| rate_code_key | rate_code_id | rate_code_name | Số dòng (mục 2.6) |
|---|---|---|---|
| 0 | – | Unknown (không khớp) | – |
| −1 | NULL | **Flex – không ghi rate code** | 15.703.126 (17,47%) |
| 1 | 1 | Standard rate | 68.944.012 (76,70%) |
| 2 | 2 | JFK | 2.704.804 (3,01%) |
| 3 | 3 | Newark | 280.643 (0,31%) |
| 4 | 4 | Nassau or Westchester | 217.870 (0,24%) |
| 5 | 5 | Negotiated fare | 770.369 (0,86%) |
| 6 | 6 | Group ride | 127 |
| 99 | 99 | Null/unknown (đồng hồ ghi 99) | 1.271.371 (1,41%) |

Ba thành viên "không biết" được giữ **tách biệt** vì nguyên nhân khác nhau:
- 0: lỗi tra cứu trong ETL.
- −1: chuyến Flex, theo thiết kế của nguồn.
- 99: mã nguồn "Null/unknown".

### 4.7 `dim_passenger_group` (Type 0)

| passenger_group_key | passenger_group_name | Điều kiện trên passenger_count | Số dòng nguồn (mục 2.6, 3.5) |
|---|---|---|---|
| 0 | Unknown (không khớp) | – | – |
| −1 | Flex – không ghi | NULL | 15.703.126 |
| 1 | Một khách | 1 | 58.046.103 |
| 2 | Nhóm 2–4 | 2–4 | 14.671.081 |
| 3 | Nhóm 5 trở lên | 5–6 | 810.166 |
| 4 | Không hợp lệ (0 hoặc 7–9) | 0 hoặc 7–9 | 661.846 |

- Số dòng nhóm 2–4, 5–6 và "Không hợp lệ" là tổng cộng từ phân bố passenger_count ở mục 2.6 (ví dụ 2–4 = 10.537.399 + 2.489.258 + 1.644.424). Tổng 0, 7–9 và NULL = 16.364.972, khớp quy tắc 7 mục 4.2.
- Đề gọi nhóm cuối là "5 trở lên". Thiết kế chỉ tính 5–6 vì 7–9 khách (430 chuyến) gần như chắc là lỗi nhập (mục 3.5). Quy tắc 7 mục 4.2 xếp 0, > 6 và NULL vào nhóm "Unknown".
- Fact vẫn giữ `passenger_count` gốc, nên đổi ranh giới không cần nạp lại fact.

### 4.8 `dim_distance_band` (Type 0, ranh giới đề xuất)

| distance_band_key | distance_band_name | lower_mi (>) | upper_mi (≤) | sort_order |
|---|---|---|---|---|
| 0 | Unknown | – | – | 0 |
| 1 | ≤ 1 dặm | 0 | 1 | 1 |
| 2 | 1–2 dặm | 1 | 2 | 2 |
| 3 | 2–5 dặm | 2 | 5 | 3 |
| 4 | 5–10 dặm | 5 | 10 | 4 |
| 5 | 10–20 dặm | 10 | 20 | 5 |
| 6 | 20–100 dặm | 20 | 100 | 6 |
| 7 | > 100 dặm (ngoại lai) | 100 | – | 7 |

- **Căn cứ:** P25 = 1,03; trung vị = 1,80; P75 = 3,53; P99 = 19,80 dặm (mục 3.10). Các mốc 1, 2, 5 chia phần đông chuyến; mốc 20 xấp xỉ P99; mốc 100 trùng ngưỡng ngoại lai của profiling.
- `trip_distance ≤ 0` đã bị loại khỏi fact nên không có dải "0 dặm".
- Số chuyến mỗi dải: **cần kiểm tra**.

---

## 5. Bảng tổng hợp cho Power BI

Lý do: fact có khoảng 84 triệu dòng, nặng khi import vào Power BI. Mỗi trang dashboard chỉ cần một vài chiều, nên dựng sẵn các bảng tổng hợp ở `dwh`. Mọi bảng đều tính từ `fact_trip`, nên số liệu khớp nhau.

**Bộ measure chuẩn M** (có trong mọi bảng agg, trừ khi ghi khác):

| Nhóm | Measure |
|---|---|
| Số chuyến và khách | trip_count, passenger_sum, passenger_known_trip_count |
| Tiền | revenue_amount, total_amount, fare_amount, extra, mta_tax, tip_amount, tolls_amount, improvement_surcharge, congestion_surcharge, airport_fee, cbd_congestion_fee, unallocated_amount |
| Quãng đường và thời lượng (bỏ chuyến `is_distance_outlier`) | distance_trip_count, trip_distance_sum, trip_duration_min_sum |
| Tip, chỉ chuyến thẻ | card_trip_count, tip_card_amount, fare_card_amount |
| Tốc độ (bỏ 3 cờ ngoại lai) | speed_trip_count, speed_distance_sum, speed_hours_sum |

| Bảng | Grain (khoá) | Measure | Phục vụ |
|---|---|---|---|
| `agg_trip_day` | pickup_date_key × pickup_zone_key × vendor_key × payment_type_key | M | CB1, CB2 (ngày/tháng/năm), CB3, CB6, CB8, NC2, NC3, NC4, NC5b |
| `agg_trip_hour` | pickup_date_key × pickup_hour_key × pickup_zone_key × vendor_key | trip_count, revenue_amount, total_amount | CB2 (theo giờ), NC5b (xu hướng giờ) |
| `agg_zone_activity_hour` | date_key × hour_key × zone_key × activity_role ('Đón' / 'Trả') | trip_count, revenue_amount | CB4, CB6, NC5a (bản đồ đón và trả) |
| `agg_route_month` | month_date_key × pickup_zone_key × dropoff_zone_key | trip_count, revenue_amount, trip_distance_sum, distance_trip_count | CB7 (top n tuyến) |
| `agg_trip_profile_month` | month_date_key × passenger_group_key × rate_code_key × distance_band_key × payment_type_key | M | CB5, NC1, NC2 (cơ cấu) |

- **Kích thước thật của từng bảng: cần kiểm tra** trên 2024-01, rồi nhân 24.
  - Nếu `agg_trip_hour` hoặc `agg_zone_activity_hour` quá lớn, hạ cấp zone xuống borough.
  - Hoặc dùng DirectQuery cho trang chi tiết.
- **Chuyển dữ liệu sang Power BI:** export Parquet/CSV từ DuckDB hoặc nối qua ODBC; nhóm dashboard (Task 3 tuần sau) chọn. **Cần kiểm tra.**

---

## 6. SCD

| Dimension | Loại | Lý do |
|---|---|---|
| dim_date, dim_time | 0 | Thuộc tính lịch không đổi |
| dim_payment_type, dim_rate_code, dim_passenger_group, dim_distance_band | 0 (nhãn sửa thì Type 1) | Danh mục mã cố định theo data dictionary, hoặc do nhóm tự định nghĩa |
| dim_zone | 1 | Lookup có thể được TLC chỉnh tên. Đề không yêu cầu lịch sử tên zone |
| **dim_vendor** | **2 lai (Type 2 + cột Type 1)** | Ví dụ thật: mã 2 đề gọi là **VTS**, data dictionary hiện hành gọi là **Curb Mobility** (mục 2.3) |

**Cách làm Type 2 ở `dim_vendor`:**
1. **Natural key:** `vendor_code`. Khoá surrogate `vendor_key` (mục 4.4).
2. Khi tên đổi, đóng dòng cũ (`effective_to = mốc`, `is_current = false`) và thêm dòng mới (`effective_from = mốc`, `is_current = true`). Trong dbt dùng `snapshot` trên seed `vendor_seed.csv` (mỗi lần sửa seed là một phiên bản), hoặc viết tay 2 bước UPDATE + INSERT.
3. **Nạp fact:** tra theo `vendor_code` **và** `pickup_datetime` trong khoảng [effective_from, effective_to). Không tra theo dòng hiện hành.
4. **Cột Type 1 `vendor_current_name`:** ghi đè trên mọi phiên bản, để báo cáo "theo tên hiện tại" không bị tách vendor 2 làm hai dòng.

**Vấn đề còn mở (cần kiểm tra):** dữ liệu chuyến không chứa tên vendor, nên **mốc đổi tên không suy ra được từ dữ liệu**. Profiling chỉ biết bản data dictionary ngày 18/03/2025 đã gọi mã 2 là Curb Mobility (mục 2.3). Có hai cách:
- (a) Tìm mốc trong lịch sử các bản data dictionary của TLC. Nếu mốc nằm trước 2024, mọi chuyến sẽ trỏ vào dòng Curb, nhưng cơ chế SCD2 vẫn được minh hoạ đúng.
- (b) Tạm dùng mốc 2025-03-18 (ngày bản data dictionary) như **giả định**, ghi rõ trong báo cáo.

Nếu nhóm không muốn mạo hiểm với mốc giả định thì làm **Type 1** (một dòng mỗi mã, `vendor_label_de_bai` = 'VTS', `vendor_current_name` = 'Curb Mobility'). Lý do hợp lệ: nguồn không cung cấp thời điểm đổi tên, và đổi tên thương mại không làm đổi ý nghĩa phân tích. **Nhóm chốt ở buổi họp** (đi kèm 3 quyết định chính).

---

## 7. Ba quyết định cần chốt Thứ Sáu

### 7.1 Quyết định 1: định nghĩa doanh thu

**Số liệu (mục 3.9):**
- 28.848.843 dòng (32,09%) có `total_amount` lệch tổng thành phần quá 0,01 USD.
- Nhóm **Flex** lệch 13.350.783 dòng (85,0% chuyến Flex). Mức phổ biến nhất là **+2,50 USD** (11.475.389 dòng): congestion_surcharge NULL nhưng total đã gồm 2,50.
- Nhóm **không Flex** lệch 15.498.060 dòng, chủ yếu **VendorID 1**: −2,50 (8.905.987 dòng) là congestion; −3,25 (5.143.581 dòng) là congestion + CBD 0,75; ngoài ra −4,25, −5,00, −1,75. Tức là total của VendorID 1 **không cộng** các phụ phí này.

| | Phương án A: `total_amount` nguyên trạng | Phương án B: doanh thu chuẩn hoá |
|---|---|---|
| Công thức | `revenue_amount = total_amount` | `revenue_amount = CASE WHEN is_flex_fare THEN total_amount ELSE component_sum_amount END` |
| Ưu | Đơn giản; đúng định nghĩa TLC "tổng khách trả"; không cần giải thích | Đưa VendorID 1 về cùng quy ước với VendorID 2. Chuyến Flex vẫn đúng vì thành phần thiếu congestion nhưng total có đủ |
| Nhược | Doanh thu VendorID 1 thấp hơn **có hệ thống** (thiếu 2,50–5,00 USD mỗi chuyến), làm sai CB2 (so sánh vendor) và NC3 | Thêm một bước tính; vẫn là kết quả thực nghiệm, TLC chưa xác nhận (mục 3.9, 5.3) |
| Còn lệch sau xử lý | 32,09% (như cũ) | **Cần kiểm tra**: đo `is_total_consistent` sau chuẩn hoá trên 2024-01 (tháng này lệch 25,70%, Phụ lục D) |

**Khuyến nghị: B.** Vẫn giữ `total_amount`, `component_sum_amount` và `unallocated_amount` trong fact, để CB8 hiện chênh lệch giữa hai định nghĩa và báo cáo minh bạch.

Hệ quả kèm theo (không đổi giữa A và B):
- Chuyến cước âm (100% VendorID 2, khả năng là hoàn tiền) **bị loại khỏi fact** theo quy tắc 2. Doanh thu là doanh thu gộp, chưa trừ hoàn tiền.
- Phân tích hoàn tiền (nếu cần) lấy từ `audit.trip_reject`.

### 7.2 Quyết định 2: nhóm Flex Fare trong CB3 và CB5

**Số liệu (mục 3.1, 3.11):**
- 15.703.126 dòng (17,47%) thiếu đồng thời passenger_count, RatecodeID, store_and_fwd_flag, congestion_surcharge và Airport_fee. 100% trong số đó là payment_type = 0.
- Tỷ lệ tăng từ **9,94% (2024) lên 23,83% (2025)**; theo tháng 4,73%–28,06%.
- Tỷ lệ thẻ "giảm" từ 73,97% xuống 63,74% chủ yếu do Flex. Trong nhóm không Flex, tỷ lệ thẻ thực tế tăng (82,13% lên 83,68%).

| | Phương án A: thành viên riêng "Flex – không ghi" | Phương án B: loại Flex khỏi các phân tích thiếu dữ liệu |
|---|---|---|
| CB3 (payment) | Flex Fare là một loại thanh toán riêng (mã 0) | Như A: đây là mã nguồn hợp lệ, không có lý do loại |
| CB5 (nhóm khách × rate code) | Hiện cột "Flex – không ghi" (khoá −1) cạnh các nhóm | Lọc `is_flex_fare = false`, ghi chú "phủ 82,53% chuyến" (= 100% − 17,47%) |
| Ưu | Tổng khớp với CB1; người xem thấy rõ dữ liệu thiếu tăng theo năm; không tự điền giá trị (đúng khuyến nghị mục 3.1) | Biểu đồ gọn; tỷ trọng các nhóm khách "sạch" hơn |
| Nhược | Biểu đồ có thêm một cột lớn (tới 28,06% chuyến ở một số tháng 2025) | So sánh 2024 với 2025 bị lệch vì tỷ lệ Flex khác nhau; tổng không khớp các trang khác |

**Khuyến nghị: A**, kèm slicer "Bỏ Flex" (mặc định tắt) để người xem tự chọn. NC1 (tip theo rate code) tự động không có Flex vì tip chỉ tính trên chuyến thẻ.

### 7.3 Quyết định 3: EWR và zone 264, 265

**Số liệu (mục 2.5, 3.6):**

| Nhóm | Lượt đón | Lượt trả |
|---|---|---|
| EWR (Newark, zone 1) | 11.996 | 206.095 |
| Zone 264 (Unknown) | 203.073 | 291.548 |
| Zone 265 (Outside of NYC) | 46.171 | 402.976 |

Shapefile chỉ có 263 polygon (LocationID 1–263), **không có 264, 265**.

| | Phương án A: giữ riêng từng nhóm | Phương án B: gộp "Khác / Không xác định" |
|---|---|---|
| Hiển thị borough | 8 giá trị: 5 borough + EWR + Unknown + Outside NYC | 6 giá trị: đúng 5 borough của đề + "Khác" |
| Ưu | Giữ được ý nghĩa: EWR là sân bay thật (206.095 lượt trả), khác hẳn 264/265 | Khớp đúng danh sách borough trong đề; biểu đồ gọn |
| Nhược | Biểu đồ có 3 thanh rất nhỏ cạnh Manhattan (87,02% lượt đón) | Mất thông tin sân bay Newark; trộn địa điểm thật với dữ liệu không xác định |

**Khuyến nghị: lưu cả hai trong `dim_zone`.**
- `borough` theo A, dùng cho phân tích chi tiết.
- `borough_group` theo B, mặc định trên dashboard tổng quan.
- Phân tích sân bay dùng `is_airport` / `service_zone`, nên EWR không bị mất.

**Hiển thị trên bản đồ (NC5a):**
- Chỉ vẽ zone `is_mappable = true`.
- Bên cạnh bản đồ có thẻ "Ngoài bản đồ: x lượt đón / y lượt trả" (zone 264, 265).
- Zone 103, 104 có polygon nhưng không có chuyến (mục 2.5), hiện màu trống.

---

## 8. Thứ tự nạp, bảng reject và kiểm thử

**Thứ tự nạp:**
1. Seed và dimension tĩnh: `dim_date`, `dim_time`, `dim_payment_type`, `dim_rate_code`, `dim_passenger_group`, `dim_distance_band`.
2. `dim_zone` (từ lookup).
3. `dim_vendor` (seed + snapshot).
4. `fact_trip`.
5. Các bảng `agg_*`.

Chạy trên **2024-01 trước**, ổn rồi mới chạy đủ 24 tháng.

**Quy tắc loại** (từ profiling mục 4.2, dòng loại ghi vào `audit.trip_reject` với `reject_reason`):

| Mã | Điều kiện | Số dòng (24 tháng) |
|---|---|---|
| R1 | Pickup ngoài 01/01/2024–31/12/2025, dropoff < pickup, hoặc chuyến > 24 giờ | 4.451 |
| R2 | trip_distance ≤ 0, fare_amount < 0 hoặc total_amount ≤ 0 | 5.468.851 |
| R3 | Trùng khoá 7 cột (giữ một bản) | 16 |
| R4 *(đề xuất, chốt cùng Task 2)* | total_amount > 1.000 USD hoặc fare_amount > 1.000 USD | 128 / 91 (phần giao nhau: **cần kiểm tra**) |

**Các test chính** (dbt test, phối hợp Task 2):
- Đối soát: `số dòng staging = số dòng fact_trip + số dòng audit.trip_reject`, theo từng `source_file`.
- Mọi khoá ngoại của fact khác NULL và tồn tại trong dimension; tỷ lệ khoá 0 (Unknown) dưới ngưỡng (đề xuất 0,01%, **cần kiểm tra**).
- `dim_vendor`: mỗi `vendor_code` có đúng một dòng `is_current = true`, các khoảng hiệu lực không chồng nhau.
- Tổng `trip_count` và `revenue_amount` của từng bảng `agg_*` bằng tổng trên `fact_trip`.
- `is_flex_fare = true` thì `rate_code_key = -1` và `passenger_group_key = -1` (kiểm tra lại giả định null có hệ thống).

---

## 9. Truy vấn mẫu

**CB2: doanh thu theo borough × vendor lúc 17h các ngày tháng 3/2025**
```sql
select z.borough, v.vendor_group, sum(a.revenue_amount) as revenue, sum(a.trip_count) as trips
from dwh.agg_trip_hour a
join dwh.dim_date d   on d.date_key = a.pickup_date_key
join dwh.dim_time t   on t.hour_key = a.pickup_hour_key
join dwh.dim_zone z   on z.zone_key = a.pickup_zone_key
join dwh.dim_vendor v on v.vendor_key = a.vendor_key
where d.year_month = '2025-03' and t.hour_of_day = 17
group by all order by revenue desc;
```

**NC1: tỷ lệ tip và tốc độ trung bình theo rate code**
```sql
select r.rate_code_name,
       sum(a.tip_card_amount) / nullif(sum(a.fare_card_amount), 0) as tip_ratio,
       sum(a.speed_distance_sum) / nullif(sum(a.speed_hours_sum), 0) as avg_speed_mph,
       sum(a.trip_count) as trips
from dwh.agg_trip_profile_month a
join dwh.dim_rate_code r on r.rate_code_key = a.rate_code_key
group by all order by trips desc;
```

**CB7: top 10 tuyến năm 2025**
```sql
select pz.zone_display_name || ' → ' || dz.zone_display_name as route, sum(a.trip_count) as trips
from dwh.agg_route_month a
join dwh.dim_date d on d.date_key = a.month_date_key
join dwh.dim_zone pz on pz.zone_key = a.pickup_zone_key
join dwh.dim_zone dz on dz.zone_key = a.dropoff_zone_key
where d.calendar_year = 2025 and not pz.is_special_zone and not dz.is_special_zone
group by all order by trips desc limit 10;
```

---

## 10. Việc cần kiểm tra trên 2024-01

| # | Việc | Phục vụ |
|---|---|---|
| 1 | Tỷ lệ dòng còn `is_total_consistent = false` sau chuẩn hoá doanh thu (Phương án B) | Quyết định 1 |
| 2 | Tổng doanh thu tháng theo A và B; chênh lệch theo vendor | Quyết định 1, CB8 |
| 3 | Số dòng thật của 5 bảng `agg_*` (nhân 24 để ước lượng) | Mục 5 |
| 4 | Số chuyến mỗi dải quãng đường và mỗi buổi trong ngày | 4.2, 4.8 |
| 5 | Số chuyến sau làm sạch theo payment_type | 4.5 |
| 6 | Phần giao nhau giữa total > 1.000 và fare > 1.000 USD | R4 |
| 7 | Mốc đổi tên vendor 2 trong lịch sử data dictionary TLC | Mục 6 |
| 8 | Doanh thu T5 so với T6 (2024 và 2025); kỳ "số chuyến gần như không đổi" cho NC3 | NC2, NC3 (sau khi nạp đủ 24 tháng) |

---

## 11. Dàn ý trình bày 10 phút (họp Thứ Sáu 20/11)

| Phút | Nội dung | Cần nhóm làm gì |
|---|---|---|
| 0–1 | Mục tiêu: chốt DDS để tuần sau dựng kho; 15% điểm | – |
| 1–3 | Grain + sơ đồ star (mục 1): 1 fact, 8 dimension, Unknown = 0, Flex = −1 | Đồng ý grain "một chuyến hợp lệ" |
| 3–4 | Ma trận yêu cầu: 13 yêu cầu đều trỏ tới bảng/cột; 5 bảng agg | Góp ý thiếu sót |
| 4–6 | Quyết định 1: doanh thu, A hay B (số liệu 32,09% lệch; VendorID 1 thiếu phụ phí) | **Biểu quyết** |
| 6–7 | Quyết định 2: Flex, A hay B (17,47%; 9,94% lên 23,83%) | **Biểu quyết** |
| 7–8 | Quyết định 3: EWR/264/265 (`borough` + `borough_group`, thẻ ngoài bản đồ) | **Biểu quyết** |
| 8–9 | SCD vendor: Type 2 với mốc giả định, hay Type 1 | **Biểu quyết** |
| 9–10 | Ranh giới buổi và dải quãng đường; việc giao: Task 2 (test), Task 3 (staging, cột cần có), Task 4 cập nhật bản chốt | Chốt người và hạn |

**Sau họp:** cập nhật mục 4.2, 4.8, 6, 7 theo kết quả biểu quyết, đổi trạng thái đầu file thành "Bản chốt", push lên `taxi/t4-thiet-ke`.
