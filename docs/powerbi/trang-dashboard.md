# Thiết kế 10 trang dashboard

Mỗi trang ghi: tên, câu hỏi nghiệp vụ hoặc yêu cầu đề, từng visual (loại, trục, giá trị, bộ lọc, drill, định dạng). Mọi trường đặt trong dấu backtick đã được `scripts/gen_powerbi_docs.py` kiểm tra với schema thật của parquet và danh sách measure ở `measures.md`. Tên measure đặt trong dấu ngoặc vuông.

## Quy ước chung cho mọi trang

- **Khổ trang** 16:9 (1280 × 720). **Giao diện:** nền trắng, tiêu đề `#1F4E79` (xanh đậm), màu nhấn `#F2A900` (vàng taxi), số tăng `#2E7D32`, số giảm `#C62828`, chữ Segoe UI.
- **Slicer năm** ở góc trên trái mọi trang: `dim_date[calendar_year]`, kiểu Tile, nhiều lựa chọn. Thêm bộ lọc cấp visual cho slicer: `calendar_year` là 2024 hoặc 2025 (chỉ ẩn mục 2026 và (Blank) khỏi slicer, không lọc visual khác). **View > Sync slicers**: đồng bộ slicer năm cho trang 1 đến 9 (nhóm đồng bộ `Năm`). Trang 10 dùng slicer riêng trên cube.
- **Dòng ghi chú** dưới tiêu đề mỗi trang (hộp văn bản, chữ nghiêng 10pt): nêu **thời điểm** của số liệu, "Theo thời điểm đón", "Theo thời điểm trả" hoặc cả hai (ghi rõ visual nào), và grain của bảng nguồn nếu là bảng theo tháng.
- **Thẻ số (card):** đơn vị hiển thị Auto; tiền dạng `$` triệu, số chuyến dạng triệu, 2 chữ số thập phân.
- **Giá trị trống:** BLANK hiện là "–" (Format > Values > Show blank as hoặc để trống). Không bật "Show items with no data".
- **Tiền** định dạng `$#,0.00`; tỷ lệ `0.0%`; Tip % và tốc độ là số thực (Tip % là điểm phần trăm, đã có trong tên measure).
- **Hierarchy** tạo trong Model view, dùng ở nhiều trang: `Thời gian` trong `dim_date` = `dim_date[calendar_year]` > `dim_date[month_name]` > `dim_date[day_of_month]`; `Khung giờ` trong `dim_time` = `dim_time[time_period]` > `dim_time[hour_number]`.
- **Bảng nguồn của measure:** xem cột "Đọc từ" ở `measures.md`. Điểm cần nhớ: `[Số chuyến]`, `[Doanh thu]`, `[Lượt đón]` đọc `agg_pickup_daily`; `[Lượt trả]` đọc `agg_dropoff_hourly`; measure có hậu tố `(hồ sơ)` đọc `agg_profile_monthly`; `(tuyến)` đọc `agg_od_monthly`; `(chất lượng)` và `Số dòng:`, `Tỷ lệ:` đọc `agg_quality_monthly`.

---

## Trang 1. Tổng quan (BQ01, BQ07, BQ11)

