"""
Mô hình Power BI của dashboard NYC Taxi (dữ liệu nguồn cho scripts/gen_powerbi_docs.py).

Chứa: mô tả cột, quan hệ, cột ẩn, cột sắp xếp, bảng tính (DAX) và toàn bộ measure. gen_powerbi_docs.py đọc schema thật của
data/export_parquet/*.parquet, kiểm tra mọi bảng[cột] và [measure] ở đây (và trong docs/powerbi/trang-dashboard.md) có tồn tại,
rồi sinh tu-dien-du-lieu.md, power-query.md, quan-he.md, measures.tmdl, measures.md.
"""

P, H, D, O, F, Q = ('agg_pickup_daily', 'agg_pickup_hourly', 'agg_dropoff_hourly',
                    'agg_od_monthly', 'agg_profile_monthly', 'agg_quality_monthly')

# ---------------------------------------------------------------------------------------------------------------------
# Mô tả cột (dùng cho từ điển dữ liệu). Khóa chung theo tên cột; mô tả riêng của từng bảng ở TABLE_COLUMN_DESC.
# ---------------------------------------------------------------------------------------------------------------------
COLUMN_DESC = {
    # dim_date
    'date_key': 'Khóa ngày dạng YYYYMMDD; 0 = Missing. Bảng theo tháng dùng khóa của ngày 1 trong tháng',
    'full_date': 'Ngày đầy đủ. Khóa 0 để trống ở parquet, Power Query gán 2023-12-31 để dải ngày liên tục',
    'day_of_month': 'Ngày trong tháng (1–31)',
    'day_of_week_number': 'Thứ trong tuần theo ISO: 1 = Thứ Hai … 7 = Chủ Nhật; cột sắp xếp của day_of_week_name',
    'day_of_week_name': 'Tên thứ (Monday … Sunday); sắp xếp theo day_of_week_number',
    'month_number': 'Tháng (1–12); cột sắp xếp của month_name',
    'month_name': 'Tên tháng (January … December); sắp xếp theo month_number',
    'quarter_number': 'Quý (1–4)',
    'calendar_year': 'Năm dương lịch (2024, 2025; 2026 chỉ có ngày 2026-01-01). Khóa 0 để trống',
    'year_month': 'Năm-tháng dạng YYYY-MM; sắp xếp chữ cái cũng đúng thứ tự thời gian',
    'year_quarter': 'Năm-quý dạng YYYY-Qn',
    'is_weekend': 'Cuối tuần (Thứ Bảy, Chủ Nhật)',
    'is_holiday': 'Ngày lễ liên bang Hoa Kỳ',
    'holiday_name': 'Tên ngày lễ; trống nếu không phải ngày lễ',
    # dim_time
    'time_key': 'Khóa giờ phút = minute_of_day + 1; 0 = Missing. Bảng theo giờ dùng khóa của phút đầu giờ (giờ × 60 + 1)',
    'minute_of_day': 'Phút trong ngày (0–1439)',
    'full_time': 'Giờ:phút (kiểu Time)',
    'hour_number': 'Giờ (0–23)',
    'minute_number': 'Phút (0–59)',
    'time_period': 'Khung giờ: Early Morning 0–5, Morning 6–11, Afternoon 12–16, Evening 17–20, Night 21–23; sắp xếp theo time_period_order',
    'time_period_order': 'Thứ tự khung giờ (1–5; 0 = Missing)',
    # dim_location
    'location_key': 'Khóa zone, bằng LocationID của TLC (1–265); 0 = Missing',
    'location_id': 'LocationID gốc của TLC',
    'zone_name': 'Tên zone. Có tên trùng (Corona, Governor\'s Island/Ellis Island/Liberty Island), nên dùng zone_label để phân biệt',
    'borough_name': 'Borough: Bronx, Brooklyn, EWR, Manhattan, Queens, Staten Island, N/A (265), Unknown (264), Missing',
    'service_zone': 'Service zone của TLC (Boro Zone, Yellow Zone, Airports, EWR, N/A)',
    'location_group': 'Nhóm vùng: NYC, EWR, Outside NYC (265), Unknown (264), Missing',
    'is_airport': '1 nếu là zone sân bay (EWR, JFK, LaGuardia)',
    'has_geometry': '1 nếu zone có hình trên bản đồ; 0 với zone 264, 265 và khóa 0 (TV15)',
    'dw_updated_at': 'Thời điểm cập nhật dòng trong kho (kỹ thuật, không dùng ở BI)',
    'centroid_lat': 'Vĩ độ tâm zone (WGS84)',
    'centroid_lon': 'Kinh độ tâm zone (WGS84)',
    'geometry_type': 'Loại hình học (Polygon hoặc MultiPolygon)',
    'location_key_text': 'Power Query thêm: location_key dạng văn bản, dùng làm trường Location của Shape map (khớp thuộc tính location_key của TopoJSON)',
    'zone_label': 'Power Query thêm: zone_name, kèm (LocationID) nếu tên bị trùng; dùng làm nhãn trục và bảng',
    # dim_vendor / rate / payment
    'vendor_key': 'Khóa Vendor; 0 = Missing',
    'vendor_id': 'VendorID gốc (1, 2, 6, 7)',
    'vendor_name': 'Tên đầy đủ: Creative Mobile Technologies, Curb Mobility, Myle Technologies, Helix, Missing',
    'vendor_label': 'Nhãn ngắn: CMT, VTS, Myle, Helix, Missing',
    'is_assignment_vendor': '1 nếu là Vendor nêu trong đề bài (CMT, VTS)',
    'rate_code_key': 'Khóa Rate Code; 0 = Missing',
    'rate_code_id': 'RatecodeID gốc (1–6, 99)',
    'rate_code_name': 'Tên biểu giá: Standard Rate, JFK, Newark, Nassau or Westchester, Negotiated Fare, Group Ride, Null/Unknown, Missing',
    'rate_code_group': 'Nhóm biểu giá: Standard, Airport, Regional, Negotiated, Group Ride, Unknown, Missing',
    'payment_type_key': 'Khóa hình thức thanh toán; 0 = Missing',
    'payment_type_id': 'payment_type gốc (0–6)',
    'payment_type_name': 'Tên hình thức: Flex Fare, Credit Card, Cash, No Charge, Dispute, Unknown, Voided Trip, Missing',
    'payment_group': 'Nhóm: Flex, Card / Cash, Other, Unknown, Missing',
    # dim_trip_profile
    'trip_profile_key': 'Khóa hồ sơ chuyến (72 tổ hợp + khóa 0 Missing)',
    'passenger_group': 'Nhóm khách: Solo (1), Small Group (2–4), Large Group (5–6), Unknown; sắp xếp theo passenger_order',
    'passenger_order': 'Thứ tự nhóm khách',
    'distance_band': 'Nhóm quãng đường: Short <2, Medium 2–<5, Long 5–<10, Very Long 10–100, Outlier >100, Invalid dặm; sắp xếp theo distance_order',
    'distance_order': 'Thứ tự nhóm quãng đường',
    'store_and_forward': 'Cờ lưu và chuyển tiếp: Y, N, Unknown; sắp xếp theo saf_order',
    'saf_order': 'Thứ tự cờ store_and_forward',
    # measure columns dùng chung
    'recorded_trip_count': 'Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact)',
    'valid_trip_count': 'Số chuyến hợp lệ (tập Valid, TV04, TV09)',
    'revenue_eligible_count': 'Số chuyến đủ điều kiện doanh thu (tập Revenue Eligible, TV05–TV07); mẫu số của doanh thu mỗi chuyến',
    'pickup_eligible_count': 'Số lượt đón (tập Pickup Eligible)',
    'dropoff_eligible_count': 'Số lượt trả (tập Drop-off Eligible: giờ trả sau giờ đón, A11)',
    'pickup_mappable_count': 'Lượt đón có hình trên bản đồ (Spatial Eligible, TV15)',
    'dropoff_mappable_count': 'Lượt trả có hình trên bản đồ (Spatial Eligible, TV15)',
    'passenger_eligible_count': 'Số chuyến đủ điều kiện số khách (tập Passenger Eligible, TV12)',
    'speed_eligible_count': 'Số chuyến đủ điều kiện tốc độ (tập Speed Eligible, TV10); mẫu số của tốc độ TB',
    'tip_eligible_count': 'Số chuyến đủ điều kiện tip (tập Tip Eligible, TV11); mẫu số của Tip % TB',
    'revenue_amount': 'Doanh thu = tổng total_amount trên tập Revenue Eligible (USD)',
    'recorded_amount': 'Tổng tiền ghi nhận = tổng total_amount mọi dòng, gồm số âm (USD)',
    'negative_amount': 'Tổng total_amount âm (TV05, báo cáo riêng; USD)',
    'passenger_sum': 'Tổng số hành khách trên tập Passenger Eligible',
    'distance_sum': 'Tổng quãng đường trên tập Valid (dặm); chia cho valid_trip_count ra quãng đường TB',
    'duration_sum': 'Tổng thời lượng trên tập Valid (giây); chia cho valid_trip_count ra thời lượng TB',
    'speed_sum': 'Tổng tốc độ từng chuyến trên tập Speed Eligible (mph); chia cho speed_eligible_count ra tốc độ TB',
    'tip_pct_sum': 'Tổng tip % từng chuyến (điểm phần trăm) trên tập Tip Eligible; chia cho tip_eligible_count ra Tip % TB',
    'tip_amount_sum': 'Tổng tip_amount trên tập Tip Eligible (USD); tử số của Tip % tổng/tổng',
    'fare_sum_tip': 'Tổng fare_amount trên tập Tip Eligible (USD); mẫu số của Tip % tổng/tổng',
    'revenue_fare_amount': 'Thành phần doanh thu: cước (fare_amount), trên tập Revenue Eligible',
    'revenue_extra_amount': 'Thành phần doanh thu: extra',
    'revenue_mta_tax': 'Thành phần doanh thu: thuế MTA',
    'revenue_tip_amount': 'Thành phần doanh thu: tip',
    'revenue_tolls_amount': 'Thành phần doanh thu: phí cầu đường',
    'revenue_improvement_surcharge': 'Thành phần doanh thu: phụ phí cải thiện',
    'revenue_congestion_surcharge': 'Thành phần doanh thu: phụ phí ùn tắc',
    'revenue_airport_fee': 'Thành phần doanh thu: phí sân bay',
    'revenue_cbd_congestion_fee': 'Thành phần doanh thu: phí CBD (chỉ có từ 05/01/2025, TV17)',
    'revenue_residual': 'Phần total_amount không giải thích được bằng các khoản trên (TV08); cộng đủ 10 thành phần ra revenue_amount',
    # agg_od / quality
    'pickup_location_key': 'Khóa zone đón; nối dim_location',
    'dropoff_location_key': 'Khóa zone trả; nối dim_location_dropoff',
    'pickup_mappable_evaluated_count': 'Số dòng có thể xét is_pickup_mappable (cờ không NULL); mẫu số của tỷ lệ đón ngoài bản đồ',
    'dropoff_mappable_evaluated_count': 'Số dòng có thể xét is_dropoff_mappable (cờ không NULL)',
    'total_inconsistent_evaluated_count': 'Số dòng xét được is_total_inconsistent (đủ thành phần); mẫu số của tỷ lệ tổng tiền lệch',
    'flex_fare_count': 'Số dòng is_flex_fare = true (TV13)',
    'cbd_applicable_count': 'Số dòng is_cbd_applicable = true (TV17)',
    'negative_fare_count': 'Số dòng is_negative_fare = true (TV05)',
    'negative_total_count': 'Số dòng is_negative_total = true (TV05)',
    'invalid_duration_count': 'Số dòng is_invalid_duration = true (TV10)',
    'distance_outlier_count': 'Số dòng is_distance_outlier = true (TV09)',
    'speed_outlier_count': 'Số dòng is_speed_outlier = true (TV10)',
    'passenger_unknown_count': 'Số dòng is_passenger_unknown = true (TV12)',
    'total_inconsistent_count': 'Số dòng is_total_inconsistent = true (TV08)',
    'fee_component_missing_count': 'Số dòng is_fee_component_missing = true (TV13, A16)',
    'suspected_duplicate_count': 'Số dòng is_suspected_duplicate = true (TV02)',
    'trips_with_issue_count': 'Số chuyến vi phạm ít nhất một quy tắc loại Lỗi (quality_issue_count > 0)',
    'quality_issue_total': 'Tổng số quy tắc loại Lỗi bị vi phạm (quality_issue_count); một chuyến có thể vi phạm nhiều quy tắc (TV16)',
    # cube
    'date_level': 'Mức gộp thời gian của dòng cube: Day, Month, Quarter, Year, All',
    'geo_level': 'Mức gộp địa lý của cube_zone: Zone, Borough, Location Group, All',
    'year': 'Năm của dòng cube; trống ở dòng đã gộp',
    'quarter': 'Quý; trống ở dòng đã gộp',
    'month': 'Tháng; trống ở dòng đã gộp',
    'day': 'Ngày trong tháng; trống ở dòng đã gộp',
    'borough': 'Borough đón; nhãn ALL = đã gộp mọi borough',
    'vendor_name': 'Vendor (tên đầy đủ); nhãn ALL = đã gộp mọi Vendor',
    'grouping_id': 'Mặt nạ GROUPING() của các cột nhóm; bit 1 = chiều đã gộp',
}
# Mô tả riêng của một bảng (ưu tiên hơn COLUMN_DESC)
TABLE_COLUMN_DESC = {
    ('cube_zone', 'location_group'): 'Nhóm vùng của zone đón; nhãn ALL = đã gộp',
    ('cube_zone', 'borough'): 'Borough của zone đón; nhãn ALL = đã gộp',
    ('cube_zone', 'zone_name'): 'Tên zone đón (kèm (LocationID) nếu trùng tên); nhãn ALL = đã gộp',
    ('cube_zone', 'grouping_id'): 'Mặt nạ GROUPING() của (location_group, borough, zone_name, year, quarter, month)',
    ('cube_revenue', 'grouping_id'): 'Mặt nạ GROUPING() của (year, quarter, month, day, borough, vendor_name)',
    (D, 'date_key'): 'Khóa ngày TRẢ (không phải ngày đón); 0 = giờ trả ngoài 2024–2025',
    (D, 'time_key'): 'Khóa giờ TRẢ: time_key của phút đầu giờ (giờ × 60 + 1)',
    (D, 'location_key'): 'Khóa zone TRẢ; nối dim_location (dùng chung với lượt đón)',
    (H, 'date_key'): 'Khóa ngày ĐÓN',
    (H, 'time_key'): 'Khóa giờ ĐÓN: time_key của phút đầu giờ (giờ × 60 + 1)',
    (H, 'location_key'): 'Khóa zone ĐÓN',
    (P, 'date_key'): 'Khóa ngày ĐÓN',
    (P, 'location_key'): 'Khóa zone ĐÓN',
    (O, 'date_key'): 'Khóa ngày 1 của tháng ĐÓN (bảng theo tháng)',
    (F, 'date_key'): 'Khóa ngày 1 của tháng ĐÓN (bảng theo tháng)',
    (Q, 'date_key'): 'Khóa ngày 1 của tháng ĐÓN (bảng theo tháng)',
}

