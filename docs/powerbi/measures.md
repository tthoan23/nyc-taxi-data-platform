# Measure (DAX thuần)

102 measure, đặt trong bảng `_Measures`, chia display folder theo trang. File này giống `measures.tmdl` nhưng là DAX thuần để dán tay (Modeling > New measure) phòng khi TMDL view lỗi. Quy ước: mọi tỷ lệ dùng `DIVIDE(tổng tử số, tổng mẫu số)`; mẫu số bằng 0 trả BLANK. Mỗi measure ghi **đọc từ bảng nào** và grain của bảng đó.

## Tạo hai bảng tính trước

Modeling > New table, dán lần lượt:

`Thành phần`:

```dax
Thành phần =
DATATABLE(
    "Thành phần", STRING, "Thứ tự", INTEGER,
    {
        {"fare", 1},
        {"extra", 2},
        {"mta_tax", 3},
        {"tip", 4},
        {"tolls", 5},
        {"improvement", 6},
        {"congestion", 7},
        {"airport", 8},
        {"cbd", 9},
        {"residual", 10}
    }
)
```

`Cờ chất lượng`:

```dax
Cờ chất lượng =
DATATABLE(
    "Cờ", STRING, "Mô tả", STRING, "Thứ tự", INTEGER,
    {
        {"is_flex_fare", "Flex Fare", 1},
        {"is_cbd_applicable", "Áp dụng phí CBD", 2},
        {"is_pickup_mappable", "Đón ngoài bản đồ", 3},
        {"is_dropoff_mappable", "Trả ngoài bản đồ", 4},
        {"is_negative_fare", "Fare âm", 5},
        {"is_negative_total", "Tổng tiền âm", 6},
        {"is_invalid_duration", "Thời lượng không hợp lệ", 7},
        {"is_distance_outlier", "Quãng đường trên 100 dặm", 8},
        {"is_speed_outlier", "Tốc độ trên 80 mph", 9},
        {"is_passenger_unknown", "Số khách không rõ", 10},
        {"is_total_inconsistent", "Tổng tiền lệch thành phần", 11},
        {"is_fee_component_missing", "Thiếu phụ phí", 12},
        {"is_suspected_duplicate", "Nghi trùng (TV02)", 13}
    }
)
```

## Tạo cột tính (calculated column)

Chọn bảng, Table tools > New column:

`agg_od_monthly[Tuyến]`: Tên tuyến "zone đón → zone trả". Cần để lọc Top N theo CẶP zone: bộ lọc Top N của Power BI chỉ xếp hạng theo từng trường, nên hai cột zone riêng sẽ cho top zone đón chứ không phải top tuyến.

```dax
Tuyến =
RELATED(dim_location[zone_label]) & " → " & RELATED(dim_location_dropoff[zone_label (trả)])
```

Sau đó: chọn cột `Thứ tự` > Column tools > ẩn; chọn cột `Thành phần` (hoặc `Mô tả`) > Sort by column > `Thứ tự`. Tạo bảng `_Measures` bằng `_Measures = ROW("_", 1)` rồi ẩn cột `_`; tạo measure vào bảng này (chọn bảng khi New measure) và đặt Display folder ở Model view.

## Mục lục theo trang