*Theo thời điểm đón.* Bảng nguồn: `agg_pickup_daily` (ngày × zone × Vendor × Payment × Rate Code).

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | 6 thẻ số (hàng trên) | – | `[Số chuyến]`, `[Số hành khách]`, `[Doanh thu]`, `[Doanh thu mỗi chuyến]`, `[Số chuyến hợp lệ]`, `[Tỷ lệ không hợp lệ]` | Thẻ `[Tỷ lệ không hợp lệ]` màu đỏ nếu lớn hơn 5% (conditional formatting) |
| 2 | Cột nhóm kèm đường (BQ11) | Trục X `dim_date[year_month]` | Cột `[Doanh thu]`; đường (trục phụ) `[Số chuyến]` | Tiêu đề "Doanh thu và số chuyến theo tháng"; bật data labels cho đường |
| 3 | Matrix (BQ01) | Hàng: hierarchy `Thời gian` (`dim_date[calendar_year]` > `dim_date[month_name]` > `dim_date[day_of_month]`) | `[Số chuyến]`, `[Số hành khách]`, `[Độ phủ số khách]` | Bật drill-down và expand; mặc định thu gọn ở cấp năm. Subtotal hàng bật |
| 4 | Bảng so sánh (BQ11) | Hàng `dim_date[year_month]` | `[Doanh thu]`, `[MoM % Doanh thu]`, `[YoY % Doanh thu]`, `[Số chuyến]`, `[MoM % Số chuyến]`, `[YoY % Số chuyến]`, `[Doanh thu mỗi ngày]`, `[Số chuyến mỗi ngày]`, `[Độ phủ số khách]`, `[Độ phủ doanh thu]` | Màu chữ MoM, YoY: xanh nếu dương, đỏ nếu âm. 01/2024: MoM trống, YoY trống đến hết 12/2024 (kỳ trước không có, mục 6.8). Ghi chú dưới bảng: "So sánh năm kèm độ phủ số khách và độ phủ doanh thu vì tỷ lệ Flex tăng (TV18)" |
| 5 | Thanh ngang (BQ07) | Trục Y `dim_location[borough_name]` | `[Doanh thu]` | Sắp xếp giảm dần theo doanh thu; bật data labels |
| 6 | Bảng Top 10 zone (BQ07) | Hàng `dim_location[zone_label]` | `[Doanh thu]`, `[Số chuyến]`, `[Doanh thu mỗi chuyến]` | Bộ lọc cấp visual: Top N = 10 trên `dim_location[zone_label]` theo `[Doanh thu]` |

Slicer: năm (chung).

## Trang 2. Doanh thu theo borough × Vendor × thời điểm (BQ02)

*Theo thời điểm đón.* Bảng nguồn: `agg_pickup_daily` (matrix, đường theo ngày) và `agg_pickup_hourly` (biểu đồ theo giờ).

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | Matrix | Hàng `dim_location[borough_name]` > `dim_location[zone_label]`; cột `dim_vendor[vendor_label]` | `[Doanh thu]` (hiển thị Values on rows cùng `[Doanh thu mỗi chuyến]`) | Drill-down borough → zone. Màu nền theo thang (Format > Cell elements) |
| 2 | Đường | Trục X: `dim_date[calendar_year]` > `dim_date[year_month]` > `dim_date[full_date]`; Legend `dim_vendor[vendor_label]` | `[Doanh thu]` | Bật drill-down (nút mũi tên đôi); mặc định ở cấp `year_month`. Khi xuống `full_date` dùng trục liên tục |
| 3 | Cột | Trục X `dim_time[hour_number]`; Legend `dim_vendor[vendor_label]` | `[Doanh thu theo giờ]` | Đọc `agg_pickup_hourly`. Cột chồng. Không đặt `dim_payment_type` hay `dim_rate_code` vào visual này (bảng theo giờ không có hai khóa đó) |
| 4 | Cột kèm đường | Trục X `dim_time[time_period]` | Cột `[Doanh thu theo giờ]`; đường `[Doanh thu mỗi chuyến theo giờ]` | Khung giờ theo thứ tự Early Morning → Night (đã Sort by column) |
| 5 | Thẻ | – | `[Doanh thu]`, `[Doanh thu mỗi chuyến]`, `[Độ phủ doanh thu]` | Hàng thẻ phía trên |

Slicer: năm (chung), `dim_date[month_name]`, `dim_vendor[vendor_label]`, `dim_location[borough_name]`. Vendor trong đề: CMT (VendorID 1) và VTS (Curb Mobility, VendorID 2); Myle (VendorID 6) và Helix (VendorID 7) có doanh thu nhỏ hơn nhiều; Helix gần như chỉ có từ 2025 (230 chuyến năm 2024, 535.901 chuyến năm 2025).

## Trang 3. Hình thức thanh toán theo borough × tháng (BQ03)