# Cột ẩn trong mô hình (khóa, cột sắp xếp, cột kỹ thuật). Bảng agg_* ẩn toàn bộ cột: dùng measure.
HIDDEN_COLUMNS = {
    'dim_date': ['date_key', 'day_of_week_number', 'month_number', 'quarter_number'],
    'dim_time': ['time_key', 'minute_of_day', 'time_period_order'],
    'dim_location': ['location_key'],
    'dim_location_dropoff': ['location_key (trả)'],
    'dim_vendor': ['vendor_key'],
    'dim_rate_code': ['rate_code_key'],
    'dim_payment_type': ['payment_type_key'],
    'dim_trip_profile': ['trip_profile_key', 'passenger_order', 'distance_order', 'saf_order'],
    'Thành phần': ['Thứ tự'],
    'Cờ chất lượng': ['Thứ tự'],
}
CUBE_HIDDEN_MEASURE_COLUMNS = True   # cube_*: ẩn các cột measure, giữ cột chiều và grouping_id

# Sort by column: (bảng, cột cần sắp xếp, cột dùng để sắp xếp)
SORT_BY = [
    ('dim_date', 'month_name', 'month_number'),
    ('dim_date', 'day_of_week_name', 'day_of_week_number'),
    ('dim_time', 'time_period', 'time_period_order'),
    ('dim_trip_profile', 'passenger_group', 'passenger_order'),
    ('dim_trip_profile', 'distance_band', 'distance_order'),
    ('dim_trip_profile', 'store_and_forward', 'saf_order'),
    ('dim_vendor', 'vendor_name', 'vendor_key'),
    ('dim_vendor', 'vendor_label', 'vendor_key'),
    ('dim_rate_code', 'rate_code_name', 'rate_code_key'),
    ('dim_payment_type', 'payment_type_name', 'payment_type_key'),
    ('Thành phần', 'Thành phần', 'Thứ tự'),
    ('Cờ chất lượng', 'Mô tả', 'Thứ tự'),
]