- **01 Tổng quan**: `Số chuyến`, `Số chuyến hợp lệ`, `Số hành khách`, `Độ phủ số khách`, `Lượt đón`, `Lượt trả`, `Tỷ lệ không hợp lệ`, `Số ngày có dữ liệu`, `Số chuyến mỗi ngày`, `Doanh thu mỗi ngày`, `Doanh thu tháng trước`, `Doanh thu cùng kỳ năm trước`, `MoM % Doanh thu`, `YoY % Doanh thu`, `Số chuyến tháng trước`, `Số chuyến cùng kỳ năm trước`, `MoM % Số chuyến`, `YoY % Số chuyến`
- **02 Doanh thu**: `Doanh thu`, `Chuyến đủ điều kiện doanh thu`, `Doanh thu mỗi chuyến`, `Tổng tiền ghi nhận`, `Tiền âm`, `Độ phủ doanh thu`, `Doanh thu theo giờ`, `Doanh thu mỗi chuyến theo giờ`
- **03 Thanh toán**: `Tỷ trọng thanh toán`
- **04 Heatmap giờ**: `Lượt đón theo giờ`
- **05 Nhóm khách và biểu giá**: `Quãng đường TB`, `Thời lượng TB (phút)`, `Tốc độ TB`, `Tip % TB`, `Tip % (tổng/tổng)`, `Số chuyến (hồ sơ)`, `Số chuyến hợp lệ (hồ sơ)`, `Độ phủ số khách (hồ sơ)`, `Tốc độ TB (hồ sơ)`, `Tip % TB (hồ sơ)`
- **06 Dashboard cơ bản**: `Số chuyến (tuyến)`, `Số chuyến hợp lệ (tuyến)`, `Tỷ trọng tuyến`
- **07 Dashboard nâng cao**: `Lượt đón trên bản đồ`, `Lượt trả trên bản đồ`
- **08 Biến động**: `Doanh thu tháng 5`, `Doanh thu tháng 6`, `Chênh lệch doanh thu T5 so với T6`, `% chênh lệch doanh thu T5 so với T6`, `Doanh thu mỗi ngày tháng 5`, `Doanh thu mỗi ngày tháng 6`, `Chuyến đủ điều kiện doanh thu (tháng trước)`, `Doanh thu mỗi chuyến (tháng trước)`, `ΔR so với tháng trước`, `E_volume`, `E_amount`, `Kiểm tra ΔR − (E_volume + E_amount)`, `Tiền mỗi chuyến theo thành phần`, `Δ tiền mỗi chuyến theo thành phần`, `Δ tiền mỗi chuyến (tổng)`, `Kiểm tra Σ Δ thành phần − ΔA`, `Tỷ trọng residual trong ΔA`, `Tỷ trọng residual trong doanh thu`
- **09 Chất lượng**: `Số chuyến (chất lượng)`, `Số chuyến hợp lệ (chất lượng)`, `Tỷ lệ không hợp lệ (chất lượng)`, `Số chuyến có vấn đề`, `Tỷ lệ chuyến có vấn đề`, `Tổng số vấn đề`, `Số dòng: Flex Fare`, `Tỷ lệ: Flex Fare`, `Số dòng: Áp dụng phí CBD`, `Tỷ lệ: Áp dụng phí CBD`, `Số dòng: Đón ngoài bản đồ`, `Tỷ lệ: Đón ngoài bản đồ`, `Số dòng: Trả ngoài bản đồ`, `Tỷ lệ: Trả ngoài bản đồ`, `Số dòng: Fare âm`, `Tỷ lệ: Fare âm`, `Số dòng: Tổng tiền âm`, `Tỷ lệ: Tổng tiền âm`, `Số dòng: Thời lượng không hợp lệ`, `Tỷ lệ: Thời lượng không hợp lệ`, `Số dòng: Quãng đường trên 100 dặm`, `Tỷ lệ: Quãng đường trên 100 dặm`, `Số dòng: Tốc độ trên 80 mph`, `Tỷ lệ: Tốc độ trên 80 mph`, `Số dòng: Số khách không rõ`, `Tỷ lệ: Số khách không rõ`, `Số dòng: Tổng tiền lệch thành phần`, `Tỷ lệ: Tổng tiền lệch thành phần`, `Số dòng: Thiếu phụ phí`, `Tỷ lệ: Thiếu phụ phí`, `Số dòng: Nghi trùng (TV02)`, `Tỷ lệ: Nghi trùng (TV02)`, `Số dòng theo cờ`, `Tỷ lệ theo cờ`
- **10 OLAP**: `Cube: Số chuyến`, `Cube: Doanh thu`, `Cube: Doanh thu mỗi chuyến`, `Cube zone: Số chuyến`, `Cube zone: Doanh thu`, `Cube zone: Doanh thu mỗi chuyến`, `Cube zone: Lượt đón`

## 01 Tổng quan

### Số chuyến

Số chuyến ghi nhận (tập Recorded, theo thời điểm đón).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số chuyến =
SUM(agg_pickup_daily[recorded_trip_count])
```

### Số chuyến hợp lệ

Số chuyến hợp lệ (tập Valid).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số chuyến hợp lệ =
SUM(agg_pickup_daily[valid_trip_count])
```

### Số hành khách

Tổng số hành khách trên tập Passenger Eligible.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số hành khách =
SUM(agg_pickup_daily[passenger_sum])
```

### Độ phủ số khách

Tỷ lệ chuyến hợp lệ có số khách dùng được (mục 6.5); kèm theo mọi so sánh số khách giữa hai năm (TV18).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
Độ phủ số khách =
DIVIDE(SUM(agg_pickup_daily[passenger_eligible_count]), SUM(agg_pickup_daily[valid_trip_count]))
```

### Lượt đón

Số lượt đón (Pickup Eligible), theo ngày và zone đón.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Lượt đón =
SUM(agg_pickup_daily[pickup_eligible_count])
```

### Lượt trả

Số lượt trả (Drop-off Eligible), theo ngày, giờ và zone TRẢ.

- **Đọc từ:** `agg_dropoff_hourly` (grain: ngày trả × giờ trả × zone trả)
- **Định dạng:** `#,0`

```dax
Lượt trả =
SUM(agg_dropoff_hourly[dropoff_eligible_count])
```

### Tỷ lệ không hợp lệ

(Ghi nhận − Hợp lệ) ÷ Ghi nhận.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ không hợp lệ =
DIVIDE(SUM(agg_pickup_daily[recorded_trip_count]) - SUM(agg_pickup_daily[valid_trip_count]), SUM(agg_pickup_daily[recorded_trip_count]))
```

### Số ngày có dữ liệu

Số ngày đón có chuyến trong khoảng thời gian đang chọn, bỏ qua lọc zone, Vendor, thanh toán, biểu giá.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số ngày có dữ liệu =
CALCULATE(
    DISTINCTCOUNT(agg_pickup_daily[date_key]),
    REMOVEFILTERS(dim_location), REMOVEFILTERS(dim_vendor),
    REMOVEFILTERS(dim_payment_type), REMOVEFILTERS(dim_rate_code)
)
```

### Số chuyến mỗi ngày

Trung bình số chuyến mỗi ngày (tháng 2/2024 có 29 ngày, mục 6.8).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số chuyến mỗi ngày =
DIVIDE([Số chuyến], [Số ngày có dữ liệu])
```

### Doanh thu mỗi ngày

Trung bình doanh thu mỗi ngày.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu mỗi ngày =
DIVIDE([Doanh thu], [Số ngày có dữ liệu])
```

### Doanh thu tháng trước

Doanh thu của tháng liền trước (cả tháng).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu tháng trước =
CALCULATE([Doanh thu], PARALLELPERIOD(dim_date[full_date], -1, MONTH))
```

### Doanh thu cùng kỳ năm trước

Doanh thu của cùng tháng năm trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu cùng kỳ năm trước =
CALCULATE([Doanh thu], PARALLELPERIOD(dim_date[full_date], -12, MONTH))
```