*Theo thời điểm đón.* Bảng nguồn: `agg_pickup_daily`.

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | Matrix | Hàng `dim_location[borough_name]`; cột `dim_payment_type[payment_type_name]` | `[Số chuyến]`, `[Tỷ trọng thanh toán]` | Tỷ trọng là phần của một hình thức trong tổng chuyến của borough (đã bỏ lọc Payment Type). Subtotal cột tắt |
| 2 | Cột chồng 100% | Trục X `dim_date[year_month]`; Legend `dim_payment_type[payment_group]` | `[Số chuyến]` | Small multiples theo `dim_location[borough_name]` (tối đa 6 ô) |
| 3 | Đường | Trục X `dim_date[year_month]`; Legend `dim_payment_type[payment_group]` | `[Tỷ trọng thanh toán]` | Theo dõi Flex Fare tăng từ 2024 sang 2025 |
| 4 | Thẻ | – | `[Số chuyến]`, `[Tiền âm]` | Hai thẻ nhỏ |

Slicer: năm (chung), `dim_date[month_name]`, `dim_location[borough_name]`. Nhóm thanh toán: Flex, Card / Cash, Other, Unknown, Missing (chuyển `payment_group`).

## Trang 4. Heatmap giờ × thứ cho lượt đón và lượt trả (BQ04)

*Theo thời điểm đón (ma trận lượt đón) và theo thời điểm trả (ma trận lượt trả).* Bảng nguồn: `agg_pickup_hourly` và `agg_dropoff_hourly`, dùng chung `dim_date`, `dim_time`, `dim_location`.

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | Matrix "Lượt đón" | Hàng `dim_time[hour_number]`; cột `dim_date[day_of_week_name]` | `[Lượt đón theo giờ]` | Conditional formatting nền: thang liên tục trắng → `#1F4E79`. Tắt subtotal và grand total. Cột thứ sắp theo day_of_week_number (Sort by column) |
| 2 | Matrix "Lượt trả" | Như trên | `[Lượt trả]` | Thang trắng → `#F2A900`. Tiêu đề ghi rõ "theo thời điểm trả" |
| 3 | Cột nhóm | Trục X `dim_time[time_period]` | `[Lượt đón theo giờ]`, `[Lượt trả]` | So sánh khung giờ |
| 4 | Đường | Trục X `dim_time[hour_number]` | `[Lượt đón theo giờ]`, `[Lượt trả]` | Hai đường cùng trục để thấy độ trễ giữa đón và trả |

Slicer: năm (chung), `dim_date[month_name]` (chọn nhiều tháng), `dim_location[borough_name]`. Lưu ý đã có trong ghi chú trang: slicer ngày lọc lượt đón theo ngày đón và lượt trả theo ngày trả; `[Lượt trả]` chỉ đếm chuyến có giờ trả sau giờ đón (Drop-off Eligible).

## Trang 5. Nhóm khách × biểu giá × quãng đường; tip % và tốc độ theo biểu giá (BQ05, BQ08)

*Theo thời điểm đón.* Bảng nguồn: `agg_profile_monthly` (grain tháng: chỉ dùng từ cấp tháng trở lên) cho các visual hồ sơ chuyến; `agg_pickup_daily` cho tip % và tốc độ theo Rate Code.

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | Matrix (BQ05) | Hàng `dim_trip_profile[passenger_group]`; cột `dim_trip_profile[distance_band]` | `[Số chuyến (hồ sơ)]` | Nền theo thang. Nhóm khách Solo (1), Small Group (2–4), Large Group (5–6), Unknown. Dùng `[Số chuyến (hồ sơ)]`, **không** dùng `[Số chuyến]` vì `dim_trip_profile` chỉ lọc `agg_profile_monthly` |
| 2 | Cột chồng (BQ05) | Trục X `dim_rate_code[rate_code_name]`; Legend `dim_trip_profile[passenger_group]` | `[Số chuyến (hồ sơ)]` | Thêm slicer `dim_trip_profile[distance_band]` để cắt theo quãng đường |
| 3 | Cột chồng 100% (BQ05) | Trục X `dim_trip_profile[distance_band]`; Legend `dim_trip_profile[passenger_group]` | `[Số chuyến (hồ sơ)]` | Cơ cấu nhóm khách theo quãng đường |
| 4 | Thanh ngang (BQ08) | Trục Y `dim_rate_code[rate_code_name]` | `[Tip % TB]` | Tooltip: `[Tip % (tổng/tổng)]`, `[Số chuyến]`. Rate Code Group Ride chỉ có vài chuyến đủ điều kiện tip: ghi chú nhỏ cỡ mẫu |
| 5 | Thanh ngang (BQ08) | Trục Y `dim_rate_code[rate_code_name]` | `[Tốc độ TB]` | Định dạng 1 chữ số thập phân (mph) |
| 6 | Bảng | Hàng `dim_trip_profile[distance_band]` | `[Tốc độ TB (hồ sơ)]`, `[Tip % TB (hồ sơ)]`, `[Độ phủ số khách (hồ sơ)]` | Đọc `agg_profile_monthly`; thêm slicer `dim_rate_code[rate_code_name]` |
| 7 | Thẻ | – | `[Quãng đường TB]`, `[Thời lượng TB (phút)]`, `[Độ phủ số khách]` | Độ phủ số khách luôn đi kèm nhóm khách (TV12) |