# ---------------------------------------------------------------------------------------------------------------------
# Quan hệ: (bảng nhiều, cột, bảng một, cột, ghi chú)
# ---------------------------------------------------------------------------------------------------------------------
RELATIONSHIPS = [
    (P, 'date_key', 'dim_date', 'date_key', 'Ngày ĐÓN'),
    (P, 'location_key', 'dim_location', 'location_key', 'Zone ĐÓN'),
    (P, 'vendor_key', 'dim_vendor', 'vendor_key', ''),
    (P, 'payment_type_key', 'dim_payment_type', 'payment_type_key', ''),
    (P, 'rate_code_key', 'dim_rate_code', 'rate_code_key', ''),
    (H, 'date_key', 'dim_date', 'date_key', 'Ngày ĐÓN'),
    (H, 'time_key', 'dim_time', 'time_key', 'Giờ ĐÓN (phút đầu giờ)'),
    (H, 'location_key', 'dim_location', 'location_key', 'Zone ĐÓN'),
    (H, 'vendor_key', 'dim_vendor', 'vendor_key', ''),
    (D, 'date_key', 'dim_date', 'date_key', 'Ngày TRẢ, dùng chung dim_date với lượt đón'),
    (D, 'time_key', 'dim_time', 'time_key', 'Giờ TRẢ (phút đầu giờ), dùng chung dim_time với lượt đón'),
    (D, 'location_key', 'dim_location', 'location_key', 'Zone TRẢ, dùng chung dim_location với lượt đón (slicer và bản đồ chung)'),
    (O, 'date_key', 'dim_date', 'date_key', 'Ngày 1 của tháng ĐÓN; chỉ dùng từ cấp tháng trở lên'),
    (O, 'pickup_location_key', 'dim_location', 'location_key', 'Zone ĐÓN'),
    (O, 'dropoff_location_key', 'dim_location_dropoff', 'location_key (trả)', 'Zone TRẢ'),
    (F, 'date_key', 'dim_date', 'date_key', 'Ngày 1 của tháng ĐÓN; chỉ dùng từ cấp tháng trở lên'),
    (F, 'rate_code_key', 'dim_rate_code', 'rate_code_key', ''),
    (F, 'trip_profile_key', 'dim_trip_profile', 'trip_profile_key', ''),
    (Q, 'date_key', 'dim_date', 'date_key', 'Ngày 1 của tháng ĐÓN; chỉ dùng từ cấp tháng trở lên'),
    (Q, 'vendor_key', 'dim_vendor', 'vendor_key', ''),
]

