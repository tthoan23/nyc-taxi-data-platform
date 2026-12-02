# Power Query (M)

Mã M cho từng bảng, sinh từ schema thật của parquet. Thư mục dữ liệu là **tham số** `ThuMucDuLieu` = `C:\nyc-taxi\export\`; đổi tham số là mọi truy vấn trỏ sang thư mục mới (mã tự thêm hoặc bớt dấu `\` cuối).

## Cách tạo

1. **Transform data** để mở Power Query Editor.
2. Tạo tham số: **Manage Parameters > New Parameter**, Name `ThuMucDuLieu`, Type `Text`, Current Value `C:\nyc-taxi\export\`. (Hoặc New Source > Blank Query, mở Advanced Editor và dán mã của mục `ThuMucDuLieu` bên dưới.)
3. Với mỗi bảng: **New Source > Blank Query**, **Advanced Editor**, xóa nội dung, dán mã, **Done**, rồi đổi tên truy vấn đúng như tiêu đề mục.
4. Tạo theo **đúng thứ tự** của danh sách dưới (`dim_location` cần `dim_location_geometry`; `dim_location_dropoff` cần `dim_location`).
5. Chuột phải `dim_location_geometry` > bỏ chọn **Enable load** (truy vấn trung gian, tâm zone đã được ghép vào `dim_location`).
6. **Close & Apply**. Nạp lần đầu `agg_pickup_hourly` (4,1 triệu dòng) và `agg_dropoff_hourly` (3,1 triệu dòng) mất vài chục giây.

## Quy ước kiểu dữ liệu

| Parquet | Kiểu M | Kiểu Power BI |
|---|---|---|
| INTEGER, BIGINT (mọi khóa, số đếm) | `Int64.Type` | Whole number |
| DECIMAL(18,2) (mọi khoản tiền) | `Currency.Type` | Fixed decimal number |
| DOUBLE (tâm zone, tổng quãng đường, tốc độ, tip %) | `type number` | Decimal number |
| VARCHAR, DATE, TIME, TIMESTAMP, BOOLEAN | `type text`, `type date`, `type time`, `type datetime`, `type logical` | Text, Date, Time, Date/time, True/False |

Ép kiểu rõ ràng ở bước `DatKieu` của mọi truy vấn để Power BI không tự đoán kiểu. Fixed decimal cộng tiền chính xác tới 4 chữ số thập phân.

## Truy vấn

### ThuMucDuLieu

Tham số (kiểu Text).

```m
"C:\nyc-taxi\export\" meta [IsParameterQuery = true, IsParameterQueryRequired = true, Type = "Text"]
```

### dim_date

Khóa 0 gán `full_date` = 2023-12-31 (dải ngày liên tục 2023-12-31 → 2026-01-01, 733 dòng, không trống, không trùng) và nhãn `Missing`. Sau Close & Apply: Table tools > **Mark as date table** > cột `full_date`. Cột số `calendar_year`, `month_number`, `quarter_number`, `day_of_month`, `day_of_week_number` của khóa 0 vẫn trống: ô lọc năm sẽ có mục (Blank), bỏ chọn.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_date.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"full_date", type date}, {"day_of_month", Int64.Type}, {"day_of_week_number", Int64.Type}, {"day_of_week_name", type text}, {"month_number", Int64.Type}, {"month_name", type text}, {"quarter_number", Int64.Type}, {"calendar_year", Int64.Type}, {"year_month", type text}, {"year_quarter", type text}, {"is_weekend", type logical}, {"is_holiday", type logical}, {"holiday_name", type text}}),
    // Khóa 0 (Missing) có full_date trống: gán 2023-12-31 để dải ngày liên tục (2023-12-31 → 2026-01-01), dùng được Mark as date table
    GanNgay = Table.ReplaceValue(DatKieu, null, #date(2023, 12, 31), Replacer.ReplaceValue, {"full_date"}),
    // Nhãn "Missing": parquet đã có "Missing" ở day_of_week_name, month_name, year_month, year_quarter của khóa 0; chỉ holiday_name còn trống
    GanNhan = Table.ReplaceValue(
        GanNgay, each [holiday_name], each if [date_key] = 0 then "Missing" else [holiday_name], Replacer.ReplaceValue, {"holiday_name"}
    )
in
    GanNhan
```

### dim_time

Giữ nguyên, khóa 0 là Missing.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_time.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"time_key", Int64.Type}, {"minute_of_day", Int64.Type}, {"full_time", type time}, {"hour_number", Int64.Type}, {"minute_number", Int64.Type}, {"time_period", type text}, {"time_period_order", Int64.Type}})
in
    DatKieu
```

### dim_location_geometry

Truy vấn trung gian, **tắt Enable load**.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_location_geometry.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"location_key", Int64.Type}, {"geometry_type", type text}, {"centroid_lat", type number}, {"centroid_lon", type number}})
in
    DatKieu
```