Slicer: năm (chung), `dim_date[month_name]`, `dim_rate_code[rate_code_name]`, `dim_trip_profile[distance_band]`. Chuyến Flex (Rate Code Missing) không có tip nên Tip % của dòng đó trống.

## Trang 6. DASHBOARD CƠ BẢN theo borough và zone: Top N tuyến, tổng doanh thu (yêu cầu 6–8)

*Theo thời điểm đón; zone đón và zone trả.* Bảng nguồn: `agg_pickup_daily` (doanh thu) và `agg_od_monthly` (tuyến, grain tháng đón: chỉ dùng từ cấp tháng trở lên).

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | 3 thẻ số | – | `[Doanh thu]`, `[Số chuyến]`, `[Doanh thu mỗi chuyến]` | Hàng trên |
| 2 | Thanh ngang (tổng doanh thu theo borough) | Trục Y `dim_location[borough_name]` | `[Doanh thu]` | Giảm dần; data labels |
| 3 | Treemap hoặc thanh | `dim_location[zone_label]` | `[Doanh thu]` | Bộ lọc cấp visual: Top N = 10 theo `[Doanh thu]`; drill từ `dim_location[borough_name]` xuống `dim_location[zone_label]` |
| 4 | **Bảng Top N tuyến** (BQ06) | Hàng `agg_od_monthly[Tuyến]` | `[Số chuyến hợp lệ (tuyến)]`, `[Tỷ trọng tuyến]` | Bộ lọc cấp visual: **Top N = 10** trên `agg_od_monthly[Tuyến]` theo `[Số chuyến hợp lệ (tuyến)]` (đổi N trong ngăn Filters). Cột `Tuyến` là cột tính "zone đón → zone trả" để xếp hạng theo **cặp**. Tuyến cùng zone đón và trả (chuyến nội zone) vẫn là một tuyến (mục 6.7). Bộ lọc Top N lấy cả các tuyến đồng hạng |
| 5 | Matrix | Hàng `dim_location[borough_name]` > `dim_location[zone_label]` | `[Doanh thu]`, `[Số chuyến]`, `[Doanh thu mỗi chuyến]` | Drill-down borough → zone |

Slicer: năm (chung), `dim_date[month_name]`, `dim_location[borough_name]` (borough đón), `dim_location_dropoff[borough_name (trả)]` (borough trả). Hai slicer borough chỉ ảnh hưởng bảng Top N (bảng 4); đặt Edit interactions tắt cho các visual còn lại với slicer borough trả.

## Trang 7. DASHBOARD NÂNG CAO: bản đồ đón và trả, doanh thu borough × tháng, xu hướng theo giờ (BQ12, BQ13)