### MoM % Doanh thu

Tăng trưởng so với tháng trước; BLANK khi kỳ trước không có hoặc bằng 0, hoặc khi không phải đúng một tháng.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
MoM % Doanh thu =
VAR _nay = [Doanh thu]
VAR _truoc = [Doanh thu tháng trước]
RETURN
    IF(
        HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month])
            && NOT ISBLANK(_truoc) && _truoc <> 0,
        DIVIDE(_nay - _truoc, _truoc)
    )
```

### YoY % Doanh thu

Tăng trưởng so với cùng kỳ năm trước (cấp tháng hoặc năm); chỉ có từ 01/2025.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
YoY % Doanh thu =
VAR _nay = [Doanh thu]
VAR _truoc = [Doanh thu cùng kỳ năm trước]
RETURN
    IF(
        NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month])
            && NOT ISBLANK(_truoc) && _truoc <> 0,
        DIVIDE(_nay - _truoc, _truoc)
    )
```

### Số chuyến tháng trước

Số chuyến của tháng liền trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số chuyến tháng trước =
CALCULATE([Số chuyến], PARALLELPERIOD(dim_date[full_date], -1, MONTH))
```

### Số chuyến cùng kỳ năm trước

Số chuyến của cùng tháng năm trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Số chuyến cùng kỳ năm trước =
CALCULATE([Số chuyến], PARALLELPERIOD(dim_date[full_date], -12, MONTH))
```

### MoM % Số chuyến

Tăng trưởng số chuyến so với tháng trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
MoM % Số chuyến =
VAR _nay = [Số chuyến]
VAR _truoc = [Số chuyến tháng trước]
RETURN
    IF(
        HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month])
            && NOT ISBLANK(_truoc) && _truoc <> 0,
        DIVIDE(_nay - _truoc, _truoc)
    )
```

### YoY % Số chuyến

Tăng trưởng số chuyến so với cùng kỳ năm trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
YoY % Số chuyến =
VAR _nay = [Số chuyến]
VAR _truoc = [Số chuyến cùng kỳ năm trước]
RETURN
    IF(
        NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month])
            && NOT ISBLANK(_truoc) && _truoc <> 0,
        DIVIDE(_nay - _truoc, _truoc)
    )
```

## 02 Doanh thu

### Doanh thu

Tổng total_amount trên tập Revenue Eligible (USD).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu =
SUM(agg_pickup_daily[revenue_amount])
```

### Chuyến đủ điều kiện doanh thu

Mẫu số của doanh thu mỗi chuyến.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Chuyến đủ điều kiện doanh thu =
SUM(agg_pickup_daily[revenue_eligible_count])
```

### Doanh thu mỗi chuyến

Doanh thu ÷ số chuyến Revenue Eligible (tổng ÷ tổng, không lấy trung bình các tỷ lệ).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu mỗi chuyến =
DIVIDE([Doanh thu], SUM(agg_pickup_daily[revenue_eligible_count]))
```

### Tổng tiền ghi nhận

Tổng total_amount mọi dòng, gồm số âm.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Tổng tiền ghi nhận =
SUM(agg_pickup_daily[recorded_amount])
```

### Tiền âm

Tổng total_amount âm (Negative Amount, TV05).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Tiền âm =
SUM(agg_pickup_daily[negative_amount])
```

### Độ phủ doanh thu

Tỷ lệ chuyến ghi nhận thuộc tập Revenue Eligible; kèm theo mọi so sánh doanh thu giữa hai năm (TV18).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
Độ phủ doanh thu =
DIVIDE(SUM(agg_pickup_daily[revenue_eligible_count]), SUM(agg_pickup_daily[recorded_trip_count]))
```

### Doanh thu theo giờ

Doanh thu theo giờ đón (trục giờ hoặc khung giờ của dim_time).

- **Đọc từ:** `agg_pickup_hourly` (grain: ngày đón × giờ đón × zone đón × Vendor)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu theo giờ =
SUM(agg_pickup_hourly[revenue_amount])
```

### Doanh thu mỗi chuyến theo giờ

Doanh thu mỗi chuyến theo giờ đón.

- **Đọc từ:** `agg_pickup_hourly` (grain: ngày đón × giờ đón × zone đón × Vendor)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu mỗi chuyến theo giờ =
DIVIDE(SUM(agg_pickup_hourly[revenue_amount]), SUM(agg_pickup_hourly[revenue_eligible_count]))
```

## 03 Thanh toán

### Tỷ trọng thanh toán

Số chuyến của một hình thức ÷ tổng chuyến cùng phạm vi (bỏ lọc Payment Type).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
Tỷ trọng thanh toán =
DIVIDE([Số chuyến], CALCULATE([Số chuyến], REMOVEFILTERS(dim_payment_type)))
```

## 04 Heatmap giờ

### Lượt đón theo giờ

Số lượt đón theo giờ đón (heatmap giờ × thứ).

- **Đọc từ:** `agg_pickup_hourly` (grain: ngày đón × giờ đón × zone đón × Vendor)
- **Định dạng:** `#,0`

```dax
Lượt đón theo giờ =
SUM(agg_pickup_hourly[pickup_eligible_count])
```

## 05 Nhóm khách và biểu giá

### Quãng đường TB

