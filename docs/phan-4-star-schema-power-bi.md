# Phần 4 — Star Schema & Power BI (BQ01–BQ14)

> Nguồn đối chiếu: nhánh `t3-de-hieu` — `taxi_dbt/models/olap/cube_taxi_trip.sql`, `taxi_etl/data_exporters/export_parquet.py`, `powerbi/nyc_taxi_t3.SemanticModel/`, `docs/huong-dan-powerbi.md`, `docs/tra-loi-nghiep-vu.md`. Mọi số liệu lấy từ kho 24 tháng (01/2024–12/2025).

## 1. Sơ đồ & luồng xử lý

```
dds.fact_taxi_trip (89.892.258 dòng, 59 cột) + 7 dimension          ← Star Schema trong DuckDB
   │
   ├─ dbt cube_taxi_trip:  ROLLUP(năm, quý, tháng) × CUBE(borough, vendor, payment, rate_code)
   │                        → olap.cube_taxi_trip  34.387 dòng, chỉ lưu TỬ SỐ & MẪU SỐ
   │
   └─ export_parquet (ZSTD) → data/export_parquet/  14 file ≈ 6,9 MB
        • 1 cube:  cube_taxi_trip (2,2 MB)            → BQ01–03, 07–11, 13 (tháng), 14
        • 5 bảng phụ (chiều mà cube không có):
            pbi_daily (ngày × giờ × borough × Vendor) → BQ01, BQ02 theo ngày, giờ
            pbi_hourly (giờ/thứ)       → BQ04, BQ13     pbi_trip_profile → BQ05
            pbi_od_routes (tuyến O-D)  → BQ06           pbi_zone_map     → BQ07 (zone), BQ12
        • 8 dimension: dim_date, dim_time, dim_location, dim_location_geometry,
                       dim_vendor, dim_rate_code, dim_payment_type, dim_trip_profile
   │
   ▼
Power BI (Import) — Power Query:
   cube_taxi_trip ──Duplicate──► cube_monthly_detail
       lọc time_level = "Month" và 4 chiều <> "ALL", thêm month_date = #date(năm, tháng, 1)
   dim_location   ──Duplicate──► dim_location_dropoff (vai trò "zone trả" cho BQ06)
   │
   ▼
Model View (1 → *, lọc một chiều):
   dim_date[full_date]           1 ─ * cube_monthly_detail[month_date]   (MoM/YoY)
   dim_date[full_date]           1 ─ * pbi_daily[full_date]              (Trang 7)
   dim_location[location_key]    1 ─ * pbi_zone_map, pbi_od_routes[pickup_location_key]
   dim_location_dropoff          1 ─ * pbi_od_routes[dropoff_location_key]
   dim_location                  1 ─ 1 dim_location_geometry (centroid_lat/lon cho bản đồ)
   dim_trip_profile, dim_rate_code 1 ─ * pbi_trip_profile
   cube_taxi_trip (gốc)          — đứng riêng, chỉ dùng cho Trang 6 Demo OLAP
   │
   ▼
DAX measures (DIVIDE(SUM, SUM)) → 7 trang Dashboard
```

**Bố cục 7 trang**

| Trang | Nội dung | BQ | Bảng nguồn |
|---|---|---|---|
| 1 | Tổng quan & tăng trưởng (Card KPI, biểu đồ theo tháng, MoM/YoY) | BQ01 (tháng, năm), BQ11 | `cube_monthly_detail` |
| 2 | Doanh thu theo Borough × Vendor, Top 10 zone theo doanh thu, xu hướng theo giờ, bảng tháng × borough | BQ02, BQ07, BQ13 | cube + `pbi_zone_map` + `pbi_hourly` |
| 3 | Tỷ trọng thanh toán theo borough và theo tháng; tốc độ & tip theo rate code | BQ03, BQ08 | `cube_monthly_detail` |
| 4 | Ma trận thứ × khung giờ và cột theo tháng (chọn `Pickup` hoặc `Drop-off`, không cộng chung); Trip Profile kèm slicer Rate Code; bảng top tuyến | BQ04, BQ05, BQ06 | `pbi_hourly`, `pbi_trip_profile`, `pbi_od_routes` |
| 5 | 2 bản đồ (lượt đón, lượt trả); phân rã T5↔T6; tỷ lệ lỗi & Flex Fare 2024↔2025 | BQ09, BQ10, BQ12, BQ14 | cube + `pbi_zone_map` |
| 6 | Demo OLAP: slicer `time_level` + 4 chiều để Roll-up/Drill-down/Slice/Dice | — | `cube_taxi_trip` gốc |
| 7 | Theo ngày & giờ: đường theo ngày, drill-down Năm → Tháng → Ngày, borough × Vendor theo ngày và giờ | BQ01 (ngày), BQ02 (ngày, giờ) | `pbi_daily` |