# Bảng tính DAX không nối (Modeling > New table). cột: (tên, kiểu DAX, kiểu TMDL)
COMPONENTS = [('fare', 'revenue_fare_amount', 1), ('extra', 'revenue_extra_amount', 2), ('mta_tax', 'revenue_mta_tax', 3),
              ('tip', 'revenue_tip_amount', 4), ('tolls', 'revenue_tolls_amount', 5),
              ('improvement', 'revenue_improvement_surcharge', 6), ('congestion', 'revenue_congestion_surcharge', 7),
              ('airport', 'revenue_airport_fee', 8), ('cbd', 'revenue_cbd_congestion_fee', 9), ('residual', 'revenue_residual', 10)]

# (mã cờ, nhãn tiếng Việt, cột đếm, cột mẫu số hoặc None = recorded, cách tính "số dòng có vấn đề")
FLAGS = [
    ('is_flex_fare', 'Flex Fare', f"SUM({Q}[flex_fare_count])", None),
    ('is_cbd_applicable', 'Áp dụng phí CBD', f"SUM({Q}[cbd_applicable_count])", None),
    ('is_pickup_mappable', 'Đón ngoài bản đồ',
     f"SUM({Q}[pickup_mappable_evaluated_count]) - SUM({Q}[pickup_mappable_count])", f"SUM({Q}[pickup_mappable_evaluated_count])"),
    ('is_dropoff_mappable', 'Trả ngoài bản đồ',
     f"SUM({Q}[dropoff_mappable_evaluated_count]) - SUM({Q}[dropoff_mappable_count])", f"SUM({Q}[dropoff_mappable_evaluated_count])"),
    ('is_negative_fare', 'Fare âm', f"SUM({Q}[negative_fare_count])", None),
    ('is_negative_total', 'Tổng tiền âm', f"SUM({Q}[negative_total_count])", None),
    ('is_invalid_duration', 'Thời lượng không hợp lệ', f"SUM({Q}[invalid_duration_count])", None),
    ('is_distance_outlier', 'Quãng đường trên 100 dặm', f"SUM({Q}[distance_outlier_count])", None),
    ('is_speed_outlier', 'Tốc độ trên 80 mph', f"SUM({Q}[speed_outlier_count])", None),
    ('is_passenger_unknown', 'Số khách không rõ', f"SUM({Q}[passenger_unknown_count])", None),
    ('is_total_inconsistent', 'Tổng tiền lệch thành phần', f"SUM({Q}[total_inconsistent_count])", f"SUM({Q}[total_inconsistent_evaluated_count])"),
    ('is_fee_component_missing', 'Thiếu phụ phí', f"SUM({Q}[fee_component_missing_count])", None),
    ('is_suspected_duplicate', 'Nghi trùng (TV02)', f"SUM({Q}[suspected_duplicate_count])", None),
]

# Bảng tính: tên -> (cột, [(giá trị...)]) để sinh DATATABLE
CALC_TABLES = {
    'Thành phần': {'columns': [('Thành phần', 'string'), ('Thứ tự', 'int64')],
                   'rows': [(k, o) for k, _, o in COMPONENTS]},
    'Cờ chất lượng': {'columns': [('Cờ', 'string'), ('Mô tả', 'string'), ('Thứ tự', 'int64')],
                      'rows': [(code, label, i + 1) for i, (code, label, _, _) in enumerate(FLAGS)]},
}

# ---------------------------------------------------------------------------------------------------------------------
# Measure: (tên, thư mục hiển thị, bảng nguồn, định dạng, DAX, mô tả)
# ---------------------------------------------------------------------------------------------------------------------
F01, F02, F03, F04, F05 = '01 Tổng quan', '02 Doanh thu', '03 Thanh toán', '04 Heatmap giờ', '05 Nhóm khách và biểu giá'
F06, F07, F08, F09, F10 = '06 Dashboard cơ bản', '07 Dashboard nâng cao', '08 Biến động', '09 Chất lượng', '10 OLAP'
FMT_INT, FMT_USD, FMT_PCT, FMT_2 = '#,0', '\\$#,0.00', '0.0%', '0.00'

PM = "PARALLELPERIOD(dim_date[full_date], -1, MONTH)"
PY = "PARALLELPERIOD(dim_date[full_date], -12, MONTH)"
# Chỉ so sánh theo tháng khi ngữ cảnh là đúng một tháng và không đặt ngày lên trục
MONTH_GUARD = ("HASONEVALUE(dim_date[year_month]) && NOT ISINSCOPE(dim_date[full_date]) "
               "&& NOT ISINSCOPE(dim_date[day_of_month])")
DAY_GUARD = "NOT ISINSCOPE(dim_date[full_date]) && NOT ISINSCOPE(dim_date[day_of_month])"

_comp_cases = ",\n        ".join(f'"{k}", SUM({P}[{col}])' for k, col, _ in COMPONENTS)


def _month_n(n):
    return (f"VAR _nam = SELECTEDVALUE(dim_date[calendar_year])\n"
            f"RETURN\n"
            f"    IF(\n"
            f"        NOT ISBLANK(_nam),\n"
            f"        CALCULATE([Doanh thu], REMOVEFILTERS(dim_date), dim_date[calendar_year] = _nam, dim_date[month_number] = {n})\n"
            f"    )")