*Bản đồ lượt đón: theo thời điểm và zone đón. Bản đồ lượt trả: theo thời điểm và zone trả.* Bảng nguồn: `agg_pickup_daily`, `agg_dropoff_hourly`, `agg_pickup_hourly`.

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | **Shape map "Lượt đón"** | Location `dim_location[location_key_text]`; Color saturation `[Lượt đón]` | Tooltips: `dim_location[zone_label]`, `dim_location[borough_name]`, `[Lượt đón trên bản đồ]` | Format > Map settings > Map type: Custom map > Add map: `taxi_zones.topojson`. Thang màu trắng → `#1F4E79`. Zone 264, 265 không có hình nên không hiện |
| 2 | **Shape map "Lượt trả"** | Location `dim_location[location_key_text]`; Color saturation `[Lượt trả]` | Tooltips: `dim_location[zone_label]`, `[Lượt trả trên bản đồ]` | Cùng bản đồ tùy chỉnh. `[Lượt trả]` đọc `agg_dropoff_hourly` qua `dim_location` (quan hệ theo zone trả), nên cùng slicer zone, borough lọc được cả hai bản đồ. Thang màu trắng → `#F2A900` |
| 3 | **Dự phòng: Bubble map** | Latitude `dim_location[centroid_lat]`; Longitude `dim_location[centroid_lon]`; Legend `dim_location[borough_name]` | Bubble size `[Lượt đón]` | Dùng khi Shape map lỗi. Cần bật Map visual ở File > Options > Security. Tâm zone theo WGS84. Chưa có tâm cho zone 0, 264, 265 |
| 4 | **Dự phòng 2: Scatter chart thay bản đồ** | X `dim_location[centroid_lon]`; Y `dim_location[centroid_lat]`; Details `dim_location[zone_label]` | Size `[Lượt đón]` | Chạy offline, không cần dịch vụ bản đồ. Tắt lưới và trục, giữ tỷ lệ gần 1:1 |
| 5 | Thẻ | – | `[Lượt đón]`, `[Lượt trả]`, `[Số dòng: Đón ngoài bản đồ]` | Thẻ cuối là số lượt đón ở zone không có hình (grain tháng) |
| 6 | Matrix (BQ13) | Hàng `dim_location[borough_name]`; cột `dim_date[year_month]` | `[Doanh thu]` | Nền theo thang; subtotal tắt |
| 7 | Đường (BQ13) | Trục X: hierarchy `Khung giờ` (`dim_time[time_period]` > `dim_time[hour_number]`); Legend `dim_location[borough_name]` | `[Doanh thu theo giờ]` | Bật drill-down: khung giờ → giờ. Đọc `agg_pickup_hourly` |

Slicer: năm (chung), `dim_date[month_name]`, `dim_location[borough_name]`. Ghi chú trang: "Bản đồ trái theo thời điểm đón, bản đồ phải theo thời điểm trả".

## Trang 8. Biến động: tháng 5 so với tháng 6, phân rã doanh thu (BQ09, BQ10)

*Theo thời điểm đón.* Bảng nguồn: `agg_pickup_daily`. Nửa trái trả lời BQ09; nửa phải trả lời BQ10 và so với **tháng trước**.

**Nửa trái (BQ09)** chỉ dùng slicer năm. Nửa phải có slicer tháng riêng; tắt Edit interactions từ slicer tháng sang nửa trái.

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | Cột nhóm | Trục X `dim_date[calendar_year]` | `[Doanh thu tháng 5]`, `[Doanh thu tháng 6]` | Hai màu: xanh đậm (T5), vàng (T6) |
| 2 | Bảng | Hàng `dim_date[calendar_year]` | `[Doanh thu tháng 5]`, `[Doanh thu tháng 6]`, `[Chênh lệch doanh thu T5 so với T6]`, `[% chênh lệch doanh thu T5 so với T6]`, `[Doanh thu mỗi ngày tháng 5]`, `[Doanh thu mỗi ngày tháng 6]` | Dương nghĩa là tháng 5 cao hơn tháng 6. Doanh thu mỗi ngày loại ảnh hưởng của số ngày (31 so với 30) |
| 3 | Matrix "Vì sao" | Hàng `dim_vendor[vendor_label]`, drill xuống `dim_location[borough_name]` > `dim_location[zone_label]`; hoặc thay trục bằng `dim_rate_code[rate_code_name]` | `[Doanh thu tháng 5]`, `[Doanh thu tháng 6]`, `[% chênh lệch doanh thu T5 so với T6]` | Cần slicer năm chỉ chọn **một** năm (measure trống khi chọn nhiều năm). Có thể dùng Field parameter để đổi trục giữa Vendor, Zone, Rate Code |

