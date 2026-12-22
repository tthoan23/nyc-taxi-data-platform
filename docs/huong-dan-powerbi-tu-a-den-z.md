# Hướng dẫn mở Power BI từ A đến Z (dành cho người chưa dùng bao giờ)

Tài liệu này hướng dẫn **từng bước bấm chuột** để mở bộ dự án Power BI đã dựng sẵn (`powerbi/nyc_taxi_t3.pbip`), nạp 6,9 MB dữ liệu 24 tháng và xuất thành file `.pbix` hoàn chỉnh.

> **Lưu ý trước khi bắt đầu:** Power BI Desktop chỉ chạy trên **Windows** (nếu bạn đang dùng MacBook thì làm trên máy Windows hoặc Windows ảo Parallels/VMWare).

---

## Bước 1 — Đưa dự án và 14 file dữ liệu sang máy Windows

Bạn cần mang sang máy Windows **2 thư mục**:
1. Thư mục `powerbi/` (chứa file `nyc_taxi_t3.pbip`, `nyc_taxi_t3.SemanticModel`, `nyc_taxi_t3.Report`).
2. Thư mục `data/export_parquet/` (chứa 14 file `.parquet`, tổng chỉ ~6,9 MB — **không cần** copy 24 file raw 1,5 GB hay file `.duckdb`!).

### Cách A — Copy nhanh bằng USB / Google Drive / AirDrop (dễ nhất)
1. Trên máy Windows, tạo một thư mục tên `C:\nyc-taxi`.
2. Copy thư mục `powerbi` vào trong `C:\nyc-taxi\powerbi`.
3. Copy thư mục `export_parquet` (bên trong `data/export_parquet`) vào đúng đường dẫn **`C:\nyc-taxi\export_parquet`**.
   - Kiểm tra nhanh: mở `C:\nyc-taxi\export_parquet`, phải thấy 14 file `.parquet` (như `cube_taxi_trip.parquet`, `dim_date.parquet`, `pbi_zone_map.parquet`...).
   - **Mẹo hay:** Nếu đặt đúng ở `C:\nyc-taxi\export_parquet` thì **không cần sửa đường dẫn** ở Bước 4 vì dự án đã cài sẵn mặc định đúng đường dẫn này!

### Cách B — Pull bằng Git (nếu bạn đã push nhánh lên GitHub)
1. Mở **PowerShell** hoặc **Command Prompt** trên Windows.
2. Gõ lần lượt:
   ```powershell
   mkdir C:\nyc-taxi
   cd C:\nyc-taxi
   git clone <link-repo-github-cua-ban> repo
   cd repo
   git checkout t3-de-hieu
   ```
3. *(Lưu ý: thư mục `data/export_parquet/*.parquet` bị `.gitignore` bỏ qua nên dù clone Git, bạn vẫn cần copy 14 file `.parquet` trong `data/export_parquet/` từ máy Mac sang `C:\nyc-taxi\export_parquet`.)*

---

## Bước 2 — Cài Power BI Desktop (miễn phí)

1. Trên máy Windows, mở **Microsoft Store** (biểu tượng túi mua sắm ở thanh taskbar dưới cùng).
2. Gõ `Power BI Desktop` vào ô tìm kiếm.
3. Chọn **Power BI Desktop** (của Microsoft Corporation) → bấm **Install (Cài đặt)** và đợi cài xong.
   - *(Hoặc tải bộ cài `.exe` miễn phí từ `https://powerbi.microsoft.com/downloads/`.)*

---

## Bước 3 — Mở file `.pbip` lần đầu

