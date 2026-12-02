# Hướng dẫn dựng dashboard trên Windows, từng bước

Thứ tự thao tác trên Power BI Desktop (Windows). Dữ liệu ở `C:\nyc-taxi\export\`. File cuối lưu ở `C:\nyc-taxi\nyc-taxi-dashboard.pbix` (không nằm trong git). Các file hướng dẫn nằm ở `docs/powerbi/` của repo: `tu-dien-du-lieu.md`, `power-query.md`, `quan-he.md`, `measures.tmdl`, `measures.md`, `trang-dashboard.md`, `so-doi-chieu.md`.

Ước lượng: bước 1 đến 6 khoảng 45 phút, mỗi trang ở bước 8 khoảng 15 đến 30 phút.

## Bước 0. Kiểm tra trước

1. Thư mục `C:\nyc-taxi\export\` có đủ **17 file**: 16 file `.parquet` (`agg_dropoff_hourly`, `agg_od_monthly`, `agg_pickup_daily`, `agg_pickup_hourly`, `agg_profile_monthly`, `agg_quality_monthly`, `cube_revenue`, `cube_zone`, `dim_date`, `dim_location`, `dim_location_geometry`, `dim_payment_type`, `dim_rate_code`, `dim_time`, `dim_trip_profile`, `dim_vendor`) và `taxi_zones.topojson`. Tổng khoảng 125 MB.
2. **Power BI Desktop** bản mới nhất từ Microsoft Store hoặc trang tải của Microsoft. TMDL view cần bản từ khoảng 03/2025 trở lên (xem mục "Điểm chưa chắc chắn").
3. Cần khoảng 2 GB RAM trống khi nạp (bảng lớn nhất `agg_pickup_hourly` 4,1 triệu dòng).

## Bước 1. Bật tính năng preview và tắt tự dò quan hệ

**File > Options and settings > Options.**

1. **Preview features**: bật **TMDL view** (nếu có trong danh sách) và **Shape map visual** (nếu có). Một số bản đã đưa hai tính năng này ra khỏi preview, khi đó danh sách không còn mục tương ứng và không cần bật. Khởi động lại Power BI Desktop nếu được yêu cầu.
2. **Data Load** (mục Current File): **bỏ chọn "Autodetect new relationships after data is loaded"**. Quan hệ sẽ tạo tay theo `quan-he.md` để không bị tạo thừa hoặc sai hướng.
3. **Security**: nếu muốn dùng Bubble map dự phòng, tick **Use Map and Filled map visuals** (cần kết nối internet). Scatter chart thay bản đồ không cần tùy chọn này.
4. **Regional settings** của Report (Current File): để `English (United States)` nếu muốn dấu chấm thập phân khớp với `so-doi-chieu.md`.

Tạo báo cáo mới (Blank report) và **lưu ngay** `C:\nyc-taxi\nyc-taxi-dashboard.pbix`.

## Bước 2. Nạp dữ liệu bằng Power Query

Làm theo `power-query.md`:

1. **Transform data**. Tạo tham số `ThuMucDuLieu` = `C:\nyc-taxi\export\`.
2. Tạo lần lượt 17 truy vấn theo đúng thứ tự trong tài liệu (Blank Query > Advanced Editor > dán mã > đổi tên): `dim_date`, `dim_time`, `dim_location_geometry`, `dim_location`, `dim_location_dropoff`, `dim_vendor`, `dim_rate_code`, `dim_payment_type`, `dim_trip_profile`, 6 bảng `agg_*`, `cube_revenue`, `cube_zone`.
3. **Tắt Enable load** của `dim_location_geometry` (chuột phải truy vấn).
4. Kiểm tra nhanh trong Power Query: `dim_date` có 733 dòng, không còn ô `full_date` trống; `dim_location` có cột `centroid_lat`, `centroid_lon`, `location_key_text`, `zone_label` và **không** còn `dw_updated_at`; `dim_location_dropoff` có cột `location_key (trả)`; cột tiền hiện biểu tượng Fixed decimal (`$`).
5. **Close & Apply**. Nạp lần đầu mất vài chục giây đến vài phút. **Lưu file.**

Nếu báo lỗi đường dẫn: sửa giá trị tham số `ThuMucDuLieu` (Transform data > Manage Parameters).

## Bước 3. Mô hình: ngày, ẩn cột, sắp xếp, cột tính

Trong **Model view**:

1. Chọn bảng `dim_date` > Table tools > **Mark as date table** > cột `full_date` > OK. (Nếu báo cột trùng hoặc trống thì quay lại bước 2, kiểm tra bước gán 2023-12-31.)
2. **Ẩn cột** theo bảng "Cột ẩn" cuối `power-query.md`: chọn cột, Properties > Is hidden = Yes. Ẩn toàn bộ cột của 6 bảng `agg_*` và các cột measure của hai cube.
3. **Sort by column** theo bảng cùng tài liệu (`month_name` theo `month_number`, `day_of_week_name` theo `day_of_week_number`, `time_period` theo `time_period_order`, `passenger_group`, `distance_band`, `store_and_forward`, các tên Vendor, Rate Code, Payment Type theo khóa).
4. **Summarize by = None** cho mọi cột số của dimension (khóa, `hour_number`, `calendar_year`…) để Power BI không tự cộng khi kéo vào visual: chọn cột > Properties > Advanced > Summarize by > None.
5. **Data category**: `dim_location[centroid_lat]` = Latitude, `dim_location[centroid_lon]` = Longitude (cho bubble map dự phòng).
6. **Hierarchy** (chuột phải cột > Create hierarchy): `Thời gian` trong `dim_date` = `calendar_year` > `month_name` > `day_of_month`; `Khung giờ` trong `dim_time` = `time_period` > `hour_number`.
7. **Cột tính** `agg_od_monthly[Tuyến]`: chọn bảng `agg_od_monthly` > Table tools > **New column** > dán DAX ở mục "Tạo cột tính" của `measures.md` (cột này cần sau khi quan hệ ở bước 4 đã tạo; làm lại bước này sau bước 4). Cột sẽ có 57.072 giá trị khác nhau trên 834.467 dòng, tính trong vài giây.

## Bước 4. Tạo quan hệ

Theo `quan-he.md`: 20 quan hệ, đều **một-nhiều (1:\*)**, hướng lọc **Single**, **Active**. Kéo cột khóa từ dimension (phía 1) sang cột khóa của bảng tổng hợp (phía \*), hoặc dùng **Manage relationships > New**.

Kiểm tra sau khi tạo:

- Manage relationships có **đúng 20 dòng**, không dòng nào inactive (đường nét đứt).
- `agg_dropoff_hourly` nối `dim_date`, `dim_time`, `dim_location` bằng khóa ngày, giờ, zone trả (active); `agg_od_monthly[dropoff_location_key]` nối `dim_location_dropoff[location_key (trả)]`.
- `cube_revenue`, `cube_zone` **không** có quan hệ nào.
- Làm lại **bước 3.7** (cột tính `Tuyến`) nếu chưa làm.

## Bước 5. Tạo measure

### Cách 1: TMDL view (nhanh)

1. Bên trái Power BI Desktop chọn biểu tượng **TMDL view** (cạnh Report, Table, Model).
2. Mở `measures.tmdl` bằng Notepad, **sao chép toàn bộ**, dán vào một tab script mới của TMDL view.
3. Bấm **Apply** (nút Apply ở thanh trên). Script tạo hai bảng tính (`Thành phần`, `Cờ chất lượng`), bảng `_Measures` và 102 measure, chia display folder theo trang.
4. Nếu báo lỗi: đọc dòng lỗi (thường là cột chưa tồn tại hoặc quan hệ chưa tạo), sửa rồi Apply lại. Script dùng `createOrReplace` nên chạy lại nhiều lần được. Nếu vẫn lỗi cú pháp thì chuyển cách 2.

### Cách 2: dán DAX tay (dự phòng)

Làm theo `measures.md`: (a) New table cho `Thành phần` và `Cờ chất lượng`, (b) New table `_Measures = ROW("_", 1)` rồi ẩn cột `_`, (c) New measure cho từng measure (chọn bảng `_Measures`), đặt **Display folder** ở Model view. Số lượng lớn: ưu tiên TMDL view.

### Sau khi có measure

- Ẩn cột `_` của `_Measures`; bảng `_Measures` hiện lên đầu danh sách Fields.
- Hai bảng tính: ẩn cột `Thứ tự`; kiểm tra `Thành phần[Thành phần]` sắp theo `Thứ tự` (fare → residual), `Cờ chất lượng[Mô tả]` sắp theo `Thứ tự`.
- Hai measure `Kiểm tra ...` (mục Biến động) chỉ để nghiệm thu; có thể ẩn sau khi kiểm xong.

## Bước 6. Nghiệm thu mô hình trước khi dựng trang

Tạo một trang tạm tên `Kiểm tra`, bảng (Table visual) với `dim_date[calendar_year]` và các measure sau, đối chiếu với `so-doi-chieu.md` (khối 1, 2, 3, 7):

| Measure | 2024 | 2025 | Tổng |
|---|---:|---:|---:|
| `[Số chuyến]` | 41.169.681 | 48.722.577 | 89.892.258 |
| `[Doanh thu]` | 1.145.446.436,05 | 1.303.891.342,09 | 2.449.337.778,14 |
| `[Doanh thu mỗi chuyến]` | 28,7749 | 28,9247 | 28,8545 |
| `[Lượt trả]` (năm 2026 và Missing: 771 và 3 lượt) | 41.155.552 | 48.176.118 | |

Thêm ma trận `dim_date[year_month]` với `[MoM % Doanh thu]`, `[YoY % Doanh thu]`: 2025-06 phải ra −4,50% và +18,68%; 2024-01 MoM trống.

Nếu một số lệch: kiểm tra theo thứ tự (1) kiểu dữ liệu cột tiền là Fixed decimal, (2) quan hệ đủ 20 và đúng khóa, (3) Mark as date table đã bật, (4) nạp đủ số dòng từng bảng (so với `tu-dien-du-lieu.md`).

## Bước 7. Bản đồ tùy chỉnh

1. Thêm visual **Shape map** vào trang 7 (nếu không thấy trong Visualizations: kiểm tra bước 1.1).
2. Kéo `dim_location[location_key_text]` vào **Location**, `[Lượt đón]` vào **Color saturation**.
3. **Format visual > Map settings > Map type: Custom map > Add map**, chọn `C:\nyc-taxi\export\taxi_zones.topojson`.
4. Nếu các zone không tô màu: kiểm tra mục "Điểm chưa chắc chắn" (khớp khóa). Phương án dự phòng: bubble map hoặc scatter chart ở `trang-dashboard.md` trang 7.

TopoJSON: object duy nhất tên `data` (263 hình), thuộc tính `location_key` (số nguyên), `zone_name`, `borough_name`, tọa độ WGS84. Chi tiết ở `tu-dien-du-lieu.md`.

## Bước 8. Dựng từng trang

Theo `trang-dashboard.md`, thứ tự gợi ý: trang 1 (tổng quan, đặt khung chung và slicer năm) → 2 → 3 → 4 → 5 → 6 → 8 → 9 → 7 (bản đồ, mất nhiều thời gian nhất) → 10 (OLAP).

Với mọi trang:

1. Đặt khổ 16:9, thêm tiêu đề và **dòng ghi chú "theo thời điểm đón/trả"**.
2. Thêm slicer năm, đặt bộ lọc cấp visual (năm là 2024 hoặc 2025), **View > Sync slicers** để đồng bộ cho trang 1 đến 9.
3. Dựng từng visual đúng loại, trục, giá trị. Sau mỗi trang, đối chiếu với `so-doi-chieu.md`.
4. **Edit interactions** (Format > Edit interactions) ở trang 6 và trang 8 như ghi trong `trang-dashboard.md`.
5. Lưu file sau mỗi trang.

## Bước 9. Hoàn tất

1. **Performance analyzer** (View > Performance analyzer): trang 6 (Top N tuyến) và trang 4 (heatmap) là hai trang nặng nhất, mỗi visual nên dưới 3 giây.
2. Kiểm tra từng trang với slicer năm 2024, 2025 và bỏ chọn. Chụp màn hình để đưa vào báo cáo.
3. Lưu `C:\nyc-taxi\nyc-taxi-dashboard.pbix`. Không đưa file `.pbix` vào git (repo bỏ qua dữ liệu lớn).

---

## Điểm chưa chắc chắn

Các điểm sau tôi **không kiểm chứng được** (không chạy được Power BI Desktop trên máy này). Mỗi điểm có cách xử lý.

1. **TMDL view.** (a) Có thể cần bật preview hoặc bản Desktop từ 03/2025 trở lên. (b) Cú pháp TMDL tôi viết theo tài liệu: `createOrReplace`, biểu thức nhiều dòng đặt trong rào ba dấu huyền (```), bảng tính dùng `partition ... = calculated`, định dạng tiền `\$#,0.00`. Nếu một phần không được chấp nhận (thường là rào ba dấu huyền hoặc định dạng), dùng `measures.md`. (c) Bảng tính `Thành phần`, `Cờ chất lượng` tạo bằng TMDL có thể cần **Refresh** mô hình mới có dữ liệu.
2. **Shape map.** (a) Là visual dạng preview ở nhiều bản, có thể bị ẩn hoặc không còn nhận file tùy chỉnh. (b) **Cách khớp khóa:** Shape map khớp trường Location với *thuộc tính của hình trong TopoJSON*; tôi dùng văn bản `location_key_text` để khớp thuộc tính số `location_key`. Chưa chắc Shape map so khớp thuộc tính số với văn bản; nếu zone không tô màu, thử lần lượt: dùng `dim_location[zone_label]` (chỉ khớp thuộc tính `zone_name`, nên 2 tên bị trùng sẽ lệch, tắt tạm hai zone Corona và Governor's Island), hoặc dùng bubble map, hoặc scatter chart. (c) Tên object `data` có thể không được nhận; nếu báo lỗi, mở file `.topojson` bằng trình soạn thảo và đổi `"data"` thành `"zones"` (không ảnh hưởng gì khác).
3. **MoM, YoY bằng `PARALLELPERIOD` trên `dim_date` có khóa 0 gán 2023-12-31.** Với 01/2024, kỳ trước là cả tháng 12/2023 mà bảng ngày chỉ có 1 ngày (31/12/2023) và không có số liệu; kết quả mong đợi là BLANK. Nếu Power BI báo "không đủ ngày" thì tạm bỏ bước gán 2023-12-31 và đánh dấu bảng ngày bằng một cột ngày khác; các so sánh vẫn đúng.
4. **Measure khó nhất** (nên kiểm đầu tiên khi nghiệm thu): `[Số ngày có dữ liệu]` (dùng `REMOVEFILTERS` từng dimension), `[Doanh thu tháng 5]` và `[Doanh thu tháng 6]` (dùng `SELECTEDVALUE` năm, trống khi chọn nhiều năm), `[Tiền mỗi chuyến theo thành phần]` kèm `[Δ tiền mỗi chuyến theo thành phần]` (SWITCH theo bảng không nối, `ISINSCOPE` cho điều kiện cấp tháng), `[Tỷ trọng residual trong ΔA]`, và các measure OLAP `[Cube: ...]` dựa vào `COUNTROWS(cube) = 1`. Các số kỳ vọng đã tính sẵn ở `so-doi-chieu.md` (khối 7, 8, 9, 11).
5. **Top N tuyến trang 6** dựa vào cột tính `agg_od_monthly[Tuyến]`. Bộ lọc Top N của Power BI lấy cả các tuyến đồng hạng, nên 10 dòng có thể hơn 10 khi có hòa; báo cáo mục 6.5 nói "hòa thì theo mã zone", chưa cài được trong bộ lọc này. Năm 2025 top 5 không có hòa (xem `so-doi-chieu.md`).
6. **Parquet DECIMAL(18,2) trong Power Query.** Tôi ép kiểu về Fixed decimal ở bước `DatKieu`. Nếu `Parquet.Document` trả kiểu khác (Decimal hoặc Double) thì bước ép kiểu vẫn chạy, nhưng nếu bị lỗi kiểu thì đổi `Currency.Type` thành `type number` ở truy vấn đó và đổi kiểu cột về Fixed decimal trong Model view. Tổng doanh thu lớn nhất (2,45 tỷ USD) không vượt giới hạn Fixed decimal.
7. **`ISINSCOPE` trên cột không thuộc hierarchy.** Dùng trong điều kiện MoM, YoY để không tính khi đặt ngày lên trục. Nếu measure luôn trống ở bảng theo ngày thì đúng như thiết kế; nếu trống cả ở bảng theo tháng thì đổi điều kiện về `HASONEVALUE(dim_date[year_month])`.
8. **Tên display folder và `/// mô tả`** trong TMDL: nếu Power BI từ chối ký tự ở dòng mô tả, xóa các dòng `///` (chỉ là chú thích).

### Giới hạn đã biết, không phải lỗi

- Bảng theo tháng (`agg_od_monthly`, `agg_profile_monthly`, `agg_quality_monthly`) chỉ dùng từ cấp tháng trở lên.
- `dim_trip_profile` chỉ lọc `agg_profile_monthly`; `dim_payment_type` chỉ lọc `agg_pickup_daily`; `dim_rate_code` lọc `agg_pickup_daily` và `agg_profile_monthly`, không lọc các bảng theo giờ.
- Slicer ngày áp lên lượt trả theo **ngày trả**, lên mọi measure còn lại theo **ngày đón** (ghi trên từng trang).
- Dòng lượt trả ngày 2026-01-01 (771) và Missing (3) làm tổng `[Lượt trả]` khi bỏ chọn năm lớn hơn tổng theo 2024 và 2025 một chút.