**Nửa phải (BQ10)**: slicer `dim_date[year_month]` chọn một tháng (mặc định 2025-06).

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 4 | 5 thẻ số | – | `[Doanh thu]`, `[Doanh thu tháng trước]`, `[ΔR so với tháng trước]`, `[MoM % Doanh thu]`, `[MoM % Số chuyến]` | Hai thẻ MoM % xanh nếu dương, đỏ nếu âm |
| 5 | Bảng 3 dòng "ΔR = E_volume + E_amount" | – | `[ΔR so với tháng trước]`, `[E_volume]`, `[E_amount]`, `[Kiểm tra ΔR − (E_volume + E_amount)]` | Giải thích dưới bảng: E_volume do thay đổi số chuyến, E_amount do thay đổi tiền mỗi chuyến (mục 6.9). Dòng kiểm tra phải bằng 0 |
| 6 | **Waterfall** | Category `'Thành phần'[Thành phần]` | Y `[Δ tiền mỗi chuyến theo thành phần]` | Bảng `Thành phần` không nối nên **không** lọc theo slicer khác ngoài tháng. Sắp theo `Thứ tự` (fare, extra, mta_tax, tip, tolls, improvement, congestion, airport, cbd, residual). Cột Total là ΔA |
| 7 | 4 thẻ số | – | `[Δ tiền mỗi chuyến (tổng)]`, `[Tỷ trọng residual trong ΔA]`, `[Độ phủ doanh thu]`, `[Độ phủ số khách]` | **Bắt buộc** ghi kèm: tỷ trọng residual của kỳ (TV08) và độ phủ (TV18). Chú thích: "Phân rã chỉ cho biết khoản nào đóng góp vào thay đổi, chưa chứng minh nguyên nhân" |

Ghi chú TV17: phí CBD chỉ có từ 05/01/2025, nên khi so 01/2025 với 12/2024 thành phần `cbd` đi từ 0 lên; so sánh YoY của tiền mỗi chuyến phải đọc riêng khoản này. Hai measure kiểm tra `[Kiểm tra Σ Δ thành phần − ΔA]` và `[Kiểm tra ΔR − (E_volume + E_amount)]` để trong bảng chẩn đoán ẩn (trang riêng hoặc bookmark) khi nghiệm thu.

## Trang 9. Chất lượng dữ liệu (BQ14)

*Theo thời điểm đón; bảng theo tháng (`agg_quality_monthly`), chỉ dùng từ cấp tháng trở lên.*

| # | Visual | Trục, hàng, cột | Giá trị | Bộ lọc, drill, định dạng |
|---|---|---|---|---|
| 1 | 6 thẻ số | – | `[Số chuyến (chất lượng)]`, `[Số chuyến hợp lệ (chất lượng)]`, `[Tỷ lệ không hợp lệ (chất lượng)]`, `[Số chuyến có vấn đề]`, `[Tỷ lệ chuyến có vấn đề]`, `[Tổng số vấn đề]` | `[Tổng số vấn đề]` lớn hơn `[Số chuyến có vấn đề]` vì một chuyến có thể vi phạm nhiều quy tắc (TV16) |
| 2 | Thanh ngang | Trục Y `'Cờ chất lượng'[Mô tả]` | `[Số dòng theo cờ]` | Sắp giảm dần theo giá trị. Bảng `Cờ chất lượng` không nối |
| 3 | Thanh ngang | Trục Y `'Cờ chất lượng'[Mô tả]` | `[Tỷ lệ theo cờ]` | Cùng thứ tự với visual 2. Hai cờ ngoài bản đồ và tổng tiền lệch dùng mẫu số riêng (số dòng xét được) |
| 4 | Đường | Trục X `dim_date[year_month]`; Legend `dim_vendor[vendor_label]` | `[Tỷ lệ không hợp lệ (chất lượng)]` | Theo dõi tỷ lệ không hợp lệ tăng 2025 |
| 5 | Matrix (heatmap) | Hàng `'Cờ chất lượng'[Mô tả]`; cột `dim_vendor[vendor_label]` | `[Tỷ lệ theo cờ]` | Nền theo thang trắng → đỏ |
| 6 | Bảng | Hàng `dim_date[year_month]` | `[Số dòng: Flex Fare]`, `[Số dòng: Tổng tiền lệch thành phần]`, `[Số dòng: Số khách không rõ]`, `[Số dòng: Fare âm]`, `[Số dòng: Nghi trùng (TV02)]` | Chi tiết các cờ lớn theo tháng |