Dặm mỗi chuyến, tập Valid.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.00`

```dax
Quãng đường TB =
DIVIDE(SUM(agg_pickup_daily[distance_sum]), SUM(agg_pickup_daily[valid_trip_count]))
```

### Thời lượng TB (phút)

Phút mỗi chuyến, tập Valid.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0`

```dax
Thời lượng TB (phút) =
DIVIDE(SUM(agg_pickup_daily[duration_sum]), SUM(agg_pickup_daily[valid_trip_count]) * 60)
```

### Tốc độ TB

mph; trung bình theo từng chuyến trên tập Speed Eligible.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0`

```dax
Tốc độ TB =
DIVIDE(SUM(agg_pickup_daily[speed_sum]), SUM(agg_pickup_daily[speed_eligible_count]))
```

### Tip % TB

Điểm phần trăm (18,5 nghĩa là 18,5%); trung bình theo từng chuyến trên tập Tip Eligible.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.00`

```dax
Tip % TB =
DIVIDE(SUM(agg_pickup_daily[tip_pct_sum]), SUM(agg_pickup_daily[tip_eligible_count]))
```

### Tip % (tổng/tổng)

Chỉ số phụ: 100 × tổng tip ÷ tổng cước trên tập Tip Eligible.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.00`

```dax
Tip % (tổng/tổng) =
100 * DIVIDE(SUM(agg_pickup_daily[tip_amount_sum]), SUM(agg_pickup_daily[fare_sum_tip]))
```

### Số chuyến (hồ sơ)

Số chuyến theo nhóm khách, biểu giá, quãng đường (dim_trip_profile chỉ lọc được bảng này).

- **Đọc từ:** `agg_profile_monthly` (grain: tháng đón × Rate Code × Trip Profile)
- **Định dạng:** `#,0`

```dax
Số chuyến (hồ sơ) =
SUM(agg_profile_monthly[recorded_trip_count])
```

### Số chuyến hợp lệ (hồ sơ)

Số chuyến hợp lệ theo hồ sơ chuyến.

- **Đọc từ:** `agg_profile_monthly` (grain: tháng đón × Rate Code × Trip Profile)
- **Định dạng:** `#,0`

```dax
Số chuyến hợp lệ (hồ sơ) =
SUM(agg_profile_monthly[valid_trip_count])
```

### Độ phủ số khách (hồ sơ)

Độ phủ số khách theo hồ sơ chuyến.

- **Đọc từ:** `agg_profile_monthly` (grain: tháng đón × Rate Code × Trip Profile)
- **Định dạng:** `0.0%`

```dax
Độ phủ số khách (hồ sơ) =
DIVIDE(SUM(agg_profile_monthly[passenger_eligible_count]), SUM(agg_profile_monthly[valid_trip_count]))
```

### Tốc độ TB (hồ sơ)

Tốc độ TB khi cần cắt theo nhóm quãng đường hoặc nhóm khách.

- **Đọc từ:** `agg_profile_monthly` (grain: tháng đón × Rate Code × Trip Profile)
- **Định dạng:** `0.0`

```dax
Tốc độ TB (hồ sơ) =
DIVIDE(SUM(agg_profile_monthly[speed_sum]), SUM(agg_profile_monthly[speed_eligible_count]))
```

### Tip % TB (hồ sơ)

Tip % TB khi cần cắt theo nhóm quãng đường hoặc nhóm khách.

- **Đọc từ:** `agg_profile_monthly` (grain: tháng đón × Rate Code × Trip Profile)
- **Định dạng:** `0.00`

```dax
Tip % TB (hồ sơ) =
DIVIDE(SUM(agg_profile_monthly[tip_pct_sum]), SUM(agg_profile_monthly[tip_eligible_count]))
```

## 06 Dashboard cơ bản

### Số chuyến (tuyến)

Số chuyến ghi nhận theo cặp (zone đón, zone trả).

- **Đọc từ:** `agg_od_monthly` (grain: tháng đón × zone đón × zone trả)
- **Định dạng:** `#,0`

```dax
Số chuyến (tuyến) =
SUM(agg_od_monthly[recorded_trip_count])
```

### Số chuyến hợp lệ (tuyến)

Số chuyến hợp lệ theo tuyến; thước đo xếp hạng Top N (mục 6.5).

- **Đọc từ:** `agg_od_monthly` (grain: tháng đón × zone đón × zone trả)
- **Định dạng:** `#,0`

```dax
Số chuyến hợp lệ (tuyến) =
SUM(agg_od_monthly[valid_trip_count])
```

### Tỷ trọng tuyến

Chuyến của tuyến ÷ tổng chuyến hợp lệ cùng phạm vi thời gian.

- **Đọc từ:** `agg_od_monthly` (grain: tháng đón × zone đón × zone trả)
- **Định dạng:** `0.0%`

```dax
Tỷ trọng tuyến =
DIVIDE([Số chuyến hợp lệ (tuyến)], CALCULATE([Số chuyến hợp lệ (tuyến)], REMOVEFILTERS(dim_location), REMOVEFILTERS(dim_location_dropoff)))
```

## 07 Dashboard nâng cao

### Lượt đón trên bản đồ

Lượt đón ở zone có hình (Spatial Eligible).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Lượt đón trên bản đồ =
SUM(agg_pickup_daily[pickup_mappable_count])
```

### Lượt trả trên bản đồ

Lượt trả ở zone có hình (Spatial Eligible).

- **Đọc từ:** `agg_dropoff_hourly` (grain: ngày trả × giờ trả × zone trả)
- **Định dạng:** `#,0`

```dax
Lượt trả trên bản đồ =
SUM(agg_dropoff_hourly[dropoff_mappable_count])
```