### dim_location

Bỏ `dw_updated_at`, ghép `centroid_lat`, `centroid_lon`, thêm `location_key_text` và `zone_label`.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_location.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"location_key", Int64.Type}, {"location_id", Int64.Type}, {"zone_name", type text}, {"borough_name", type text}, {"service_zone", type text}, {"location_group", type text}, {"is_airport", Int64.Type}, {"has_geometry", Int64.Type}, {"dw_updated_at", type datetime}}),
    BoCotKyThuat = Table.RemoveColumns(DatKieu, {"dw_updated_at"}),
    // Ghép tâm zone từ dim_location_geometry (zone 0, 264, 265 không có hình nên tâm để trống)
    GhepTam = Table.NestedJoin(BoCotKyThuat, {"location_key"}, dim_location_geometry, {"location_key"}, "tam", JoinKind.LeftOuter),
    MoTam = Table.ExpandTableColumn(GhepTam, "tam", {"centroid_lat", "centroid_lon"}),
    // Văn bản của khóa, dùng làm trường Location của Shape map (khớp thuộc tính location_key của TopoJSON)
    ThemKhoaChu = Table.AddColumn(MoTam, "location_key_text", each Text.From([location_key]), type text),
    // Nhãn zone duy nhất: tên zone trùng (Corona, Governor's Island/Ellis Island/Liberty Island) thêm (LocationID)
    DanhSachTen = List.Buffer(ThemKhoaChu[zone_name]),
    ThemNhan = Table.AddColumn(
        ThemKhoaChu, "zone_label",
        each if List.Count(List.Select(DanhSachTen, (x) => x = [zone_name])) > 1
             then [zone_name] & " (" & Text.From([location_id]) & ")" else [zone_name],
        type text
    )
in
    ThemNhan
```

### dim_location_dropoff

Reference từ `dim_location`, thêm hậu tố ` (trả)` vào tên mọi cột. Vai trò zone trả của `agg_od_monthly`.

```m
// Tạo bằng Reference (chuột phải dim_location > Reference), rồi dán mã này vào Advanced Editor
let
    Nguon = dim_location,
    DoiTen = Table.TransformColumnNames(Nguon, each _ & " (trả)")
in
    DoiTen
```

### dim_vendor

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_vendor.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"vendor_key", Int64.Type}, {"vendor_id", Int64.Type}, {"vendor_name", type text}, {"vendor_label", type text}, {"is_assignment_vendor", Int64.Type}})
in
    DatKieu
```

### dim_rate_code

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_rate_code.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"rate_code_key", Int64.Type}, {"rate_code_id", Int64.Type}, {"rate_code_name", type text}, {"rate_code_group", type text}})
in
    DatKieu
```

### dim_payment_type

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_payment_type.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"payment_type_key", Int64.Type}, {"payment_type_id", Int64.Type}, {"payment_type_name", type text}, {"payment_group", type text}})
in
    DatKieu
```

### dim_trip_profile

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\dim_trip_profile.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"trip_profile_key", Int64.Type}, {"passenger_group", type text}, {"passenger_order", Int64.Type}, {"distance_band", type text}, {"distance_order", Int64.Type}, {"store_and_forward", type text}, {"saf_order", Int64.Type}})
in
    DatKieu
```

### agg_pickup_daily

1.465.096 dòng. Grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\agg_pickup_daily.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"location_key", Int64.Type}, {"vendor_key", Int64.Type}, {"payment_type_key", Int64.Type}, {"rate_code_key", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"valid_trip_count", Int64.Type}, {"revenue_eligible_count", Int64.Type}, {"pickup_eligible_count", Int64.Type}, {"pickup_mappable_count", Int64.Type}, {"passenger_eligible_count", Int64.Type}, {"speed_eligible_count", Int64.Type}, {"tip_eligible_count", Int64.Type}, {"revenue_amount", Currency.Type}, {"recorded_amount", Currency.Type}, {"negative_amount", Currency.Type}, {"passenger_sum", Int64.Type}, {"distance_sum", type number}, {"duration_sum", Int64.Type}, {"speed_sum", type number}, {"tip_pct_sum", type number}, {"tip_amount_sum", Currency.Type}, {"fare_sum_tip", Currency.Type}, {"revenue_fare_amount", Currency.Type}, {"revenue_extra_amount", Currency.Type}, {"revenue_mta_tax", Currency.Type}, {"revenue_tip_amount", Currency.Type}, {"revenue_tolls_amount", Currency.Type}, {"revenue_improvement_surcharge", Currency.Type}, {"revenue_congestion_surcharge", Currency.Type}, {"revenue_airport_fee", Currency.Type}, {"revenue_cbd_congestion_fee", Currency.Type}, {"revenue_residual", Currency.Type}})
in
    DatKieu
```