1. Mở File Explorer, đi tới thư mục `C:\nyc-taxi\powerbi\`.
2. **Nháy đúp chuột** vào file **`nyc_taxi_t3.pbip`** (biểu tượng Power BI màu vàng).
   - Nếu máy hỏi *"Open with..."*, chọn **Power BI Desktop** → **Always**.
   - Nếu Power BI hiện cửa sổ hỏi đăng nhập tài khoản Microsoft: bấm **dấu X** góc trên bên phải để đóng, **không cần đăng nhập** vẫn dùng bình thường.
3. Nếu Power BI báo cần bật tính năng dự án `.pbip` (chỉ gặp trên bản Power BI cũ trước 2024):
   - Vào **File → Options and settings → Options → Preview features**.
   - Tích chọn **Power BI Project (.pbip) save option** và **Store semantic model using TMDL format** → bấm **OK** → tắt Power BI rồi nháy đúp lại `nyc_taxi_t3.pbip`.
4. Sau khi mở thành công, bạn sẽ thấy ngay **7 tab trang** ở mép dưới màn hình (`1. Tổng quan & Tăng trưởng` đến `7. Theo ngày & giờ`) và cột **Data** bên phải đã có sẵn **16 bảng + 28 DAX Measures**!

---

## Bước 4 — Đổi đường dẫn thư mục dữ liệu (chỉ làm nếu KHÔNG đặt ở `C:\nyc-taxi\export_parquet`)

Nếu ở Bước 1 bạn đã đặt 14 file `.parquet` đúng tại `C:\nyc-taxi\export_parquet` thì **bỏ qua Bước 4**, sang luôn Bước 5!

Nếu bạn để 14 file ở chỗ khác (ví dụ `D:\BI\export_parquet`):
1. Trên thanh menu trên cùng (**Home**), bấm mũi tên nhỏ cạnh nút **Transform data** → chọn **Edit parameters**.
2. Ở ô **`DataFolder`**, dán đường dẫn thư mục chứa 14 file `.parquet` của bạn (không có dấu `\` ở cuối, ví dụ `D:\BI\export_parquet`).
3. Bấm **OK** → hiện thanh màu vàng *"There are pending changes in your queries"* → bấm **Apply changes**.

---

## Bước 5 — Bấm Refresh để nạp 24 tháng dữ liệu

1. Trên tab **Home**, bấm nút **Refresh** (biểu tượng 2 mũi tên xoay tròn).
2. Đợi khoảng **3–10 giây** cho Power BI đọc cả 14 file Parquet (~6,9 MB).
3. Nếu hiện bảng hỏi quyền riêng tư (*Privacy levels*), chọn **Ignore Privacy Levels checks for this file** → bấm **Save**.
4. Nạp xong không báo lỗi nghĩa là toàn bộ **89,89 triệu chuyến taxi** (đã tổng hợp sẵn) đã nằm gọn trong Power BI!

---

## Bước 6 — Kiểm tra nhanh xem số liệu đã khớp 100% chưa (30 giây)

1. Ở Trang 1 (`1. Tổng quan & Tăng trưởng`), trong khung **Visualizations** bên phải, bấm biểu tượng **Card** (ô có số `123`).
2. Trong khung **Data** bên phải, mở rộng bảng **`cube_monthly_detail`**.
3. Kéo measure **`Số chuyến`** thả vào ô **Fields** của Card → phải hiện đúng **`89,892,258`** (hoặc `89.89M`).
4. Kéo tiếp một Card thứ hai, thả **`Doanh thu`** → phải hiện đúng **`2,449,337,778.14`** (hoặc `2.45bn`).
5. Nếu đúng 2 số này, xin chúc mừng — **mô hình, quan hệ và 28 DAX measures đã hoạt động 100% chính xác!**

---

## Bước 7 — Kiểm tra 7 trang đã dựng sẵn

7 trang đã có sẵn biểu đồ cho cả 14 câu hỏi. Sau khi Refresh, đối chiếu nhanh các số sau:

| Trang | Câu | Kiểm tra | Phải ra |
|---|---|---|---|
| 2 | BQ07 | Zone đứng đầu biểu đồ Top 10 doanh thu | JFK Airport, khoảng 303,59 triệu USD |
| 2 | BQ13 | Bảng Tháng x Borough, dòng `2025-05`, cột Manhattan | 89.579.105,20 USD |
| 3 | BQ03 | Chọn một Borough ở góc trên | Biểu đồ theo tháng bên dưới đổi theo |
| 4 | BQ04 | Slicer "Loại sự kiện" | Đang chọn sẵn `Pickup`, tổng ma trận 89.892.258 (không cộng chung đón và trả) |
| 4 | BQ05 | Chọn `JFK` ở slicer Rate Code | Chỉ biểu đồ nhóm khách bên dưới đổi theo |
| 5 | BQ12 | Bản đồ dưới (lượt trả) | Tổng 88.656.699 lượt, ngoài bản đồ 675.745 lượt |
| 7 | BQ01 | Bấm `+` ở bảng Năm -> Tháng -> Ngày, ngày 01/11/2025 | 183.035 chuyến, 154.073 hành khách |
| 7 | BQ02 | Chọn Ngày 14/05/2025, Giờ đón 18, dòng Manhattan | VTS 239.948,18 USD, CMT 58.752,64 USD |

Danh sách dưới đây ghi biểu đồ và trường dữ liệu của từng trang, dùng để đối chiếu hoặc dựng lại khi cần:

- **Trang 1 (`1. Tổng quan & Tăng trưởng`) — BQ01, BQ11:**
  - 5 Card: `Số chuyến`, `Số hành khách`, `Doanh thu`, `Doanh thu mỗi chuyến`, `Độ phủ số khách (%)`.
  - 1 Line chart: X-axis = `dim_date[year_month]`, Y-axis = `Doanh thu`.
  - 1 Table: `dim_date[year_month]`, `Doanh thu`, `MoM % Doanh thu`, `YoY % Doanh thu`.
- **Trang 2 (`2. Doanh thu Borough & Giờ`) — BQ02, BQ07, BQ13:**
  - 1 Stacked column chart: X-axis = `cube_monthly_detail[borough_name]`, Legend = `cube_monthly_detail[vendor_label]`, Y-axis = `Doanh thu`.
  - 1 Table Top Zone: `dim_location[zone_name]`, `pbi_zone_map[revenue_amount]` (sắp xếp giảm dần).
  - 1 Line chart theo giờ: X-axis = `pbi_hourly[hour_number]`, Y-axis = `pbi_hourly[revenue_amount]` (trong khung Filters lọc `pbi_hourly[event_type] = Pickup`).
  - 1 Matrix (BQ13): Rows = `dim_date[year_month]`, Columns = `cube_monthly_detail[borough_name]`, Values = `Doanh thu`.
- **Trang 3 (`3. Thanh toán, Tốc độ & Tip`) — BQ03, BQ08:**
  - 100% Stacked column chart: X-axis = `cube_monthly_detail[borough_name]`, Legend = `cube_monthly_detail[payment_type_name]`, Y-axis = `Số chuyến`.
  - 1 biểu đồ 100% nữa theo tháng (BQ03): X-axis = `dim_date[year_month]`, cùng Legend và Y-axis.
  - 2 Clustered bar chart: Y-axis = `cube_monthly_detail[rate_code_name]`, X-axis lần lượt là `Tốc độ TB (mph)` và `Tip % TB`.
- **Trang 4 (`4. Đón-Trả, Profile & Tuyến`) — BQ04, BQ05, BQ06:**
  - 1 Matrix (bật conditional formatting nền màu): Rows = `pbi_hourly[day_of_week_name]`, Columns = `pbi_hourly[time_period]`, Values = `pbi_hourly[event_count]` + 1 Slicer `pbi_hourly[event_type]` (`Pickup` / `Drop-off`).
  - 1 Clustered column chart: X-axis = `dim_trip_profile[distance_band]`, Legend = `dim_trip_profile[passenger_group]`, Y-axis = `pbi_trip_profile[valid_trip_count]`; kèm 1 Slicer `dim_rate_code[rate_code_name]`.
  - 1 Clustered column chart theo tháng (BQ04): X-axis = `pbi_hourly[month_number]`, Legend = `pbi_hourly[calendar_year]`, Y-axis = `pbi_hourly[event_count]`.
  - 1 Table Top 10 tuyến: `dim_location[zone_name]` (đón), `dim_location_dropoff[zone_name]` (trả), `Số chuyến tuyến`, `Tỷ trọng tuyến (%)` (lọc Top 10 trong Filters).
- **Trang 5 (`5. Bản đồ, Phân rã & Lỗi`) — BQ09, BQ10, BQ12, BQ14:**
  - 1 Map (biểu tượng quả địa cầu): Latitude = `dim_location_geometry[centroid_lat]`, Longitude = `dim_location_geometry[centroid_lon]`, Bubble size = `Lượt đón bản đồ` + 1 Card `Lượt đón ngoài bản đồ` (phải ra `249,244`).
  - 1 Map lượt trả: giống trên, Bubble size = `pbi_zone_map[dropoff_count]`.
  - 1 Table phân rã: `dim_date[year_month]`, `Doanh thu`, `E_volume`, `E_amount`, `Tỷ trọng Residual trong ΔA (%)`.
  - 1 Clustered column chart chất lượng: X-axis = `dim_date[calendar_year]`, Values = `Tỷ lệ không hợp lệ (%)` và `Tỷ lệ Flex Fare (%)`.
- **Trang 6 (`6. Demo OLAP Cube`) — Trình diễn `ROLLUP` × `CUBE`:**
  - Tạo 5 Slicer đọc trực tiếp từ bảng gốc **`cube_taxi_trip`** (không phải `cube_monthly_detail`): `time_level`, `borough_name`, `vendor_label`, `payment_type_name`, `rate_code_name`.
  - 1 Table hiển thị: `time_level`, `calendar_year`, `quarter_number`, `month_number`, `borough_name`, `vendor_label`, `recorded_trip_count`, `revenue_amount` — khi chọn `time_level = All` và 4 chiều = `ALL` sẽ thấy ngay 1 dòng tổng duy nhất **89,892,258** chuyến / **2,449,337,778.14 USD** khớp bảng Fact!
- **Trang 7 (`7. Theo ngày & giờ`) — BQ01, BQ02 (đọc từ `pbi_daily`):**
  - 3 Slicer: `dim_date[year_month]`, `dim_date[full_date]`, `pbi_daily[hour_number]`.
  - 1 Line chart: X-axis = `dim_date[full_date]`, Y-axis = `Số chuyến theo ngày`, `Số hành khách theo ngày`.
  - 1 Matrix drill-down (BQ01): Rows = `dim_date[calendar_year]`, `dim_date[year_month]`, `dim_date[full_date]`, cùng 2 measure trên.
  - 1 Matrix tại một thời điểm (BQ02): Rows = `pbi_daily[borough_name]`, Columns = `pbi_daily[vendor_label]`, Values = `Doanh thu theo ngày`.
  - 1 Line chart theo giờ (BQ02): X-axis = `pbi_daily[hour_number]`, Legend = `pbi_daily[vendor_label]`, Y-axis = `Doanh thu theo ngày`.

---

## Bước 8 — Lưu ra file `.pbix` để nộp bài

1. Bấm **File → Save as**.
2. Ở ô **Save as type**, chọn **Power BI files (*.pbix)**.
3. Đặt tên `NYC_Taxi_BI_2024_2025.pbix` → bấm **Save**.
4. Từ giờ file `.pbix` này đã đóng gói sẵn cả dữ liệu bên trong — bạn có thể gửi nộp cho giảng viên hoặc mở trên bất kỳ máy Windows nào mà không cần copy kèm 14 file Parquet nữa!

---

## Gặp lỗi thường gặp thì xử lý nhanh thế nào?

| Lỗi gặp phải | Cách xử lý trong 10 giây |
|---|---|
| *"Could not find a part of the path C:\nyc-taxi\export_parquet\..."* | Làm lại **Bước 4** (`Edit parameters` → sửa `DataFolder` đúng chỗ bạn để 14 file `.parquet`). |
| Mở `.pbip` thấy khung biểu đồ nhưng trống số liệu | Chưa nạp dữ liệu: kiểm tra đủ 14 file `.parquet` và đường dẫn ở **Bước 4**, rồi bấm **Refresh** (Bước 5). |
| Số `Doanh thu` bị nhân đôi/nhân nhiều lần | Kiểm tra xem bạn có kéo nhầm cột từ `cube_taxi_trip` (chứa dòng `ALL`) thay vì **`cube_monthly_detail`** ở Trang 1–5 không. |
| Không thấy Map hiện bản đồ | Vào **File → Options and settings → Options → Security → Map and Filled Map visuals** → tích bật rồi khởi động lại Power BI. |