def _month_n_day(n):
    return (f"VAR _nam = SELECTEDVALUE(dim_date[calendar_year])\n"
            f"RETURN\n"
            f"    IF(\n"
            f"        NOT ISBLANK(_nam),\n"
            f"        CALCULATE([Doanh thu mỗi ngày], REMOVEFILTERS(dim_date), dim_date[calendar_year] = _nam, dim_date[month_number] = {n})\n"
            f"    )")


MEASURES = [
    # ---- Khối lượng (agg_pickup_daily, trừ khi ghi khác) ----
    ('Số chuyến', F01, P, FMT_INT, f"SUM({P}[recorded_trip_count])", 'Số chuyến ghi nhận (tập Recorded, theo thời điểm đón)'),
    ('Số chuyến hợp lệ', F01, P, FMT_INT, f"SUM({P}[valid_trip_count])", 'Số chuyến hợp lệ (tập Valid)'),
    ('Số hành khách', F01, P, FMT_INT, f"SUM({P}[passenger_sum])", 'Tổng số hành khách trên tập Passenger Eligible'),
    ('Độ phủ số khách', F01, P, FMT_PCT,
     f"DIVIDE(SUM({P}[passenger_eligible_count]), SUM({P}[valid_trip_count]))",
     'Tỷ lệ chuyến hợp lệ có số khách dùng được (mục 6.5); kèm theo mọi so sánh số khách giữa hai năm (TV18)'),
    ('Lượt đón', F01, P, FMT_INT, f"SUM({P}[pickup_eligible_count])", 'Số lượt đón (Pickup Eligible), theo ngày và zone đón'),
    ('Lượt trả', F01, D, FMT_INT, f"SUM({D}[dropoff_eligible_count])", 'Số lượt trả (Drop-off Eligible), theo ngày, giờ và zone TRẢ'),
    ('Lượt đón trên bản đồ', F07, P, FMT_INT, f"SUM({P}[pickup_mappable_count])", 'Lượt đón ở zone có hình (Spatial Eligible)'),
    ('Lượt trả trên bản đồ', F07, D, FMT_INT, f"SUM({D}[dropoff_mappable_count])", 'Lượt trả ở zone có hình (Spatial Eligible)'),
    ('Tỷ lệ không hợp lệ', F01, P, FMT_PCT,
     f"DIVIDE(SUM({P}[recorded_trip_count]) - SUM({P}[valid_trip_count]), SUM({P}[recorded_trip_count]))",
     '(Ghi nhận − Hợp lệ) ÷ Ghi nhận'),
    ('Số ngày có dữ liệu', F01, P, FMT_INT,
     f"CALCULATE(\n    DISTINCTCOUNT({P}[date_key]),\n    REMOVEFILTERS(dim_location), REMOVEFILTERS(dim_vendor),\n"
     f"    REMOVEFILTERS(dim_payment_type), REMOVEFILTERS(dim_rate_code)\n)",
     'Số ngày đón có chuyến trong khoảng thời gian đang chọn, bỏ qua lọc zone, Vendor, thanh toán, biểu giá'),
    ('Số chuyến mỗi ngày', F01, P, FMT_INT, "DIVIDE([Số chuyến], [Số ngày có dữ liệu])",
     'Trung bình số chuyến mỗi ngày (tháng 2/2024 có 29 ngày, mục 6.8)'),
    # ---- Tiền ----
    ('Doanh thu', F02, P, FMT_USD, f"SUM({P}[revenue_amount])", 'Tổng total_amount trên tập Revenue Eligible (USD)'),
    ('Chuyến đủ điều kiện doanh thu', F02, P, FMT_INT, f"SUM({P}[revenue_eligible_count])", 'Mẫu số của doanh thu mỗi chuyến'),
    ('Doanh thu mỗi chuyến', F02, P, FMT_USD, f"DIVIDE([Doanh thu], SUM({P}[revenue_eligible_count]))",
     'Doanh thu ÷ số chuyến Revenue Eligible (tổng ÷ tổng, không lấy trung bình các tỷ lệ)'),
    ('Tổng tiền ghi nhận', F02, P, FMT_USD, f"SUM({P}[recorded_amount])", 'Tổng total_amount mọi dòng, gồm số âm'),
    ('Tiền âm', F02, P, FMT_USD, f"SUM({P}[negative_amount])", 'Tổng total_amount âm (Negative Amount, TV05)'),
    ('Độ phủ doanh thu', F02, P, FMT_PCT,
     f"DIVIDE(SUM({P}[revenue_eligible_count]), SUM({P}[recorded_trip_count]))",
     'Tỷ lệ chuyến ghi nhận thuộc tập Revenue Eligible; kèm theo mọi so sánh doanh thu giữa hai năm (TV18)'),
    ('Doanh thu mỗi ngày', F01, P, FMT_USD, "DIVIDE([Doanh thu], [Số ngày có dữ liệu])", 'Trung bình doanh thu mỗi ngày'),
    # ---- Vận hành ----
    ('Quãng đường TB', F05, P, FMT_2, f"DIVIDE(SUM({P}[distance_sum]), SUM({P}[valid_trip_count]))", 'Dặm mỗi chuyến, tập Valid'),
    ('Thời lượng TB (phút)', F05, P, '0.0', f"DIVIDE(SUM({P}[duration_sum]), SUM({P}[valid_trip_count]) * 60)", 'Phút mỗi chuyến, tập Valid'),
    ('Tốc độ TB', F05, P, '0.0', f"DIVIDE(SUM({P}[speed_sum]), SUM({P}[speed_eligible_count]))",
     'mph; trung bình theo từng chuyến trên tập Speed Eligible'),
    ('Tip % TB', F05, P, FMT_2, f"DIVIDE(SUM({P}[tip_pct_sum]), SUM({P}[tip_eligible_count]))",
     'Điểm phần trăm (18,5 nghĩa là 18,5%); trung bình theo từng chuyến trên tập Tip Eligible'),
    ('Tip % (tổng/tổng)', F05, P, FMT_2, f"100 * DIVIDE(SUM({P}[tip_amount_sum]), SUM({P}[fare_sum_tip]))",
     'Chỉ số phụ: 100 × tổng tip ÷ tổng cước trên tập Tip Eligible'),
    # ---- So sánh (dim_date đánh dấu Mark as date table) ----
    ('Doanh thu tháng trước', F01, P, FMT_USD, f"CALCULATE([Doanh thu], {PM})", 'Doanh thu của tháng liền trước (cả tháng)'),
    ('Doanh thu cùng kỳ năm trước', F01, P, FMT_USD, f"CALCULATE([Doanh thu], {PY})", 'Doanh thu của cùng tháng năm trước'),
    ('MoM % Doanh thu', F01, P, FMT_PCT,
     f"VAR _nay = [Doanh thu]\nVAR _truoc = [Doanh thu tháng trước]\nRETURN\n    IF(\n        {MONTH_GUARD}\n"
     f"            && NOT ISBLANK(_truoc) && _truoc <> 0,\n        DIVIDE(_nay - _truoc, _truoc)\n    )",
     'Tăng trưởng so với tháng trước; BLANK khi kỳ trước không có hoặc bằng 0, hoặc khi không phải đúng một tháng'),
    ('YoY % Doanh thu', F01, P, FMT_PCT,
     f"VAR _nay = [Doanh thu]\nVAR _truoc = [Doanh thu cùng kỳ năm trước]\nRETURN\n    IF(\n        {DAY_GUARD}\n"
     f"            && NOT ISBLANK(_truoc) && _truoc <> 0,\n        DIVIDE(_nay - _truoc, _truoc)\n    )",
     'Tăng trưởng so với cùng kỳ năm trước (cấp tháng hoặc năm); chỉ có từ 01/2025'),
    ('Số chuyến tháng trước', F01, P, FMT_INT, f"CALCULATE([Số chuyến], {PM})", 'Số chuyến của tháng liền trước'),
    ('Số chuyến cùng kỳ năm trước', F01, P, FMT_INT, f"CALCULATE([Số chuyến], {PY})", 'Số chuyến của cùng tháng năm trước'),
    ('MoM % Số chuyến', F01, P, FMT_PCT,
     f"VAR _nay = [Số chuyến]\nVAR _truoc = [Số chuyến tháng trước]\nRETURN\n    IF(\n        {MONTH_GUARD}\n"
     f"            && NOT ISBLANK(_truoc) && _truoc <> 0,\n        DIVIDE(_nay - _truoc, _truoc)\n    )",
     'Tăng trưởng số chuyến so với tháng trước'),
    ('YoY % Số chuyến', F01, P, FMT_PCT,
     f"VAR _nay = [Số chuyến]\nVAR _truoc = [Số chuyến cùng kỳ năm trước]\nRETURN\n    IF(\n        {DAY_GUARD}\n"
     f"            && NOT ISBLANK(_truoc) && _truoc <> 0,\n        DIVIDE(_nay - _truoc, _truoc)\n    )",
     'Tăng trưởng số chuyến so với cùng kỳ năm trước'),
    # ---- Trang 2, 3, 4 ----
    ('Doanh thu theo giờ', F02, H, FMT_USD, f"SUM({H}[revenue_amount])", 'Doanh thu theo giờ đón (trục giờ hoặc khung giờ của dim_time)'),
    ('Doanh thu mỗi chuyến theo giờ', F02, H, FMT_USD, f"DIVIDE(SUM({H}[revenue_amount]), SUM({H}[revenue_eligible_count]))",
     'Doanh thu mỗi chuyến theo giờ đón'),
    ('Tỷ trọng thanh toán', F03, P, FMT_PCT,
     "DIVIDE([Số chuyến], CALCULATE([Số chuyến], REMOVEFILTERS(dim_payment_type)))",
     'Số chuyến của một hình thức ÷ tổng chuyến cùng phạm vi (bỏ lọc Payment Type)'),
    ('Lượt đón theo giờ', F04, H, FMT_INT, f"SUM({H}[pickup_eligible_count])", 'Số lượt đón theo giờ đón (heatmap giờ × thứ)'),
    # ---- Trang 5 (agg_profile_monthly) ----
    ('Số chuyến (hồ sơ)', F05, F, FMT_INT, f"SUM({F}[recorded_trip_count])",
     'Số chuyến theo nhóm khách, biểu giá, quãng đường (dim_trip_profile chỉ lọc được bảng này)'),
    ('Số chuyến hợp lệ (hồ sơ)', F05, F, FMT_INT, f"SUM({F}[valid_trip_count])", 'Số chuyến hợp lệ theo hồ sơ chuyến'),
    ('Độ phủ số khách (hồ sơ)', F05, F, FMT_PCT, f"DIVIDE(SUM({F}[passenger_eligible_count]), SUM({F}[valid_trip_count]))",
     'Độ phủ số khách theo hồ sơ chuyến'),
    ('Tốc độ TB (hồ sơ)', F05, F, '0.0', f"DIVIDE(SUM({F}[speed_sum]), SUM({F}[speed_eligible_count]))",
     'Tốc độ TB khi cần cắt theo nhóm quãng đường hoặc nhóm khách'),
    ('Tip % TB (hồ sơ)', F05, F, FMT_2, f"DIVIDE(SUM({F}[tip_pct_sum]), SUM({F}[tip_eligible_count]))",
     'Tip % TB khi cần cắt theo nhóm quãng đường hoặc nhóm khách'),
    # ---- Trang 6 (agg_od_monthly) ----
    ('Số chuyến (tuyến)', F06, O, FMT_INT, f"SUM({O}[recorded_trip_count])", 'Số chuyến ghi nhận theo cặp (zone đón, zone trả)'),
    ('Số chuyến hợp lệ (tuyến)', F06, O, FMT_INT, f"SUM({O}[valid_trip_count])", 'Số chuyến hợp lệ theo tuyến; thước đo xếp hạng Top N (mục 6.5)'),
    ('Tỷ trọng tuyến', F06, O, FMT_PCT,
     "DIVIDE([Số chuyến hợp lệ (tuyến)], CALCULATE([Số chuyến hợp lệ (tuyến)], REMOVEFILTERS(dim_location), "
     "REMOVEFILTERS(dim_location_dropoff)))",
     'Chuyến của tuyến ÷ tổng chuyến hợp lệ cùng phạm vi thời gian'),
    # ---- Trang 8: tháng 5 so với tháng 6 ----
    ('Doanh thu tháng 5', F08, P, FMT_USD, _month_n(5), 'Doanh thu tháng 5 của năm trong ngữ cảnh (đúng một năm)'),
    ('Doanh thu tháng 6', F08, P, FMT_USD, _month_n(6), 'Doanh thu tháng 6 của năm trong ngữ cảnh (đúng một năm)'),
    ('Chênh lệch doanh thu T5 so với T6', F08, P, FMT_USD,
     "IF(NOT ISBLANK([Doanh thu tháng 5]) && NOT ISBLANK([Doanh thu tháng 6]), [Doanh thu tháng 5] - [Doanh thu tháng 6])",
     'Doanh thu tháng 5 trừ doanh thu tháng 6; dương nghĩa là tháng 5 cao hơn'),
    ('% chênh lệch doanh thu T5 so với T6', F08, P, FMT_PCT,
     "IF(NOT ISBLANK([Doanh thu tháng 5]) && NOT ISBLANK([Doanh thu tháng 6]), "
     "DIVIDE([Doanh thu tháng 5] - [Doanh thu tháng 6], [Doanh thu tháng 6]))",
     '(Doanh thu T5 − T6) ÷ T6; dương nghĩa là tháng 5 cao hơn tháng 6'),
    ('Doanh thu mỗi ngày tháng 5', F08, P, FMT_USD, _month_n_day(5), 'Doanh thu trung bình mỗi ngày của tháng 5 (31 ngày)'),
    ('Doanh thu mỗi ngày tháng 6', F08, P, FMT_USD, _month_n_day(6), 'Doanh thu trung bình mỗi ngày của tháng 6 (30 ngày)'),
    # ---- Trang 8: phân rã BQ10 so với tháng trước ----
    ('Chuyến đủ điều kiện doanh thu (tháng trước)', F08, P, FMT_INT, f"CALCULATE([Chuyến đủ điều kiện doanh thu], {PM})",
     'N0: số chuyến Revenue Eligible của tháng trước'),
    ('Doanh thu mỗi chuyến (tháng trước)', F08, P, FMT_USD, f"CALCULATE([Doanh thu mỗi chuyến], {PM})", 'A0: doanh thu mỗi chuyến của tháng trước'),
    ('ΔR so với tháng trước', F08, P, FMT_USD,
     f"IF({MONTH_GUARD} && NOT ISBLANK([Doanh thu tháng trước]), [Doanh thu] - [Doanh thu tháng trước])",
     'ΔR = R1 − R0 (mục 6.9)'),
    ('E_volume', F08, P, FMT_USD,
     f"VAR _n1 = [Chuyến đủ điều kiện doanh thu]\nVAR _n0 = [Chuyến đủ điều kiện doanh thu (tháng trước)]\n"
     f"VAR _a0 = [Doanh thu mỗi chuyến (tháng trước)]\nRETURN\n    IF({MONTH_GUARD} && NOT ISBLANK(_n0) && NOT ISBLANK(_a0), (_n1 - _n0) * _a0)",
     'Phần ΔR do thay đổi số chuyến: (N1 − N0) × A0 (mục 6.9)'),
    ('E_amount', F08, P, FMT_USD,
     f"VAR _n1 = [Chuyến đủ điều kiện doanh thu]\nVAR _a1 = [Doanh thu mỗi chuyến]\n"
     f"VAR _a0 = [Doanh thu mỗi chuyến (tháng trước)]\nRETURN\n    IF({MONTH_GUARD} && NOT ISBLANK(_a0), _n1 * (_a1 - _a0))",
     'Phần ΔR do thay đổi tiền mỗi chuyến: N1 × (A1 − A0) (mục 6.9)'),
    ('Kiểm tra ΔR − (E_volume + E_amount)', F08, P, FMT_2,
     "IF(NOT ISBLANK([ΔR so với tháng trước]), [ΔR so với tháng trước] - ([E_volume] + [E_amount]))",
     'Phải bằng 0 (sai số làm tròn dưới 0,01)'),
    ('Tiền mỗi chuyến theo thành phần', F08, P, FMT_USD,
     "VAR _n = SUM(" + P + "[revenue_eligible_count])\nVAR _c = SELECTEDVALUE('Thành phần'[Thành phần])\n"
     "VAR _s =\n    SWITCH(\n        _c,\n        " + _comp_cases + "\n    )\nRETURN\n    IF(NOT ISBLANK(_c), DIVIDE(COALESCE(_s, 0), _n))",
     'Khoản trung bình mỗi chuyến của thành phần đang chọn trên bảng Thành phần; khoản trống tính 0 (TV17)'),
    ('Δ tiền mỗi chuyến theo thành phần', F08, P, FMT_USD,
     f"VAR _nay = [Tiền mỗi chuyến theo thành phần]\nVAR _truoc = CALCULATE([Tiền mỗi chuyến theo thành phần], {PM})\nRETURN\n"
     f"    IF({MONTH_GUARD} && NOT ISBLANK(_nay) && NOT ISBLANK(_truoc), _nay - _truoc)",
     'Thay đổi của khoản này so với tháng trước; vẽ waterfall với trục là cột Thành phần'),
    ('Δ tiền mỗi chuyến (tổng)', F08, P, FMT_USD,
     f"IF({MONTH_GUARD} && NOT ISBLANK([Doanh thu mỗi chuyến (tháng trước)]), [Doanh thu mỗi chuyến] - [Doanh thu mỗi chuyến (tháng trước)])",
     'ΔA = A1 − A0; bằng tổng 10 thành phần'),
    ('Kiểm tra Σ Δ thành phần − ΔA', F08, P, FMT_2,
     "IF(NOT ISBLANK([Δ tiền mỗi chuyến (tổng)]), SUMX('Thành phần', [Δ tiền mỗi chuyến theo thành phần]) - [Δ tiền mỗi chuyến (tổng)])",
     'Phải bằng 0 (sai số làm tròn dưới 0,01)'),
    ('Tỷ trọng residual trong ΔA', F08, P, FMT_PCT,
     "VAR _da = [Δ tiền mỗi chuyến (tổng)]\nVAR _dres = CALCULATE([Δ tiền mỗi chuyến theo thành phần], 'Thành phần'[Thành phần] = \"residual\")\n"
     "RETURN\n    IF(NOT ISBLANK(_da) && _da <> 0, DIVIDE(_dres, _da))",
     'Phần ΔA không giải thích được bằng các khoản đã biết (TV08); ghi kèm mọi kết quả phân rã (mục 6.9)'),
    ('Tỷ trọng residual trong doanh thu', F08, P, FMT_PCT,
     f"DIVIDE(SUM({P}[revenue_residual]), SUM({P}[revenue_amount]))", 'Residual ÷ doanh thu của kỳ đang chọn'),
]