## 2. Tại sao làm như vậy?

- **Vì sao không nạp thẳng fact 89,9 triệu dòng vào Power BI?** 24 file nguồn nặng 1.452 MB; trong khi 14 câu BQ chỉ cần số tổng hợp. Xuất 14 file ≈ 6,9 MB (nhỏ hơn ~210 lần) giúp Power BI mở trong vài giây trên máy sinh viên, mà dòng tổng của cube vẫn khớp từng cent với fact (`olap_cube_reconciliation` PASS). Đổi lại: không drill được xuống từng chuyến — chấp nhận được vì không có BQ nào cần.
- **Vì sao cube chỉ lưu tử số & mẫu số, không lưu sẵn tỷ lệ?** Tỷ lệ không cộng được. Doanh thu/chuyến 2024 = 28,7749, 2025 = 28,9247; lấy trung bình hai số được 28,8498, nhưng đáp án đúng 24 tháng là **28,8545** = tổng doanh thu ÷ tổng chuyến đủ điều kiện. Lưu `revenue_amount` và `revenue_eligible_count` riêng thì Power BI tự tính đúng ở mọi lát cắt.
- **Vì sao phải lọc `cube_monthly_detail`?** Cube có 4 mức thời gian (`All/Year/Quarter/Month`) × 16 tổ hợp `CUBE` = **64 grouping set**; mỗi chuyến xuất hiện đúng 1 lần trong mỗi set. Kéo thẳng `SUM(revenue_amount)` trên cube gốc sẽ ra 64 × 2.449.337.778,14 ≈ **156,76 tỷ USD**; chỉ lọc `Month` mà quên lọc `'ALL'` vẫn ra ×16 ≈ **39,19 tỷ USD**. Giữ đúng mức "lá" (Month, không có `ALL`) thì Power BI tự cộng lên quý/năm/tổng và ra đúng **2.449.337.778,14 USD**.
- **Vì sao mọi measure tỷ lệ/trung bình viết `DIVIDE(SUM(tử), SUM(mẫu))`?** `AVERAGE` trên cube sẽ coi một ô 5 chuyến nặng ngang ô 1 triệu chuyến (trung bình của trung bình). `DIVIDE` còn trả `BLANK` thay vì lỗi khi mẫu số = 0 (vd. ô borough `Unknown` không có chuyến đủ điều kiện doanh thu).
- **Vì sao có thêm 5 bảng `pbi_*` mà không nhét giờ/zone vào CUBE?** Thêm 24 giờ × 266 zone vào `CUBE` sẽ nhân số dòng lên hàng triệu và phần lớn là dòng `ALL` vô dụng. Mỗi bảng `pbi_*` chỉ nhóm đúng chiều mà câu hỏi cần (vd. `pbi_od_routes` 105.023 dòng cho BQ06, `pbi_daily` 228.336 dòng cho BQ01, BQ02 theo ngày và giờ).
- **Vì sao nhân đôi `dim_location` thành `dim_location_dropoff`?** Tuyến BQ06 cần tên cả zone đón lẫn zone trả trên cùng một bảng. Power BI chỉ cho 1 quan hệ active giữa 2 bảng; bảng vai trò (role-playing) thứ hai tránh phải viết `USERELATIONSHIP` trong từng measure.
- **Phân rã doanh thu BQ09–BQ10.** Với `R = N × A` (N = số chuyến đủ điều kiện, A = doanh thu/chuyến), tháng 0 → tháng 1:
  `E_volume = (N1 − N0) × A0`, `E_amount = N1 × (A1 − A0)` ⇒ `E_volume + E_amount = ΔR` **chính xác, không có số hạng tương tác**.
  Số thật 06/2025 so 05/2025: `E_volume = −6.311.625,51` + `E_amount = +791.189,95` = **−5.520.435,56 USD** (khớp ΔR, MoM −4,4954%). Nghĩa là doanh thu giảm do **ít chuyến hơn** (tháng 6 có 30 ngày), còn tiền mỗi chuyến lại tăng `ΔA = +0,1991 USD`. `Residual` (= total − tổng các khoản đã biết) chiếm **28,17%** ΔA ⇒ cần thận trọng khi quy nguyên nhân cho từng khoản phí.

## 3. Câu hỏi dễ bị hỏi xoáy