## 08 Biến động

### Doanh thu tháng 5

Doanh thu tháng 5 của năm trong ngữ cảnh (đúng một năm).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu tháng 5 =
VAR _nam = SELECTEDVALUE(dim_date[calendar_year])
RETURN
    IF(
        NOT ISBLANK(_nam),
        CALCULATE([Doanh thu], REMOVEFILTERS(dim_date), dim_date[calendar_year] = _nam, dim_date[month_number] = 5)
    )
```

### Doanh thu tháng 6

Doanh thu tháng 6 của năm trong ngữ cảnh (đúng một năm).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu tháng 6 =
VAR _nam = SELECTEDVALUE(dim_date[calendar_year])
RETURN
    IF(
        NOT ISBLANK(_nam),
        CALCULATE([Doanh thu], REMOVEFILTERS(dim_date), dim_date[calendar_year] = _nam, dim_date[month_number] = 6)
    )
```

### Chênh lệch doanh thu T5 so với T6

Doanh thu tháng 5 trừ doanh thu tháng 6; dương nghĩa là tháng 5 cao hơn.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Chênh lệch doanh thu T5 so với T6 =
IF(NOT ISBLANK([Doanh thu tháng 5]) && NOT ISBLANK([Doanh thu tháng 6]), [Doanh thu tháng 5] - [Doanh thu tháng 6])
```

### % chênh lệch doanh thu T5 so với T6

(Doanh thu T5 − T6) ÷ T6; dương nghĩa là tháng 5 cao hơn tháng 6.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
% chênh lệch doanh thu T5 so với T6 =
IF(NOT ISBLANK([Doanh thu tháng 5]) && NOT ISBLANK([Doanh thu tháng 6]), DIVIDE([Doanh thu tháng 5] - [Doanh thu tháng 6], [Doanh thu tháng 6]))
```

### Doanh thu mỗi ngày tháng 5

Doanh thu trung bình mỗi ngày của tháng 5 (31 ngày).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu mỗi ngày tháng 5 =
VAR _nam = SELECTEDVALUE(dim_date[calendar_year])
RETURN
    IF(
        NOT ISBLANK(_nam),
        CALCULATE([Doanh thu mỗi ngày], REMOVEFILTERS(dim_date), dim_date[calendar_year] = _nam, dim_date[month_number] = 5)
    )
```

### Doanh thu mỗi ngày tháng 6

Doanh thu trung bình mỗi ngày của tháng 6 (30 ngày).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu mỗi ngày tháng 6 =
VAR _nam = SELECTEDVALUE(dim_date[calendar_year])
RETURN
    IF(
        NOT ISBLANK(_nam),
        CALCULATE([Doanh thu mỗi ngày], REMOVEFILTERS(dim_date), dim_date[calendar_year] = _nam, dim_date[month_number] = 6)
    )
```

### Chuyến đủ điều kiện doanh thu (tháng trước)

N0: số chuyến Revenue Eligible của tháng trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `#,0`

```dax
Chuyến đủ điều kiện doanh thu (tháng trước) =
CALCULATE([Chuyến đủ điều kiện doanh thu], PARALLELPERIOD(dim_date[full_date], -1, MONTH))
```

### Doanh thu mỗi chuyến (tháng trước)

A0: doanh thu mỗi chuyến của tháng trước.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Doanh thu mỗi chuyến (tháng trước) =
CALCULATE([Doanh thu mỗi chuyến], PARALLELPERIOD(dim_date[full_date], -1, MONTH))
```

### ΔR so với tháng trước

ΔR = R1 − R0 (mục 6.9).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
ΔR so với tháng trước =
IF(HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month]) && NOT ISBLANK([Doanh thu tháng trước]), [Doanh thu] - [Doanh thu tháng trước])
```

### E_volume

Phần ΔR do thay đổi số chuyến: (N1 − N0) × A0 (mục 6.9).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
E_volume =
VAR _n1 = [Chuyến đủ điều kiện doanh thu]
VAR _n0 = [Chuyến đủ điều kiện doanh thu (tháng trước)]
VAR _a0 = [Doanh thu mỗi chuyến (tháng trước)]
RETURN
    IF(HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month]) && NOT ISBLANK(_n0) && NOT ISBLANK(_a0), (_n1 - _n0) * _a0)
```

### E_amount

Phần ΔR do thay đổi tiền mỗi chuyến: N1 × (A1 − A0) (mục 6.9).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
E_amount =
VAR _n1 = [Chuyến đủ điều kiện doanh thu]
VAR _a1 = [Doanh thu mỗi chuyến]
VAR _a0 = [Doanh thu mỗi chuyến (tháng trước)]
RETURN
    IF(HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month]) && NOT ISBLANK(_a0), _n1 * (_a1 - _a0))
```

### Kiểm tra ΔR − (E_volume + E_amount)