# ---- Chất lượng (agg_quality_monthly) ----
MEASURES += [
    ('Số chuyến (chất lượng)', F09, Q, FMT_INT, f"SUM({Q}[recorded_trip_count])", 'Số chuyến ghi nhận theo tháng và Vendor'),
    ('Số chuyến hợp lệ (chất lượng)', F09, Q, FMT_INT, f"SUM({Q}[valid_trip_count])", 'Số chuyến hợp lệ theo tháng và Vendor'),
    ('Tỷ lệ không hợp lệ (chất lượng)', F09, Q, FMT_PCT,
     f"DIVIDE(SUM({Q}[recorded_trip_count]) - SUM({Q}[valid_trip_count]), SUM({Q}[recorded_trip_count]))",
     '(Ghi nhận − Hợp lệ) ÷ Ghi nhận (BQ14)'),
    ('Số chuyến có vấn đề', F09, Q, FMT_INT, f"SUM({Q}[trips_with_issue_count])", 'Chuyến vi phạm ít nhất một quy tắc loại Lỗi'),
    ('Tỷ lệ chuyến có vấn đề', F09, Q, FMT_PCT, f"DIVIDE(SUM({Q}[trips_with_issue_count]), SUM({Q}[recorded_trip_count]))",
     'Chuyến có vấn đề ÷ Ghi nhận'),
    ('Tổng số vấn đề', F09, Q, FMT_INT, f"SUM({Q}[quality_issue_total])", 'Tổng số quy tắc bị vi phạm (một chuyến có thể vi phạm nhiều quy tắc, TV16)'),
]
for _code, _label, _count, _denom in FLAGS:
    _d = _denom or f"SUM({Q}[recorded_trip_count])"
    MEASURES.append((f'Số dòng: {_label}', F09, Q, FMT_INT, _count, f'Số dòng {_code}' + (' = false (không có hình)' if 'mappable' in _code else ' = true')))
    MEASURES.append((f'Tỷ lệ: {_label}', F09, Q, FMT_PCT, f"DIVIDE({_count}, {_d})",
                     'Số dòng ÷ ' + ('số dòng xét được cờ' if _denom else 'số chuyến ghi nhận')))