Slicer: năm (chung), `dim_date[month_name]`, `dim_vendor[vendor_label]`. Cờ `is_cbd_applicable` ("Áp dụng phí CBD") là thông tin, không phải lỗi; ghi chú trên visual 2.

## Trang 10. OLAP: roll-up, drill-down, slice, dice, pivot trên cube

*Theo thời điểm đón; borough và zone là borough, zone đón.* Bảng nguồn: `cube_revenue`, `cube_zone` (không nối vào mô hình, có dòng tổng nhãn `ALL`).

**Quy tắc dùng cube.** Mỗi ô hiển thị phải là **đúng một dòng cube**, nên: (1) đặt **bộ lọc cấp visual** như bảng dưới, (2) **tắt Totals** (ma trận và bảng), (3) chỉ dùng các measure có tiền tố Cube: và Cube zone: (trả BLANK ở ô gộp nhiều dòng, tránh cộng trùng nhãn `ALL`). Tương ứng 1-1 với các câu lệnh ở `sql/olap_demo.sql`.

Slicer riêng của trang: `cube_revenue[year]` (cho các visual `cube_revenue`) và `cube_zone[year]` (cho visual `cube_zone`); để trống để xem mọi năm. Khi chọn năm, dòng mức All (năm trống) biến mất, đúng ý.

| # | Phép OLAP | Visual, trục | Giá trị | Bộ lọc cấp visual |
|---|---|---|---|---|
| 1 | **Roll-up** ngày → tháng | Bảng: `cube_revenue[year]`, `cube_revenue[quarter]`, `cube_revenue[month]` | `[Cube: Doanh thu]`, `[Cube: Số chuyến]` | `cube_revenue[date_level]` = Month; `cube_revenue[borough]` = ALL; `cube_revenue[vendor_name]` = ALL |
| 2 | Roll-up → quý | Bảng: `cube_revenue[year]`, `cube_revenue[quarter]` | như trên | `date_level` = Quarter; `borough` = ALL; `vendor_name` = ALL |
| 3 | Roll-up → năm | Bảng: `cube_revenue[year]` | như trên | `date_level` = Year; `borough` = ALL; `vendor_name` = ALL |
| 4 | Roll-up địa lý | Bảng: `cube_zone[geo_level]`, `cube_zone[location_group]`, `cube_zone[borough]`, `cube_zone[zone_name]` | `[Cube zone: Doanh thu]`, `[Cube zone: Số chuyến]` | `cube_zone[date_level]` = All; `cube_zone[geo_level]` là Borough, Location Group hoặc All |
| 5 | **Drill-down** tháng 5/2025 → ngày | Bảng: `cube_revenue[day]` | `[Cube: Doanh thu]`, `[Cube: Số chuyến]` | `date_level` = Day; `year` = 2025; `month` = 5; `borough` = ALL; `vendor_name` = ALL |
| 6 | **Slice** một Vendor | Bảng: `cube_revenue[year]`, `cube_revenue[month]`, `cube_revenue[borough]` | `[Cube: Doanh thu]` | `date_level` = Month; `vendor_name` = Creative Mobile Technologies; `borough` khác ALL |
| 7 | **Dice** năm 2025, quý 2, Manhattan và Queens, Vendor 1 và 2 | Matrix: hàng `cube_revenue[month]`, `cube_revenue[borough]`; cột `cube_revenue[vendor_name]` | `[Cube: Doanh thu]` | `date_level` = Month; `year` = 2025; `quarter` = 2; `borough` là Manhattan hoặc Queens; `vendor_name` là Creative Mobile Technologies hoặc Curb Mobility |
| 8 | **Pivot** (Vendor thành cột) | Matrix: hàng `cube_revenue[year]`, `cube_revenue[month]`; cột `cube_revenue[vendor_name]` | `[Cube: Doanh thu]` | `date_level` = Month; `borough` = ALL; `vendor_name` khác ALL |

Mỗi visual có tiêu đề ghi tên phép toán và dòng chú thích điều kiện lọc. Ô trống trong pivot (Helix, Myle không có doanh thu ở nhiều tháng) là BLANK đúng nghĩa. Đối chiếu số với `docs/olap-demo-ket-qua.md` và `so-doi-chieu.md` (khối 11).