Phải bằng 0 (sai số làm tròn dưới 0,01).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.00`

```dax
Kiểm tra ΔR − (E_volume + E_amount) =
IF(NOT ISBLANK([ΔR so với tháng trước]), [ΔR so với tháng trước] - ([E_volume] + [E_amount]))
```

### Tiền mỗi chuyến theo thành phần

Khoản trung bình mỗi chuyến của thành phần đang chọn trên bảng Thành phần; khoản trống tính 0 (TV17).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Tiền mỗi chuyến theo thành phần =
VAR _n = SUM(agg_pickup_daily[revenue_eligible_count])
VAR _c = SELECTEDVALUE('Thành phần'[Thành phần])
VAR _s =
    SWITCH(
        _c,
        "fare", SUM(agg_pickup_daily[revenue_fare_amount]),
        "extra", SUM(agg_pickup_daily[revenue_extra_amount]),
        "mta_tax", SUM(agg_pickup_daily[revenue_mta_tax]),
        "tip", SUM(agg_pickup_daily[revenue_tip_amount]),
        "tolls", SUM(agg_pickup_daily[revenue_tolls_amount]),
        "improvement", SUM(agg_pickup_daily[revenue_improvement_surcharge]),
        "congestion", SUM(agg_pickup_daily[revenue_congestion_surcharge]),
        "airport", SUM(agg_pickup_daily[revenue_airport_fee]),
        "cbd", SUM(agg_pickup_daily[revenue_cbd_congestion_fee]),
        "residual", SUM(agg_pickup_daily[revenue_residual])
    )
RETURN
    IF(NOT ISBLANK(_c), DIVIDE(COALESCE(_s, 0), _n))
```

### Δ tiền mỗi chuyến theo thành phần

Thay đổi của khoản này so với tháng trước; vẽ waterfall với trục là cột Thành phần.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Δ tiền mỗi chuyến theo thành phần =
VAR _nay = [Tiền mỗi chuyến theo thành phần]
VAR _truoc = CALCULATE([Tiền mỗi chuyến theo thành phần], PARALLELPERIOD(dim_date[full_date], -1, MONTH))
RETURN
    IF(HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month]) && NOT ISBLANK(_nay) && NOT ISBLANK(_truoc), _nay - _truoc)
```

### Δ tiền mỗi chuyến (tổng)

ΔA = A1 − A0; bằng tổng 10 thành phần.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `\$#,0.00`

```dax
Δ tiền mỗi chuyến (tổng) =
IF(HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month]) && NOT ISBLANK([Doanh thu mỗi chuyến (tháng trước)]), [Doanh thu mỗi chuyến] - [Doanh thu mỗi chuyến (tháng trước)])
```

### Kiểm tra Σ Δ thành phần − ΔA

Phải bằng 0 (sai số làm tròn dưới 0,01).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.00`

```dax
Kiểm tra Σ Δ thành phần − ΔA =
IF(NOT ISBLANK([Δ tiền mỗi chuyến (tổng)]), SUMX('Thành phần', [Δ tiền mỗi chuyến theo thành phần]) - [Δ tiền mỗi chuyến (tổng)])
```

### Tỷ trọng residual trong ΔA

Phần ΔA không giải thích được bằng các khoản đã biết (TV08); ghi kèm mọi kết quả phân rã (mục 6.9).

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
Tỷ trọng residual trong ΔA =
VAR _da = [Δ tiền mỗi chuyến (tổng)]
VAR _dres = CALCULATE([Δ tiền mỗi chuyến theo thành phần], 'Thành phần'[Thành phần] = "residual")
RETURN
    IF(NOT ISBLANK(_da) && _da <> 0, DIVIDE(_dres, _da))
```

### Tỷ trọng residual trong doanh thu

Residual ÷ doanh thu của kỳ đang chọn.

- **Đọc từ:** `agg_pickup_daily` (grain: ngày đón × zone đón × Vendor × Payment Type × Rate Code)
- **Định dạng:** `0.0%`

```dax
Tỷ trọng residual trong doanh thu =
DIVIDE(SUM(agg_pickup_daily[revenue_residual]), SUM(agg_pickup_daily[revenue_amount]))
```

## 09 Chất lượng

### Số chuyến (chất lượng)

Số chuyến ghi nhận theo tháng và Vendor.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số chuyến (chất lượng) =
SUM(agg_quality_monthly[recorded_trip_count])
```

### Số chuyến hợp lệ (chất lượng)

Số chuyến hợp lệ theo tháng và Vendor.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số chuyến hợp lệ (chất lượng) =
SUM(agg_quality_monthly[valid_trip_count])
```

### Tỷ lệ không hợp lệ (chất lượng)