1. **"Power BI có Star Schema không, hay chỉ là bảng phẳng?"** — Star Schema nằm ở `dds` (fact 59 cột + 7 dim). Ở Power BI là các **bảng tổng hợp (aggregate)** sinh từ star đó: cube đã denormalize sẵn tên borough/vendor/payment/rate code nên không cần nối dim; các bảng `pbi_*` giữ khóa ngoại và nối về `dim_location`, `dim_trip_profile`, `dim_rate_code` theo hình sao thu nhỏ.
2. **"Nếu chỉ lọc `time_level = Month` thì sai thế nào?"** — Vẫn còn 15/16 tổ hợp có `'ALL'` ⇒ tổng ×16 (≈ 39,19 tỷ USD). Bằng chứng nhanh: Card "Doanh thu" không lọc phải ra đúng **2.449.337.778,14**; khác số này là mô hình sai.
3. **"E_amount sao lại nhân với N1 chứ không phải N0?"** — Để hai thành phần cộng lại đúng bằng ΔR. Nếu dùng N0 cho cả hai thì còn dư số hạng `ΔN × ΔA` không biết gán cho ai. Kiểm chứng: −6.311.625,51 + 791.189,95 = −5.520.435,56 = ΔR.
4. **"Tip % TB và Tip % (tổng/tổng) khác nhau gì, dùng cái nào?"** — `Tip % TB = Σ tip% ÷ số chuyến đủ điều kiện` là trung bình theo **chuyến** (mỗi chuyến 1 phiếu); `Σ tip ÷ Σ cước` là tỷ lệ theo **tiền** (chuyến đắt nặng hơn). Cả hai đều đúng về toán; phải nói rõ đang trả lời "mỗi chuyến tip trung bình bao nhiêu %" (bản theo chuyến) hay "tip chiếm bao nhiêu % tổng cước" (bản theo tiền).
5. **"Bản đồ BQ12 có đủ chuyến không?"** — `dim_location` có 266 dòng nhưng shapefile chỉ có 263 hình (zone 264/265 "N/A" và khóa 0 Missing không có tọa độ). Map hiện **89.643.014** lượt đón; **249.244** lượt nằm ngoài bản đồ được hiện riêng bằng Card để tổng vẫn khớp. Lượt trả: **88.656.699** trên bản đồ và **675.745** ngoài bản đồ (tập `Drop-off Eligible`, chỉ tính chuyến có giờ trả sau giờ đón).

## 4. Góp ý cho nội dung

- **Bỏ bẫy cộng đúp ngay từ nguồn.** Thay vì xuất cube đầy đủ rồi dặn "nhớ Duplicate và lọc", nên xuất thêm 1 file `cube_monthly.parquet` (chỉ `GROUP BY` tháng × 4 chiều, không `ROLLUP/CUBE`) cho các trang báo cáo dùng `cube_monthly_detail`. Cube có dòng `ALL` chỉ để demo Trang 6 — có thể demo luôn bằng SQL trong DuckDB, đỡ một bảng trùng lặp trong Power BI.
- **Ba dimension xuất ra nhưng không dùng.** `dim_time`, `dim_vendor`, `dim_payment_type` không có quan hệ nào trong `relationships.tmdl` (cube đã có sẵn nhãn chữ) → bỏ khỏi danh sách export, còn 11 file.
- **Gộp `dim_location_geometry` vào `dim_location`.** Bản đồ chỉ dùng `centroid_lat/lon`; cột `geometry` (WKT đa giác) nhiều khả năng chiếm phần lớn 644 KB của hai file này nhưng không visual nào đọc. Thêm 2 cột tọa độ vào `dim_location` → bỏ được quan hệ 1–1 và một file.
- **DAX phân rã lặp code.** `E_volume`, `E_amount`, `Tỷ trọng Residual` đều tự tính lại `N1`, `N0`, `A0`. Nên tách 3 measure nền (`[N DT]`, `[N DT tháng trước]`, `[A tháng trước]`) rồi dùng lại — ngắn, dễ đọc, sửa một chỗ.
- **Tài liệu lệch nhau, cần thống nhất.**
  - Nhánh `t3` còn giữ bản dashboard 6 trang cũ, bản 7 trang mới nằm ở `t3-de-hieu` → nhóm nên chốt nộp bản ở `t3-de-hieu`.
- **Report `.pbip` đã dựng đủ 7 trang.** Truy vấn của các biểu đồ mới đã chạy đối chiếu trên file Parquet và khớp kho. Còn lại: mở trên Power BI Desktop, Refresh, đối chiếu theo bảng ở Bước 7 của `docs/huong-dan-powerbi-tu-a-den-z.md` rồi chụp màn hình.