### agg_pickup_hourly

4.128.824 dòng. Grain: ngày đón × giờ đón × zone đón × Vendor.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\agg_pickup_hourly.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"time_key", Int64.Type}, {"location_key", Int64.Type}, {"vendor_key", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"pickup_eligible_count", Int64.Type}, {"pickup_mappable_count", Int64.Type}, {"revenue_eligible_count", Int64.Type}, {"revenue_amount", Currency.Type}, {"recorded_amount", Currency.Type}})
in
    DatKieu
```

### agg_dropoff_hourly

3.134.080 dòng. Grain: ngày trả × giờ trả × zone trả.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\agg_dropoff_hourly.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"time_key", Int64.Type}, {"location_key", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"dropoff_eligible_count", Int64.Type}, {"dropoff_mappable_count", Int64.Type}})
in
    DatKieu
```

### agg_od_monthly

834.467 dòng. Grain: tháng đón × zone đón × zone trả.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\agg_od_monthly.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"pickup_location_key", Int64.Type}, {"dropoff_location_key", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"valid_trip_count", Int64.Type}})
in
    DatKieu
```

### agg_profile_monthly

4.294 dòng. Grain: tháng đón × Rate Code × Trip Profile.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\agg_profile_monthly.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"rate_code_key", Int64.Type}, {"trip_profile_key", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"valid_trip_count", Int64.Type}, {"passenger_eligible_count", Int64.Type}, {"speed_eligible_count", Int64.Type}, {"speed_sum", type number}, {"tip_eligible_count", Int64.Type}, {"tip_pct_sum", type number}, {"tip_amount_sum", Currency.Type}, {"fare_sum_tip", Currency.Type}})
in
    DatKieu
```

### agg_quality_monthly

82 dòng. Grain: tháng đón × Vendor.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\agg_quality_monthly.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_key", Int64.Type}, {"vendor_key", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"valid_trip_count", Int64.Type}, {"flex_fare_count", Int64.Type}, {"cbd_applicable_count", Int64.Type}, {"pickup_mappable_count", Int64.Type}, {"pickup_mappable_evaluated_count", Int64.Type}, {"dropoff_mappable_count", Int64.Type}, {"dropoff_mappable_evaluated_count", Int64.Type}, {"negative_fare_count", Int64.Type}, {"negative_total_count", Int64.Type}, {"invalid_duration_count", Int64.Type}, {"distance_outlier_count", Int64.Type}, {"speed_outlier_count", Int64.Type}, {"passenger_unknown_count", Int64.Type}, {"total_inconsistent_count", Int64.Type}, {"total_inconsistent_evaluated_count", Int64.Type}, {"fee_component_missing_count", Int64.Type}, {"suspected_duplicate_count", Int64.Type}, {"trips_with_issue_count", Int64.Type}, {"quality_issue_total", Int64.Type}})
in
    DatKieu
```

### cube_revenue

24.319 dòng. Grain: ROLLUP(năm. quý. tháng. ngày) × CUBE(borough đón. Vendor). có dòng tổng ALL.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\cube_revenue.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"date_level", type text}, {"year", Int64.Type}, {"quarter", Int64.Type}, {"month", Int64.Type}, {"day", Int64.Type}, {"borough", type text}, {"vendor_name", type text}, {"recorded_trip_count", Int64.Type}, {"valid_trip_count", Int64.Type}, {"revenue_eligible_count", Int64.Type}, {"pickup_eligible_count", Int64.Type}, {"passenger_eligible_count", Int64.Type}, {"speed_eligible_count", Int64.Type}, {"tip_eligible_count", Int64.Type}, {"pickup_mappable_count", Int64.Type}, {"passenger_sum", Int64.Type}, {"duration_sum", Int64.Type}, {"revenue_amount", Currency.Type}, {"recorded_amount", Currency.Type}, {"negative_amount", Currency.Type}, {"tip_amount_sum", Currency.Type}, {"fare_sum_tip", Currency.Type}, {"revenue_fare_amount", Currency.Type}, {"revenue_extra_amount", Currency.Type}, {"revenue_mta_tax", Currency.Type}, {"revenue_tip_amount", Currency.Type}, {"revenue_tolls_amount", Currency.Type}, {"revenue_improvement_surcharge", Currency.Type}, {"revenue_congestion_surcharge", Currency.Type}, {"revenue_airport_fee", Currency.Type}, {"revenue_cbd_congestion_fee", Currency.Type}, {"revenue_residual", Currency.Type}, {"distance_sum", type number}, {"speed_sum", type number}, {"tip_pct_sum", type number}, {"grouping_id", Int64.Type}})
in
    DatKieu
```

### cube_zone