_flag_cases = ",\n        ".join(f'"{code}", [Số dòng: {label}]' for code, label, _, _ in FLAGS)
_flag_rate_cases = ",\n        ".join(f'"{code}", [Tỷ lệ: {label}]' for code, label, _, _ in FLAGS)
MEASURES += [
    ('Số dòng theo cờ', F09, Q, FMT_INT,
     f"SWITCH(\n    SELECTEDVALUE('Cờ chất lượng'[Cờ]),\n        {_flag_cases}\n)",
     'Số dòng của cờ đang chọn trên bảng Cờ chất lượng (vẽ cột theo từng cờ)'),
    ('Tỷ lệ theo cờ', F09, Q, FMT_PCT,
     f"SWITCH(\n    SELECTEDVALUE('Cờ chất lượng'[Cờ]),\n        {_flag_rate_cases}\n)",
     'Tỷ lệ của cờ đang chọn trên bảng Cờ chất lượng'),
]

# ---- OLAP (cube không nối; mỗi ô hiển thị đúng một dòng của cube, ô tổng bị BLANK để không cộng trùng nhãn ALL) ----
for _cube, _prefix in (('cube_revenue', 'Cube'), ('cube_zone', 'Cube zone')):
    MEASURES += [
        (f'{_prefix}: Số chuyến', F10, _cube, FMT_INT, f"IF(COUNTROWS({_cube}) = 1, SUM({_cube}[recorded_trip_count]))",
         'Số chuyến ghi nhận của đúng một ô cube; BLANK khi ngữ cảnh chứa nhiều dòng cube (ô tổng)'),
        (f'{_prefix}: Doanh thu', F10, _cube, FMT_USD, f"IF(COUNTROWS({_cube}) = 1, SUM({_cube}[revenue_amount]))",
         'Doanh thu của đúng một ô cube'),
        (f'{_prefix}: Doanh thu mỗi chuyến', F10, _cube, FMT_USD,
         f"IF(COUNTROWS({_cube}) = 1, DIVIDE(SUM({_cube}[revenue_amount]), SUM({_cube}[revenue_eligible_count])))",
         'Doanh thu ÷ chuyến Revenue Eligible của đúng một ô cube'),
    ]