(Ghi nhận − Hợp lệ) ÷ Ghi nhận (BQ14).

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ không hợp lệ (chất lượng) =
DIVIDE(SUM(agg_quality_monthly[recorded_trip_count]) - SUM(agg_quality_monthly[valid_trip_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số chuyến có vấn đề

Chuyến vi phạm ít nhất một quy tắc loại Lỗi.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số chuyến có vấn đề =
SUM(agg_quality_monthly[trips_with_issue_count])
```

### Tỷ lệ chuyến có vấn đề

Chuyến có vấn đề ÷ Ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ chuyến có vấn đề =
DIVIDE(SUM(agg_quality_monthly[trips_with_issue_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Tổng số vấn đề

Tổng số quy tắc bị vi phạm (một chuyến có thể vi phạm nhiều quy tắc, TV16).

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Tổng số vấn đề =
SUM(agg_quality_monthly[quality_issue_total])
```

### Số dòng: Flex Fare

Số dòng is_flex_fare = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Flex Fare =
SUM(agg_quality_monthly[flex_fare_count])
```

### Tỷ lệ: Flex Fare

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Flex Fare =
DIVIDE(SUM(agg_quality_monthly[flex_fare_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Áp dụng phí CBD

Số dòng is_cbd_applicable = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Áp dụng phí CBD =
SUM(agg_quality_monthly[cbd_applicable_count])
```

### Tỷ lệ: Áp dụng phí CBD

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Áp dụng phí CBD =
DIVIDE(SUM(agg_quality_monthly[cbd_applicable_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Đón ngoài bản đồ

Số dòng is_pickup_mappable = false (không có hình).

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Đón ngoài bản đồ =
SUM(agg_quality_monthly[pickup_mappable_evaluated_count]) - SUM(agg_quality_monthly[pickup_mappable_count])
```

### Tỷ lệ: Đón ngoài bản đồ

Số dòng ÷ số dòng xét được cờ.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Đón ngoài bản đồ =
DIVIDE(SUM(agg_quality_monthly[pickup_mappable_evaluated_count]) - SUM(agg_quality_monthly[pickup_mappable_count]), SUM(agg_quality_monthly[pickup_mappable_evaluated_count]))
```

### Số dòng: Trả ngoài bản đồ

Số dòng is_dropoff_mappable = false (không có hình).

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Trả ngoài bản đồ =
SUM(agg_quality_monthly[dropoff_mappable_evaluated_count]) - SUM(agg_quality_monthly[dropoff_mappable_count])
```

### Tỷ lệ: Trả ngoài bản đồ

Số dòng ÷ số dòng xét được cờ.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Trả ngoài bản đồ =
DIVIDE(SUM(agg_quality_monthly[dropoff_mappable_evaluated_count]) - SUM(agg_quality_monthly[dropoff_mappable_count]), SUM(agg_quality_monthly[dropoff_mappable_evaluated_count]))
```

### Số dòng: Fare âm

Số dòng is_negative_fare = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Fare âm =
SUM(agg_quality_monthly[negative_fare_count])
```

### Tỷ lệ: Fare âm

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Fare âm =
DIVIDE(SUM(agg_quality_monthly[negative_fare_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Tổng tiền âm

Số dòng is_negative_total = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Tổng tiền âm =
SUM(agg_quality_monthly[negative_total_count])
```

### Tỷ lệ: Tổng tiền âm

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Tổng tiền âm =
DIVIDE(SUM(agg_quality_monthly[negative_total_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Thời lượng không hợp lệ

Số dòng is_invalid_duration = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Thời lượng không hợp lệ =
SUM(agg_quality_monthly[invalid_duration_count])
```

### Tỷ lệ: Thời lượng không hợp lệ

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Thời lượng không hợp lệ =
DIVIDE(SUM(agg_quality_monthly[invalid_duration_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Quãng đường trên 100 dặm

Số dòng is_distance_outlier = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Quãng đường trên 100 dặm =
SUM(agg_quality_monthly[distance_outlier_count])
```

### Tỷ lệ: Quãng đường trên 100 dặm

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Quãng đường trên 100 dặm =
DIVIDE(SUM(agg_quality_monthly[distance_outlier_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Tốc độ trên 80 mph

Số dòng is_speed_outlier = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Tốc độ trên 80 mph =
SUM(agg_quality_monthly[speed_outlier_count])
```

### Tỷ lệ: Tốc độ trên 80 mph

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Tốc độ trên 80 mph =
DIVIDE(SUM(agg_quality_monthly[speed_outlier_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Số khách không rõ

Số dòng is_passenger_unknown = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Số khách không rõ =
SUM(agg_quality_monthly[passenger_unknown_count])
```

### Tỷ lệ: Số khách không rõ

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Số khách không rõ =
DIVIDE(SUM(agg_quality_monthly[passenger_unknown_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Tổng tiền lệch thành phần

Số dòng is_total_inconsistent = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Tổng tiền lệch thành phần =
SUM(agg_quality_monthly[total_inconsistent_count])
```

### Tỷ lệ: Tổng tiền lệch thành phần

Số dòng ÷ số dòng xét được cờ.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Tổng tiền lệch thành phần =
DIVIDE(SUM(agg_quality_monthly[total_inconsistent_count]), SUM(agg_quality_monthly[total_inconsistent_evaluated_count]))
```

### Số dòng: Thiếu phụ phí

Số dòng is_fee_component_missing = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Thiếu phụ phí =
SUM(agg_quality_monthly[fee_component_missing_count])
```

### Tỷ lệ: Thiếu phụ phí

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Thiếu phụ phí =
DIVIDE(SUM(agg_quality_monthly[fee_component_missing_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng: Nghi trùng (TV02)

Số dòng is_suspected_duplicate = true.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng: Nghi trùng (TV02) =
SUM(agg_quality_monthly[suspected_duplicate_count])
```

### Tỷ lệ: Nghi trùng (TV02)

Số dòng ÷ số chuyến ghi nhận.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ: Nghi trùng (TV02) =
DIVIDE(SUM(agg_quality_monthly[suspected_duplicate_count]), SUM(agg_quality_monthly[recorded_trip_count]))
```

### Số dòng theo cờ

Số dòng của cờ đang chọn trên bảng Cờ chất lượng (vẽ cột theo từng cờ).

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `#,0`

```dax
Số dòng theo cờ =
SWITCH(
    SELECTEDVALUE('Cờ chất lượng'[Cờ]),
        "is_flex_fare", [Số dòng: Flex Fare],
        "is_cbd_applicable", [Số dòng: Áp dụng phí CBD],
        "is_pickup_mappable", [Số dòng: Đón ngoài bản đồ],
        "is_dropoff_mappable", [Số dòng: Trả ngoài bản đồ],
        "is_negative_fare", [Số dòng: Fare âm],
        "is_negative_total", [Số dòng: Tổng tiền âm],
        "is_invalid_duration", [Số dòng: Thời lượng không hợp lệ],
        "is_distance_outlier", [Số dòng: Quãng đường trên 100 dặm],
        "is_speed_outlier", [Số dòng: Tốc độ trên 80 mph],
        "is_passenger_unknown", [Số dòng: Số khách không rõ],
        "is_total_inconsistent", [Số dòng: Tổng tiền lệch thành phần],
        "is_fee_component_missing", [Số dòng: Thiếu phụ phí],
        "is_suspected_duplicate", [Số dòng: Nghi trùng (TV02)]
)
```

### Tỷ lệ theo cờ

Tỷ lệ của cờ đang chọn trên bảng Cờ chất lượng.

- **Đọc từ:** `agg_quality_monthly` (grain: tháng đón × Vendor)
- **Định dạng:** `0.0%`

```dax
Tỷ lệ theo cờ =
SWITCH(
    SELECTEDVALUE('Cờ chất lượng'[Cờ]),
        "is_flex_fare", [Tỷ lệ: Flex Fare],
        "is_cbd_applicable", [Tỷ lệ: Áp dụng phí CBD],
        "is_pickup_mappable", [Tỷ lệ: Đón ngoài bản đồ],
        "is_dropoff_mappable", [Tỷ lệ: Trả ngoài bản đồ],
        "is_negative_fare", [Tỷ lệ: Fare âm],
        "is_negative_total", [Tỷ lệ: Tổng tiền âm],
        "is_invalid_duration", [Tỷ lệ: Thời lượng không hợp lệ],
        "is_distance_outlier", [Tỷ lệ: Quãng đường trên 100 dặm],
        "is_speed_outlier", [Tỷ lệ: Tốc độ trên 80 mph],
        "is_passenger_unknown", [Tỷ lệ: Số khách không rõ],
        "is_total_inconsistent", [Tỷ lệ: Tổng tiền lệch thành phần],
        "is_fee_component_missing", [Tỷ lệ: Thiếu phụ phí],
        "is_suspected_duplicate", [Tỷ lệ: Nghi trùng (TV02)]
)
```

## 10 OLAP

### Cube: Số chuyến

Số chuyến ghi nhận của đúng một ô cube; BLANK khi ngữ cảnh chứa nhiều dòng cube (ô tổng).

- **Đọc từ:** `cube_revenue` (grain: ROLLUP(năm, quý, tháng, ngày) × CUBE(borough đón, Vendor), có dòng tổng ALL)
- **Định dạng:** `#,0`

```dax
Cube: Số chuyến =
IF(COUNTROWS(cube_revenue) = 1, SUM(cube_revenue[recorded_trip_count]))
```

### Cube: Doanh thu

Doanh thu của đúng một ô cube.

- **Đọc từ:** `cube_revenue` (grain: ROLLUP(năm, quý, tháng, ngày) × CUBE(borough đón, Vendor), có dòng tổng ALL)
- **Định dạng:** `\$#,0.00`

```dax
Cube: Doanh thu =
IF(COUNTROWS(cube_revenue) = 1, SUM(cube_revenue[revenue_amount]))
```

### Cube: Doanh thu mỗi chuyến

Doanh thu ÷ chuyến Revenue Eligible của đúng một ô cube.

- **Đọc từ:** `cube_revenue` (grain: ROLLUP(năm, quý, tháng, ngày) × CUBE(borough đón, Vendor), có dòng tổng ALL)
- **Định dạng:** `\$#,0.00`

```dax
Cube: Doanh thu mỗi chuyến =
IF(COUNTROWS(cube_revenue) = 1, DIVIDE(SUM(cube_revenue[revenue_amount]), SUM(cube_revenue[revenue_eligible_count])))
```

### Cube zone: Số chuyến

Số chuyến ghi nhận của đúng một ô cube; BLANK khi ngữ cảnh chứa nhiều dòng cube (ô tổng).

- **Đọc từ:** `cube_zone` (grain: ROLLUP(nhóm vùng, borough, zone đón) × ROLLUP(năm, quý, tháng), có dòng tổng ALL)
- **Định dạng:** `#,0`

```dax
Cube zone: Số chuyến =
IF(COUNTROWS(cube_zone) = 1, SUM(cube_zone[recorded_trip_count]))
```

### Cube zone: Doanh thu

Doanh thu của đúng một ô cube.

- **Đọc từ:** `cube_zone` (grain: ROLLUP(nhóm vùng, borough, zone đón) × ROLLUP(năm, quý, tháng), có dòng tổng ALL)
- **Định dạng:** `\$#,0.00`

```dax
Cube zone: Doanh thu =
IF(COUNTROWS(cube_zone) = 1, SUM(cube_zone[revenue_amount]))
```

### Cube zone: Doanh thu mỗi chuyến

Doanh thu ÷ chuyến Revenue Eligible của đúng một ô cube.

- **Đọc từ:** `cube_zone` (grain: ROLLUP(nhóm vùng, borough, zone đón) × ROLLUP(năm, quý, tháng), có dòng tổng ALL)
- **Định dạng:** `\$#,0.00`

```dax
Cube zone: Doanh thu mỗi chuyến =
IF(COUNTROWS(cube_zone) = 1, DIVIDE(SUM(cube_zone[revenue_amount]), SUM(cube_zone[revenue_eligible_count])))
```

### Cube zone: Lượt đón

Lượt đón của đúng một ô cube_zone.

- **Đọc từ:** `cube_zone` (grain: ROLLUP(nhóm vùng, borough, zone đón) × ROLLUP(năm, quý, tháng), có dòng tổng ALL)
- **Định dạng:** `#,0`

```dax
Cube zone: Lượt đón =
IF(COUNTROWS(cube_zone) = 1, SUM(cube_zone[pickup_eligible_count]))
```