9.561 dòng. Grain: ROLLUP(nhóm vùng. borough. zone đón) × ROLLUP(năm. quý. tháng). có dòng tổng ALL.

```m
let
    Nguon = Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\") & "\cube_zone.parquet")),
    DatKieu = Table.TransformColumnTypes(Nguon, {{"geo_level", type text}, {"date_level", type text}, {"location_group", type text}, {"borough", type text}, {"zone_name", type text}, {"year", Int64.Type}, {"quarter", Int64.Type}, {"month", Int64.Type}, {"recorded_trip_count", Int64.Type}, {"valid_trip_count", Int64.Type}, {"revenue_eligible_count", Int64.Type}, {"pickup_eligible_count", Int64.Type}, {"passenger_eligible_count", Int64.Type}, {"speed_eligible_count", Int64.Type}, {"tip_eligible_count", Int64.Type}, {"pickup_mappable_count", Int64.Type}, {"passenger_sum", Int64.Type}, {"duration_sum", Int64.Type}, {"revenue_amount", Currency.Type}, {"recorded_amount", Currency.Type}, {"negative_amount", Currency.Type}, {"tip_amount_sum", Currency.Type}, {"fare_sum_tip", Currency.Type}, {"revenue_fare_amount", Currency.Type}, {"revenue_extra_amount", Currency.Type}, {"revenue_mta_tax", Currency.Type}, {"revenue_tip_amount", Currency.Type}, {"revenue_tolls_amount", Currency.Type}, {"revenue_improvement_surcharge", Currency.Type}, {"revenue_congestion_surcharge", Currency.Type}, {"revenue_airport_fee", Currency.Type}, {"revenue_cbd_congestion_fee", Currency.Type}, {"revenue_residual", Currency.Type}, {"distance_sum", type number}, {"speed_sum", type number}, {"tip_pct_sum", type number}, {"grouping_id", Int64.Type}})
in
    DatKieu
```

## Sort by column

Chọn cột ở cột "Sắp xếp", rồi Column tools > **Sort by column** > chọn cột ở cột "Theo". Cột "Theo" là cột ẩn.

| Bảng | Cột cần sắp xếp | Sắp xếp theo | Ghi chú |
|---|---|---|---|
| `dim_date` | `month_name` | `month_number` | January … December thay cho A–Z |
| `dim_date` | `day_of_week_name` | `day_of_week_number` | Thứ Hai … Chủ Nhật |
| `dim_time` | `time_period` | `time_period_order` | Early Morning … Night |
| `dim_trip_profile` | `passenger_group` | `passenger_order` | Solo, Small Group, Large Group, Unknown |
| `dim_trip_profile` | `distance_band` | `distance_order` | Short … Invalid |
| `dim_trip_profile` | `store_and_forward` | `saf_order` | Y, N, Unknown |
| `dim_vendor` | `vendor_name` | `vendor_key` | Theo khóa (một-một) |
| `dim_vendor` | `vendor_label` | `vendor_key` | Theo khóa (một-một) |
| `dim_rate_code` | `rate_code_name` | `rate_code_key` | Theo khóa (một-một) |
| `dim_payment_type` | `payment_type_name` | `payment_type_key` | Theo khóa (một-một) |
| `Thành phần` | `Thành phần` | `Thứ tự` | Thứ tự của waterfall |
| `Cờ chất lượng` | `Mô tả` | `Thứ tự` | Thứ tự 13 cờ |

Không cần Sort by column: `year_month` và `year_quarter` (chuỗi YYYY-MM, YYYY-Qn đã đúng thứ tự khi sắp A–Z), `hour_number`, `calendar_year`. `rate_code_group` và `payment_group` **không** sắp xếp theo khóa được (nhiều khóa chung một nhóm); để sắp A–Z.

## Cột ẩn (Report view)

| Bảng | Cột ẩn |
|---|---|
| `dim_date` | `date_key`, `day_of_week_number`, `month_number`, `quarter_number` |
| `dim_time` | `time_key`, `minute_of_day`, `time_period_order` |
| `dim_location` | `location_key` |
| `dim_location_dropoff` | `location_key (trả)` |
| `dim_vendor` | `vendor_key` |
| `dim_rate_code` | `rate_code_key` |
| `dim_payment_type` | `payment_type_key` |
| `dim_trip_profile` | `trip_profile_key`, `passenger_order`, `distance_order`, `saf_order` |
| `Thành phần` | `Thứ tự` |
| `Cờ chất lượng` | `Thứ tự` |
| `agg_*` (6 bảng) | Ẩn mọi cột (chỉ dùng qua measure); chọn bảng trong Model view, chọn tất cả cột, Properties > Is hidden |
| `cube_revenue`, `cube_zone` | Ẩn mọi cột measure (số đếm, tiền, tổng); giữ cột chiều và `grouping_id` |
