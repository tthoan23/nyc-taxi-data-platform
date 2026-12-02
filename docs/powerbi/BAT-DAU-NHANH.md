# Bắt đầu nhanh trên Windows (đọc file này trước, 1 trang)

Mở file này bằng Notepad trong `C:\nyc-taxi\docs\powerbi\`. Chi tiết từng bước ở `huong-dan-tung-buoc.md`; file này chỉ là bản nhớ nhanh.

## Cần có sẵn trong C:\nyc-taxi\

- `export\` : 16 file `.parquet` + `taxi_zones.topojson`
- `docs\powerbi\` : 9 file hướng dẫn (có file này)

## 9 việc, theo thứ tự

1. **Mở Power BI Desktop**, File > Options > Preview features: bật *TMDL view*, *Shape map* (nếu có). Data Load: **tắt** "Autodetect relationships". Lưu file `C:\nyc-taxi\nyc-taxi-dashboard.pbix`.
2. **Transform data**: tạo tham số `ThuMucDuLieu` = `C:\nyc-taxi\export\`, rồi dán mã M từng bảng từ `power-query.md` (đúng thứ tự trong file). Tắt Enable load của `dim_location_geometry`. Close & Apply.
3. **Model view**: `dim_date` > *Mark as date table* > `full_date`. Ẩn cột, Sort by column, tạo hierarchy theo `power-query.md` và `huong-dan-tung-buoc.md` bước 3.
4. **Quan hệ**: tạo 20 quan hệ theo bảng trong `quan-he.md` (dimension phía 1 → bảng agg phía \*, single, active).
5. **Cột tính** `agg_od_monthly[Tuyến]`: dán DAX trong `measures.md`, mục "Tạo cột tính".
6. **Measure**: TMDL view > dán **toàn bộ** `measures.tmdl` > Apply. Lỗi thì dùng `measures.md` (dán tay).
7. **Nghiệm thu trước khi vẽ**: bảng tạm với năm + vài measure, so với 4 số bên dưới.
8. **Dựng 10 trang** theo `trang-dashboard.md` (mỗi trang một bảng visual). Mỗi trang có slicer năm + ghi chú "theo thời điểm đón/trả".
9. **Bản đồ**: Shape map > Map settings > Custom map > `C:\nyc-taxi\export\taxi_zones.topojson`. Trường Location = `location_key_text`.

## 4 số để biết mô hình đúng (bước 7)

| Measure | 2024 | 2025 |
|---|---:|---:|
| Số chuyến | 41.169.681 | 48.722.577 |
| Doanh thu | 1.145.446.436,05 | 1.303.891.342,09 |
| Doanh thu mỗi chuyến | 28,7749 | 28,9247 |
| MoM % Doanh thu (tháng 2025-06) | | −4,50% |

Tổng 2 năm: 89.892.258 chuyến, 2.449.337.778,14 USD. Nếu lệch: kiểm tra kiểu tiền là Fixed decimal, đủ 20 quan hệ, đã Mark as date table. Số đối chiếu đầy đủ ở `so-doi-chieu.md`.

## 5 điều dễ sai

- Bảng theo tháng (`agg_od_monthly`, `agg_profile_monthly`, `agg_quality_monthly`): **không** đặt ngày lên trục, chỉ từ cấp tháng trở lên.
- Nhóm khách/quãng đường (`dim_trip_profile`): dùng measure có chữ **(hồ sơ)**, không dùng `[Số chuyến]`.
- Lượt đón theo ngày **đón**, lượt trả theo ngày **trả**; ghi rõ trên từng trang.
- Cube (trang 10): mỗi visual phải có bộ lọc cấp visual như `trang-dashboard.md`, và tắt Totals.
- Top N tuyến (trang 6): lọc Top N trên cột `Tuyến`, không lọc trên hai cột zone riêng.

## Nếu kẹt

| Triệu chứng | Làm gì |
|---|---|
| TMDL báo lỗi cú pháp | Dán tay từ `measures.md` |
| Shape map không tô màu | Thử bubble map, hoặc scatter chart theo `centroid_lon`, `centroid_lat` (trang 7) |
| MoM, YoY luôn trống | Kiểm tra đã Mark as date table; xem `huong-dan-tung-buoc.md` mục "Điểm chưa chắc chắn" 3, 7 |
| Số lệch khi nghiệm thu | Chụp màn hình + tên measure gửi lại để sửa DAX |