MEASURES += [
    ('Cube zone: Lượt đón', F10, 'cube_zone', FMT_INT, "IF(COUNTROWS(cube_zone) = 1, SUM(cube_zone[pickup_eligible_count]))",
     'Lượt đón của đúng một ô cube_zone'),
]

GRAIN = {
    P: 'ngày đón × zone đón × Vendor × Payment Type × Rate Code',
    H: 'ngày đón × giờ đón × zone đón × Vendor',
    D: 'ngày trả × giờ trả × zone trả',
    O: 'tháng đón × zone đón × zone trả',
    F: 'tháng đón × Rate Code × Trip Profile',
    Q: 'tháng đón × Vendor',
    'cube_revenue': 'ROLLUP(năm, quý, tháng, ngày) × CUBE(borough đón, Vendor), có dòng tổng ALL',
    'cube_zone': 'ROLLUP(nhóm vùng, borough, zone đón) × ROLLUP(năm, quý, tháng), có dòng tổng ALL',
}


# Cột tính DAX (Modeling > New column): (bảng, tên cột, DAX, mô tả)
CALC_COLUMNS = [
    (O, 'Tuyến', 'RELATED(dim_location[zone_label]) & " → " & RELATED(dim_location_dropoff[zone_label (trả)])',
     'Tên tuyến "zone đón → zone trả". Cần để lọc Top N theo CẶP zone: bộ lọc Top N của Power BI chỉ xếp hạng theo từng trường, '
     'nên hai cột zone riêng sẽ cho top zone đón chứ không phải top tuyến'),
]
