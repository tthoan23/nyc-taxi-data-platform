# BÁO CÁO ĐỒ ÁN THỰC HÀNH (BẢN HOÀN CHỈNH `Final_v2`)

**ĐẠI HỌC QUỐC GIA THÀNH PHỐ HỒ CHÍ MINH**  
**TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN — KHOA CÔNG NGHỆ THÔNG TIN**  
**Môn học:** Hệ thống thông tin phục vụ trí tuệ kinh doanh (Business Intelligence)  
**Chủ đề:** Xây dựng hệ thống BI phân tích hoạt động vận tải và doanh thu Yellow Taxi tại thành phố New York giai đoạn 2024–2025

| Mã nhóm | Họ và tên |
| :--- | :--- |
| NHÓM 9 | Lê Võ Phú Danh |
|  | Tôn Thất Hoàn |
|  | Trần Nguyễn Lộc Quý |
|  | Nguyễn Minh Tiến |

> **Ghi chú phiên bản:** Tài liệu này nâng cấp từ bản `Final_v1` (thiết kế DDS, Chương 1–7 trong `docs/bao-cao.md` và Google Doc *Đồ án Taxi* ngày 29/11/2026), bổ sung đầy đủ khung kiến thức môn BI và toàn bộ kết quả triển khai thực tế từ kho mã nguồn (`sql/`, `taxi_etl/`, `taxi_dbt/`, `powerbi/`, `docs/bao-cao-etl-olap.md`, `docs/quyet-dinh.md`, `docs/giai-thich-etl.md`, `docs/gop-y-cai-tien-thiet-ke.md`, `docs/tra-loi-nghiep-vu.md`, `docs/huong-dan-powerbi.md`). Mọi số liệu đều gắn với nguồn kiểm chứng cụ thể; các điểm chênh lệch giữa tài liệu cũ và code hiện tại được ghi chú minh bạch.

---

## Mục lục

- **1 Tổng quan đề tài và Khung kiến trúc BI**
  - 1.1 Bối cảnh
  - 1.2 Đối tượng sử dụng
  - 1.3 Phạm vi và giới hạn
  - 1.4 Yêu cầu hệ thống
  - 1.5 Khung kiến trúc BI (BI Framework) và phân biệt OLTP vs OLAP
- **2 Câu hỏi nghiệp vụ và KPI**
  - 2.1 Câu hỏi nghiệp vụ (BQ01–BQ14)
  - 2.2 Định nghĩa doanh thu
  - 2.3 Quy tắc thời gian và địa lý
- **3 Dữ liệu nguồn và Data Profiling**
  - 3.1 Các bảng nguồn
  - 3.2 Phát hiện chính và cách xử lý
  - 3.3 Ảnh hưởng đến thiết kế (Bảng truy vết TV01–TV18) và hai cấp độ Missing Value
- **4 Quy trình nghiệp vụ và Grain**
  - 4.1 Quy trình mô hình hóa chiều 4 bước và lựa chọn loại Fact Table
  - 4.2 Grain của Fact Taxi Trip
  - 4.3 Grain của các dimension
  - 4.4 Định danh và khử trùng
  - 4.5 Cờ chất lượng
  - 4.6 Các tập dòng dùng để tính KPI
- **5 Dimensions, Hierarchies và Chiến lược SCD**
  - 5.1 Danh sách dimension và hierarchy
  - 5.2 Dim Date
  - 5.3 Dim Time
  - 5.4 Dim Location
  - 5.5 Bảng hình học `dim_location_geometry`
  - 5.6 Dim Vendor, Rate Code, Payment Type
  - 5.7 Dim Trip Profile
  - 5.8 Quản lý khóa (Natural Key vs Surrogate Key) và Chiến lược SCD
- **6 Thiết kế kho dữ liệu (Star Schema & KPI)**
  - 6.1 Lược đồ Star Schema và lý do lựa chọn so với Snowflake / Galaxy
  - 6.2 Fact Taxi Trip
  - 6.3 Phân loại measure
  - 6.4 Truy vết yêu cầu: câu hỏi → dimension → thao tác OLAP
  - 6.5 Công thức KPI
  - 6.6 Quy tắc thời lượng, tốc độ, tip
  - 6.7 Tuyến đường phổ biến
  - 6.8 So sánh MoM và YoY
  - 6.9 Phân rã biến động doanh thu
- **7 Kiến trúc kho dữ liệu và Luồng dữ liệu**
  - 7.1 Đặc trưng của Data Warehouse trong đồ án
  - 7.2 So sánh phương pháp tiếp cận Kimball và Inmon
  - 7.3 Phân loại Data Store và lựa chọn Data Flow Architecture (`Single DDS`)
- **8 Thiết kế và triển khai Pipeline ETL**
  - 8.1 Kiến trúc ETL/ELT và luồng điều phối 17 block trên Mage
  - 8.2 Chiến lược rút trích (Extract) và Incremental Load bằng `LSET` / `CET`
  - 8.3 Tổ chức tầng Staging và quy trình Transform 3 bước (`sql/clean_stage.sql`)
  - 8.4 Chiến lược nạp (Load), Rollback, Checkpoint và Kiểm thử phục hồi lỗi
  - 8.5 Minh họa đường đi của một chuyến taxi thật qua 17 block
  - 8.6 Đánh giá 3 cấp độ thiết kế và hướng mở rộng Production
- **9 Quản trị Chất lượng dữ liệu (Data Quality) và Hệ thống Metadata**
  - 9.1 Quy trình Data Quality (Data Firewall, DQ Database, DQ Reports)
  - 9.2 Bộ kiểm thử tự động (Unit test và 57 `dbt test`)
  - 9.3 Hệ thống 7 loại Metadata trong kho dữ liệu
- **10 Tầng OLAP Cube và Dashboard Power BI**
  - 10.1 Thiết kế khối đa chiều `olap.cube_taxi_trip` (MDB / OLAP từ DDS)
  - 10.2 Minh họa 4 phép toán OLAP trên dữ liệu Yellow Taxi
  - 10.3 Triển khai Semantic Model và Dashboard Power BI
- **11 Kết quả thực nghiệm 24 tháng, Trả lời BQ01–BQ14 và Kết luận**
  - 11.1 Đối soát số liệu toàn kho 24 tháng
  - 11.2 Kết quả KPI chính 2024 vs 2025
  - 11.3 Trả lời chi tiết 14 câu hỏi nghiệp vụ (BQ01–BQ14) và đối chiếu nhánh cũ
  - 11.4 Kết luận, hạn chế và hướng phát triển

---

# **1 Tổng quan đề tài và Khung kiến trúc BI**

## **1.1 Bối cảnh**

Yellow Taxi là một trong những phương tiện vận tải hành khách chính của New York. Cơ quan NYC Taxi and Limousine Commission (TLC) công bố dữ liệu từng chuyến đi, gồm thời gian, điểm đón/trả, số hành khách, quãng đường, giá cước, phụ phí và hình thức thanh toán.

Dữ liệu có hàng chục triệu dòng mỗi năm, cách ghi nhận khác nhau giữa các Vendor và schema thay đổi theo năm (ví dụ phí CBD `cbd_congestion_fee` chỉ xuất hiện từ 2025). Đồ án xây dựng kho dữ liệu đa chiều, quy trình ETL tự động, tầng OLAP và dashboard để phân tích sản lượng, doanh thu và luồng di chuyển, đồng thời kiểm soát chất lượng dữ liệu.

## **1.2 Đối tượng sử dụng**

Hệ thống giả định phục vụ NYC TLC; đây không phải sản phẩm do TLC đặt hàng.

| **Đối tượng** | **Nhu cầu** |
| :--- | :--- |
| Quản lý vận tải | Theo dõi số chuyến, doanh thu, tăng trưởng |
| Chuyên viên phân tích | Giải thích biến động theo MoM, YoY, cơ cấu giá cước |
| Chuyên viên quy hoạch | Xác định khu vực và giờ cao điểm, tuyến phổ biến |
| Chuyên viên chất lượng dữ liệu | Theo dõi dữ liệu thiếu, ngoại lai, sai lệch theo Vendor |

## **1.3 Phạm vi và giới hạn**

**Phạm vi.** Nhóm dùng 24 file Parquet tháng 01/2024–12/2025 (**89.892.322** bản ghi, tổng **1.452,4 MB**), cùng Taxi Zones Lookup (CSV, 265 dòng) và Taxi Zones Boundary (Shapefile, 263 hình). Thiết kế vẫn mở rộng được nhờ Incremental Load theo tháng (`LSET`/`CET`) và `dim_date` có thể kéo dài.

**Giới hạn dữ liệu.**

- Không có mã hành khách, tài xế hay phương tiện, nên số hành khách không phải số khách duy nhất.
- `VendorID` là nhà cung cấp thiết bị công nghệ, không phải hãng taxi. Dữ liệu không có chi phí nên không tính lợi nhuận.
- Tip tiền mặt không được ghi nhận đầy đủ; tổng tiền không phải doanh thu thuần.
- Tuyến OD chỉ là cặp vùng đón/trả, không phải lộ trình GPS.
- Cách ghi nhận khoản tiền âm và phụ phí chưa được TLC xác nhận. Giá trị thiếu không được tự điền 0.

## **1.4 Yêu cầu hệ thống**

| **Nhóm yêu cầu** | **Nội dung** |
| :--- | :--- |
| Phân tích | Số chuyến, hành khách, doanh thu, tốc độ, khoảng cách, thanh toán; so sánh MoM, YoY; phân rã biến động doanh thu |
| OLAP | Lọc theo thời gian, địa lý, Vendor, Rate Code, Payment Type; drill-down, roll-up, slice & dice, pivot |
| ETL | Full Load, Incremental Load theo tháng, phát hiện file đăng lại, chạy lại không sinh dòng trùng |
| Chất lượng | Kiểm thử khóa, grain, miền giá trị, đối soát số dòng ở từng tầng |
| Truy vết | Metadata file, batch, checksum SHA-256, phiên bản quy tắc (`rule_version`), nhật ký kiểm thử |
| Công cụ | Python, DuckDB, GeoPandas, Mage AI, dbt Core, Power BI Desktop |

## **1.5 Khung kiến trúc BI (BI Framework) và phân biệt OLTP vs OLAP**

### **Mục tiêu và 4 thành phần cấp cao của hệ thống BI**

Hệ thống BI (*Business Intelligence*) gồm các ứng dụng, kỹ thuật và tiến trình thu thập – chuyển hóa dữ liệu nhằm tăng khả năng kiểm soát thông tin, hỗ trợ phân tích và ra quyết định dựa trên dữ liệu. Đồ án hiện thực hóa đầy đủ 4 thành phần cấp cao:

| **Thành phần BI** | **Hiện thực trong đồ án** |
| :--- | :--- |
| **Data Warehouse (Kho dữ liệu)** | File DuckDB `warehouse/taxi_t3.duckdb` gồm 5 schema: `stage`, `dds`, `olap`, `etl` và `audit` |
| **Business Analytics (Công cụ phân tích)** | Truy vấn phân tích trên SQL (`sql/cau_hoi_nghiep_vu.sql`), khối `olap.cube_taxi_trip` và bộ hàm DAX phân rã doanh thu |
| **Business Performance Management (Quản trị hiệu suất)** | Hệ thống KPI chuẩn hóa (`BQ01–BQ14`), chỉ số tăng trưởng `MoM`/`YoY`, độ phủ dữ liệu (`TV18`) và tỷ lệ lỗi dữ liệu (`BQ14`) |
| **User Interface (Giao diện người dùng)** | Dự án Power BI `powerbi/nyc_taxi_t3.pbip` (bộ 14 file Parquet nén ZSTD và 7 trang dashboard) |

### **BI Framework theo 3 lớp trọng tâm và 4 tầng công nghệ**

- **Information Architecture** (*xác định ngữ cảnh nghiệp vụ*):
  - **What** (cần phân tích gì?): Sản lượng chuyến/hành khách, doanh thu và cơ cấu cước/phụ phí, hành vi đón–trả theo giờ/thứ, tuyến OD phổ biến, bản đồ zone và chất lượng dữ liệu.
  - **Who** (ai sử dụng?): 4 nhóm đối tượng tại mục 1.2 (quản lý vận tải, chuyên viên phân tích, quy hoạch, chất lượng dữ liệu).
  - **Where** (dữ liệu ở đâu và xử lý ở đâu?): Nguồn tĩnh TLC lưu tại `data/raw/` → tích hợp và làm sạch trong DuckDB (`taxi-mage-t3`) → xuất 14 file Parquet gọn nhẹ (`data/export_parquet/`) → phân tích trên Power BI Desktop.
  - **Why** (tại sao cần xây dựng BI?): Khối lượng lớn (~90 triệu dòng/2 năm), khác biệt giữa các Vendor, schema thay đổi từ 2025 (phí CBD) và tỷ lệ dữ liệu thiếu/lỗi tăng mạnh theo năm (Flex Fare tăng từ 9,94% lên 23,83%).
- **Data Architecture** (*vòng đời dữ liệu cấp cao*): Dữ liệu đi một chiều qua `Source → Staging → DDS → OLAP → Power BI`, không chỉnh sửa file nguồn gốc, tách rõ kho lưu trữ nội bộ (`stage`, `etl`, `audit`) và kho phục vụ người dùng cuối (`dds`, `olap`).
- **Technology & Product Architecture** (*4 tầng công nghệ*):

```mermaid
flowchart TB
    L4["Tầng 4: BI & Analytics<br/>Power BI Desktop (Semantic Model, DAX, 7 trang Dashboard) + sql/cau_hoi_nghiep_vu.sql"]
    L3["Tầng 3: Information Access & Data Integration<br/>Mage AI (17 block) + dbt Core (models, seeds, 57 tests) + GeoPandas + Export Parquet ZSTD"]
    L2["Tầng 2: Data Warehousing<br/>DuckDB (taxi_t3.duckdb: stage, dds, olap, etl, audit) | 2GB RAM, 2 threads"]
    L1["Tầng 1: Data Sources<br/>24 file Yellow Taxi Parquet (01/2024–12/2025) + Taxi Zones CSV + Taxi Zones Shapefile"]

    L1 --> L2
    L2 --> L3
    L3 --> L4
```

### **Phân biệt hệ thống OLTP và OLAP trong bài toán Yellow Taxi**

Hệ thống vận hành ghi nhận từng cuốc xe của TLC/Vendor là **OLTP**, còn kho dữ liệu phân tích đồ án xây dựng là **OLAP**:

| **Tiêu chí** | **OLTP (Hệ thống gốc TLC / đồng hồ taxi)** | **OLAP (Hệ thống BI đồ án)** |
| :--- | :--- | :--- |
| **1. Purpose (Mục đích)** | Ghi nhận giao dịch cuốc xe hằng ngày theo thời gian thực | Báo cáo, tổng hợp và phân tích đa chiều (`BQ01–BQ14`) |
| **2. Design (Thiết kế)** | Hướng ứng dụng (Application-oriented), tối ưu ghi | Hướng chủ đề (Subject-oriented), Star Schema & OLAP Cube |
| **3. Data (Dữ liệu)** | Hiện hành, tác nghiệp (Up-to-date, operational) | Hợp nhất, lưu lịch sử 24 tháng (`01/2024–12/2025`) |
| **4. Size (Quy mô)** | Snapshot từng đợt chuyến đi theo ngày/tháng | Lưu trữ lớn (~89,89 triệu dòng hợp nhất, 1,45 GB Parquet thô) |
| **5. Queries (Truy vấn)** | Giao dịch đơn giản, thêm/sửa/xóa liên tục | Truy vấn tổng hợp phức tạp (`ROLLUP`/`CUBE`, `MoM`/`YoY`), cập nhật theo lô (batch) |
| **6. Users (Người dùng)** | Hàng nghìn thiết bị/tài xế/hệ thống tác nghiệp | Nhóm nhỏ quản lý, chuyên viên phân tích & quy hoạch |

---

# **2 Câu hỏi nghiệp vụ và KPI**

## **2.1 Câu hỏi nghiệp vụ**

Các câu hỏi dưới đây lấy từ yêu cầu cơ bản và nâng cao của đề bài. Mã `BQ` được dùng xuyên suốt báo cáo để truy vết từ câu hỏi đến thiết kế và kết quả.

| **Mã** | **Câu hỏi** | **KPI** | **Xem theo** |
| :--- | :--- | :--- | :--- |
| BQ01 | Số chuyến và số hành khách theo ngày, tháng, năm là bao nhiêu? | Số chuyến, số hành khách | Ngày, tháng, năm |
| BQ02 | Doanh thu theo borough/zone và Vendor (CMT, VTS) theo ngày, giờ, tháng, năm? | Doanh thu, doanh thu mỗi chuyến | Borough, Zone, Vendor, giờ, ngày, tháng, năm |
| BQ03 | Số chuyến theo hình thức thanh toán ở mỗi borough theo tháng? | Số chuyến, tỷ trọng thanh toán | Hình thức thanh toán, Borough, tháng |
| BQ04 | Lượt đón/trả tập trung vào khung giờ, thứ, tháng nào? | Số lượt đón, số lượt trả | Khung giờ, thứ, tháng |
| BQ05 | Số chuyến theo nhóm hành khách (1, 2–4, 5+) tại từng Rate Code và khoảng cách? | Số chuyến | Nhóm hành khách, loại biểu giá, nhóm quãng đường |
| BQ06 | Top N tuyến (zone đón → zone trả) phổ biến nhất? | Số chuyến theo tuyến, tỷ trọng tuyến | Vùng đón, vùng trả |
| BQ07 | Tổng doanh thu theo borough/zone? | Doanh thu | Borough, Zone |
| BQ08 | Tip trung bình (%) và tốc độ trung bình theo Rate Code? | Tip trung bình (%), tốc độ trung bình | Loại biểu giá |
| BQ09 | Doanh thu tháng 5 tăng hay giảm so với tháng 6 (từng năm)? Vì sao? | Doanh thu, doanh thu mỗi ngày, mức thay đổi | Tháng, Vendor, Zone, loại biểu giá |
| BQ10 | Khi doanh thu tăng mà số chuyến gần như không đổi, yếu tố nào làm tăng doanh thu mỗi chuyến? | Phần tăng do số chuyến, phần tăng do tiền mỗi chuyến | Cước, tip, phụ phí, loại biểu giá |
| BQ11 | Doanh thu và số chuyến thay đổi thế nào so với tháng trước, năm trước? | Tăng trưởng theo tháng (MoM), theo năm (YoY) | Tháng, năm |
| BQ12 | Pickup/drop-off phân bố ra sao trên bản đồ? | Số lượt đón, số lượt trả | Zone trên bản đồ |
| BQ13 | Doanh thu borough theo tháng và xu hướng theo giờ? | Doanh thu | Borough, tháng, giờ |
| BQ14 | Bao nhiêu bản ghi không đủ điều kiện tính KPI, vì sao? | Tỷ lệ chuyến không hợp lệ | Vendor, tháng, loại lỗi |

## **2.2 Định nghĩa doanh thu**

Dữ liệu không có chi phí, và `total_amount` đã gồm thuế, phí cầu đường và tip, nên **Revenue** là tổng giá trị giao dịch, không phải doanh thu thuần. Nhóm dùng các chỉ tiêu sau:

| **Chỉ tiêu** | **Định nghĩa** |
| :--- | :--- |
| Recorded Transaction Amount | Tổng `total_amount` của mọi dòng trong Fact, giữ dấu âm |
| Revenue | Tổng `total_amount` trên các dòng Revenue Eligible (mục 4.6) |
| Revenue per Trip | Revenue chia số dòng Revenue Eligible |
| Negative Amount | Tổng `total_amount` âm, báo cáo riêng; không gọi là hoàn tiền vì TLC chưa xác nhận (TV05) |

Các quy tắc đi kèm:

- Dùng `total_amount` nguồn, không tự tính lại từ các thành phần. Phần lệch (28.848.843 dòng, 32,09%) được lưu thành cột `amount_residual` (TV08).
- Payment Type 3 (`No Charge`) và 4 (`Dispute`) loại khỏi Revenue, nhưng vẫn nằm trong Recorded Transaction Amount và trong số chuyến theo hình thức thanh toán của BQ03 (TV06).
- Revenue Eligible không xét quãng đường (TV07). Có 2.049.664 dòng có quãng đường ≤ 0 nhưng `total_amount > 0`; 1.705.185 dòng trong số đó thỏa các điều kiện doanh thu còn lại, tổng 58,58 triệu USD. Các dòng này được tính vào doanh thu nhưng không tính vào số chuyến hợp lệ, quãng đường và tốc độ.
- So sánh giữa các Vendor cần kèm cảnh báo: VendorID 1 (CMT) không cộng một số phụ phí vào `total_amount` (mục 3.2).

## **2.3 Quy tắc thời gian và địa lý**

Số chuyến và doanh thu tính theo **thời điểm và vùng đón**. Ví dụ: chuyến Queens → Manhattan tính cho Queens. Riêng **Drop-off Count** dùng **thời điểm và vùng trả**. Hai góc nhìn này không được cộng chung. Dashboard phải ghi rõ đang lọc theo thời điểm đón hay trả.

---

# **3 Dữ liệu nguồn và Data Profiling**

## **3.1 Các bảng nguồn**

| **Nguồn** | **Định dạng** | **Quy mô** | **Nội dung** | **Dùng làm** |
| :--- | :--- | :--- | :--- | :--- |
| Yellow Taxi 2024 | Parquet (12 file) | 41.169.720 dòng | Mỗi dòng là một chuyến taxi | Fact |
| Yellow Taxi 2025 | Parquet (12 file) | 48.722.602 dòng | Như trên | Fact |
| Taxi Zones Lookup | CSV | 265 dòng | Mã vùng, tên Zone, Borough | Dim Location |
| Taxi Zones Boundary | Shapefile | 263 hình | Ranh giới từng vùng | Bảng hình học, bản đồ |

Tổng cộng **89.892.322 chuyến** (tổng dung lượng 24 file Parquet là **1.452,4 MB**; nhỏ nhất `2024-01`: 47,6 MB / 2.964.624 dòng; lớn nhất: 74,2 MB / 4.591.845 dòng; `2025-12`: 70,3 MB / 4.305.006 dòng). Quan hệ giữa các nguồn:

- Chuyến đi nối với Lookup qua `PULocationID` (vùng đón) và `DOLocationID` (vùng trả). Không có mã vùng nào nằm ngoài Lookup (0 dòng).
- Lookup nối với Boundary qua `LocationID`. Shapefile có 263 hình, mỗi `LocationID` từ 1 đến 263 đúng một hình (23 hình gồm nhiều phần); Zone 264 và 265 không có hình. Không nối theo tên Zone vì tên bị trùng: `"Corona"` dùng cho `LocationID` 56 và 57, `"Governor's Island/Ellis Island/Liberty Island"` dùng cho 103, 104 và 105.
- Cột `cbd_congestion_fee` chỉ có trong các file năm 2025. Theo từ điển dữ liệu Yellow Taxi của TLC, đây là phí cho mỗi chuyến vào Congestion Relief Zone của MTA, áp dụng từ 05/01/2025. Khi gộp 24 file theo tên cột, các dòng năm 2024 nhận `NULL`; cờ `is_cbd_applicable` cho biết chuyến có thuộc thời gian áp dụng phí hay không (TV17).

## **3.2 Phát hiện chính và cách xử lý**

Cột Xử lý ghi mã quy tắc ở bảng truy vết mục 3.3.

| **Nhóm** | **Phát hiện** | **Số dòng** | **Xử lý** |
| :--- | :--- | :--- | :--- |
| Dữ liệu thiếu | 5 cột trống đồng loạt (`passenger_count`, `RatecodeID`, `store_and_fwd_flag`, `congestion_surcharge`, `Airport_fee`), trùng với chuyến Flex Fare | 15.703.126 (17,47%) | Giữ, không điền giá trị thay thế (TV13) |
| | Số khách bằng 0, trống hoặc lớn hơn 6 | 16.364.972 (18,2%) | Nhóm Unknown (TV12) |
| Mã nguồn | RatecodeID 99 ("Null/unknown" theo từ điển TLC) | 1.271.371 | Thành viên thường của Dim Rate Code (TV14) |
| | Payment Type 5 (Unknown) | 7 | Thành viên thường của Dim Payment Type (TV14) |
| Tiền | `total_amount` không bằng tổng các khoản thành phần | 28.848.843 (32,09%) | Giữ số gốc, lưu residual (TV08) |
| | Cước (`fare_amount`) âm | 3.579.644 (3,98%) | Gắn cờ, không đổi dấu (TV05) |
| Quãng đường, thời gian | Quãng đường ≤ 0 | 2.179.263 (2,42%) | Không thuộc tập Valid (TV07) |
| | Quãng đường ≤ 0 nhưng `total_amount > 0` | 2.049.664 | Vẫn tính doanh thu (TV07) |
| | Quãng đường trên 100 dặm | 4.483 | Nhóm Outlier (TV09) |
| | Tốc độ trên 80 mph | 26.945 | Loại khỏi KPI tốc độ (TV10) |
| | Giờ trả trước giờ đón | 3.810 | Không tính thời lượng, tốc độ (TV10) |
| | Giờ đón ngoài 2024–2025 | 59 | Không vào Fact (TV03) |
| Trùng lặp | Trùng 7 cột (Vendor, giờ đón, giờ trả, vùng đón, vùng trả, `fare_amount`, `total_amount`) nhưng khác cột khác | 22 dòng (11 cặp)\*\* | Giữ, gắn cờ (TV02) |
| | Trùng toàn bộ mọi cột | 5 | Giữ một dòng (TV01) |
| Vùng địa lý | Zone 264, 265 không có hình trên bản đồ | 249.244 lượt đón, 694.524 lượt trả\* | Báo cáo riêng là "ngoài bản đồ" (TV15) |

*\*Ghi chú đối soát:* `694.524` là số lượt trả ở zone 264/265 trong dữ liệu nguồn; trong Fact còn `694.519`. Số dùng cho KPI (BQ12) là **675.745**, vì tập `Drop-off Eligible` chỉ tính chuyến có giờ trả sau giờ đón (mục 4.6).

*\*\*Ghi chú TV02:* trước khi loại TV01 có 16 cặp trùng 7 cột, trong đó 5 cặp trùng toàn bộ (thuộc TV01) và 11 cặp chỉ trùng 7 cột. Cờ `is_suspected_duplicate` gắn cho cả hai dòng của 11 cặp này, nên Fact có 22 dòng mang cờ.

Ghi chú bổ sung:

- Tổng hợp các lỗi quãng đường và tiền: **5.468.851 dòng (6,08%)**. Các nhóm lỗi chồng lấp nhau nên không cộng các dòng trong bảng để ra số dòng lỗi.
- Phần lệch của `total_amount` có hai nguồn chính. Trong 15.498.060 dòng lệch không phải Flex, phần lớn là `VendorID = 1` (CMT) với `total_amount` nhỏ hơn tổng thành phần đúng bằng phụ phí congestion, CBD hoặc airport đã ghi ở cột riêng (chênh từ −1,75 đến −5,00 USD). Trong 13.350.783 dòng lệch là Flex, `congestion_surcharge` trống nhưng `total_amount` vẫn gồm 2,50 USD (chênh +2,50 USD).
- Quãng đường trung bình thô tăng từ 4,98 lên 6,84 dặm, nhưng khi bỏ chuyến trên 100 dặm chỉ tăng từ 3,36 lên 3,40. Mức tăng do vài giá trị cực lớn, không phải khách đi xa hơn.
- Tỷ lệ Flex tăng từ 9,94% (2024) lên 23,83% (2025), nên năm 2025 thiếu số khách và phụ phí nhiều hơn. So sánh hai năm phải kèm độ phủ dữ liệu (TV18).

## **3.3 Ảnh hưởng đến thiết kế (Bảng truy vết TV01–TV18) và hai cấp độ Missing Value**

Staging giữ nguyên toàn bộ dữ liệu gốc. DDS giữ mọi dòng có giờ đón trong 2024–2025 sau khi loại dòng trùng hoàn toàn; dòng lỗi được gắn cờ và mỗi KPI chỉ dùng tập dòng đủ điều kiện (mục 4.6). Cách này thay cho đề xuất cũ là loại 5,47 triệu dòng, để không mất dữ liệu và vẫn đối soát được.

| **Mã** | **Phát hiện** | **BQ** | **Quyết định thiết kế** | **Bước** | **Mục** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| TV01 | Trùng toàn bộ mọi cột: 5 dòng | BQ01, BQ06, BQ07 | Giữ dòng có `(source_file_id, source_row_number)` nhỏ nhất; các dòng còn lại không vào Fact và được ghi vào `duplicate_log` | Grain | 4.2, 4.4 |
| TV02 | Trùng 7 cột nhưng khác các cột còn lại: 11 cặp, 22 dòng | BQ01, BQ14 | Giữ tất cả, gắn cờ `is_suspected_duplicate`, vì hai chuyến khác nhau vẫn có thể trùng 7 cột này | Grain, Facts | 4.4, 4.5 |
| TV03 | Giờ đón ngoài 2024–2025: 59 dòng | BQ01, BQ11 | Không thuộc grain nên không vào Fact; vẫn giữ ở Staging để đối soát | Grain | 4.2 |
| TV04 | Lỗi quãng đường hoặc tiền: 5.468.851 dòng (6,08%), các lỗi chồng lấp | Tất cả | Giữ trong Fact và gắn cờ, không xóa; mỗi KPI chỉ dùng tập dòng của nó | Grain, Measures | 4.2, 4.6 |
| TV05 | Fare âm: 3.579.644 dòng; có `total_amount` âm | BQ02, BQ07, BQ09, BQ10 | Revenue chỉ tính khi `0 < total_amount ≤ 1.000` và `0 ≤ fare_amount ≤ 1.000` USD; tổng tiền âm báo cáo riêng là Negative Amount | Measures | 2.2, 4.6 |
| TV06 | Payment Type 3 (No Charge) và 4 (Dispute) | BQ02, BQ07, BQ09 | Loại khỏi Revenue; giữ trong Recorded Amount và trong số chuyến theo hình thức thanh toán (BQ03) | Measures | 2.2, 4.6 |
| TV07 | Quãng đường ≤ 0: 2.179.263 dòng (2.049.664 có `total_amount > 0`) | BQ02, BQ06, BQ07 | Không thuộc Valid nhưng vẫn tính Revenue: Revenue Eligible không xét quãng đường | Measures | 2.2, 4.6 |
| TV08 | `total_amount` lệch tổng thành phần: 28.848.843 dòng (32,09%) | BQ10 | Dùng `total_amount` gốc; lưu `known_component_sum` và `amount_residual`; phân rã doanh thu ghi kèm tỷ trọng residual của từng kỳ | Facts, Measures | 2.2, 6.2, 6.9 |
| TV09 | Quãng đường trên 100 dặm: 4.483 dòng | BQ05 | Valid yêu cầu `0 < d ≤ 100` dặm; Trip Profile có nhóm Outlier cho `d > 100` | Dimensions, Measures | 4.6, 5.7 |
| TV10 | Tốc độ > 80 mph: 26.945 dòng; giờ trả trước giờ đón: 3.810 dòng | BQ08 | Speed Eligible: thuộc Valid, `D ≥ 60` giây, `d ≥ 0,1` dặm, `v ≤ 80` mph | Measures | 4.6, 6.6 |
| TV11 | Tip tiền mặt không ghi nhận; có fare âm hoặc bằng 0 | BQ08 | Tip Eligible: `payment_type = 1`, `fare_amount ≥ 3` USD, `tip_amount ≥ 0` | Measures | 4.6, 6.6 |
| TV12 | Số khách = 0, trống hoặc > 6: 16.364.972 dòng | BQ01, BQ05 | Passenger Eligible yêu cầu 1–6 khách; nhóm 5+ là Large Group (5–6); > 6 xếp Unknown | Dimensions, Measures | 4.6, 5.7 |
| TV13 | 5 cột trống đồng loạt ở chuyến Flex: 15.703.126 dòng | BQ03, BQ05, BQ08 | Không điền giá trị thay thế; `NULL` nối vào khóa 0 Missing | Dimensions | 4.3, 5.6, 5.8 |
| TV14 | Mã nguồn mang nghĩa unknown: RatecodeID 99, Payment Type 5, LocationID 264 | BQ03, BQ05, BQ08 | Là thành viên thường, có khóa riêng, không dùng khóa 0; Payment Type 0 (Flex) cũng là giá trị hợp lệ | Dimensions | 5.4, 5.6, 5.8 |
| TV15 | Zone 264, 265 không có hình; tên zone bị trùng | BQ12 | `has_geometry = 0` và báo cáo riêng "ngoài bản đồ"; luôn nối theo `LocationID` | Dimensions | 4.6, 5.4, 5.5 |
| TV16 | Các lỗi chồng lấp, một dòng vi phạm nhiều quy tắc | BQ14 | Mỗi quy tắc là một cờ riêng; `quality_issue_count` là số quy tắc vi phạm | Facts | 4.5, 6.2 |
| TV17 | `cbd_congestion_fee` chỉ có từ năm 2025 | BQ10, BQ11 | Trước 05/01/2025 nhận `NULL`, kèm `is_cbd_applicable`; `known_component_sum` tính khoản trống = 0; YoY tách riêng khoản CBD | Facts, Measures | 3.1, 6.2, 6.8 |
| TV18 | Tỷ lệ Flex tăng từ 9,94% lên 23,83% | BQ11 | So sánh hai năm phải kèm độ phủ số khách và độ phủ doanh thu | Measures | 6.5, 6.8 |

Ngưỡng và quy tắc trong bảng là phiên bản 1 (`rule_version = 1`, khai báo tại `taxi_dbt/dbt_project.yml`). Khi quy tắc đổi, mã TV giữ nguyên và phiên bản tăng lên.

**Phân biệt Missing Value ở 2 cấp độ đối với `cbd_congestion_fee`:**

- **Schema-level missing** (các file năm 2024): Cột không tồn tại trong file Parquet nguồn, ETL chủ động chèn `CAST(NULL AS DOUBLE)` để ghép chung schema 20 cột — *đây không phải lỗi dữ liệu*. Danh sách cột gốc của từng file được lưu ở cấp file trong `audit.source_manifest.column_list` (chỉ 24 dòng, thay vì lặp ở cấp dòng trên ~90 triệu bản ghi).
- **Row-level missing** (các file năm 2025): Cột đã tồn tại trong file nhưng bản ghi thiếu giá trị — *đây là thiếu dữ liệu thật sự*, ảnh hưởng tới `is_fee_component_missing` và `is_total_inconsistent`. Trong khi đó, cờ `is_cbd_applicable` lưu ở cấp dòng trong `dds.fact_taxi_trip` vì ngay trong cùng file `2025-01`, các chuyến ngày `01–04/01` có `is_cbd_applicable = 0`, còn từ `05/01` có giá trị `1`.

---

# **4 Quy trình nghiệp vụ và Grain**

## **4.1 Quy trình mô hình hóa chiều 4 bước và lựa chọn loại Fact Table**

Theo phương pháp mô hình hóa chiều (Dimensional Modelling) của Kimball, nhóm thực hiện đúng **4 bước**:

1. **Bước 1 — Chọn mục tiêu / quy trình nghiệp vụ:** Quy trình **Taxi Trip Transaction** — mỗi bản ghi mô tả một chuyến taxi hoàn chỉnh từ lúc đón đến lúc trả, kèm số khách, quãng đường, cước, phụ phí, tip và hình thức thanh toán. Cả 14 câu hỏi `BQ01–BQ14` đều xoay quanh quy trình này.
2. **Bước 2 — Xác định mức độ chi tiết (Grain):** Một dòng trong bảng Fact tương ứng chính xác một chuyến taxi (mục 4.2).
3. **Bước 3 — Xác định chiều (Dimensions) và thuộc tính:** 7 bảng chiều (Date, Time, Location, Vendor, Rate Code, Payment Type, Trip Profile) cùng bảng hình học hỗ trợ `dim_location_geometry` (Chương 5).
4. **Bước 4 — Xác định Fact và Measures:** Xác định các khóa ngoại, cột đếm 0/1, cờ chất lượng, số đo gốc, số đo tính toán (mục 6.2) và phân loại additive/non-additive (mục 6.3).

**So sánh 3 loại bảng dữ kiện (Fact Table):**

| **Loại Fact Table** | **Đặc điểm** | **Phù hợp với đồ án?** |
| :--- | :--- | :--- |
| **Transactional Fact** *(đã chọn)* | Lưu từng giao dịch/sự kiện nghiệp vụ ở mức chi tiết nhất (`fact_taxi_trip`) | **Phù hợp nhất**: cho phép linh hoạt tổng hợp theo mọi chiều, giữ đầy đủ cờ lỗi và tính mọi tập KPI |
| Periodic Snapshot Fact | Chụp ảnh số liệu tổng hợp theo chu kỳ cố định (ngày/tháng) | Không thay thế được grain gốc ở tầng DDS (chỉ dùng ở tầng tổng hợp `olap.cube_taxi_trip`) |
| Accumulating Snapshot Fact | Theo dõi một vòng đời có nhiều mốc thời gian được cập nhật dần (ví dụ đặt → đóng gói → giao) | Không phù hợp vì nguồn TLC không có nhật ký cập nhật từng trạng thái chuyến đi |

## **4.2 Grain của Fact Taxi Trip**

**Grain:** Một dòng là **một chuyến taxi** trong file nguồn có giờ đón từ `01/01/2024` đến `31/12/2025` (TV03), sau khi loại các dòng trùng hoàn toàn (TV01). Đây là *transactional fact*. Dòng dữ liệu là bản ghi chuyến đi do thiết bị gửi về nên có thể gồm chuyến hủy hoặc lỗi; các chuyến này được gắn cờ (mục 4.5), không bị xóa (TV04).

**Lý do chỉ dùng một Fact:** Mỗi dòng nguồn đã chứa đủ thời gian, vùng đón/trả, số khách, quãng đường, biểu giá và tiền ở cùng một grain. Nguồn không có dữ liệu riêng cho từng hành khách hay từng lần thanh toán. Nếu tách thành nhiều Fact cùng grain sẽ gây trùng dữ liệu và khó đối soát. Hai sự kiện đón và trả được biểu diễn bằng hai vai trò (*role-playing dimensions*) của Date, Time và Location trong cùng một dòng Fact.

## **4.3 Grain của các dimension**

| **Dimension** | **Mỗi dòng là** | **Số dòng** |
| :--- | :--- | :--- |
| `dim_date` | Một ngày | **733**: 731 ngày của 2024–2025, ngày `01/01/2026` và khóa `0` |
| `dim_time` | Một phút trong ngày | **1.441**: 1.440 phút và khóa `0` |
| `dim_location` | Một Taxi Zone | **266**: 265 zone và khóa `0` |
| `dim_vendor` | Một mã Vendor | **5**: 4 mã và khóa `0` |
| `dim_rate_code` | Một mã biểu giá | **8**: mã 1–6, mã 99 và khóa `0` |
| `dim_payment_type` | Một hình thức thanh toán | **8**: mã 0–6 và khóa `0` |
| `dim_trip_profile` | Một tổ hợp nhóm khách, nhóm quãng đường, cờ lưu-gửi | **73**: 72 tổ hợp (`4 × 6 × 3`) và khóa `0` |

Khóa `0` là thành viên **Missing**, dùng chung cho mọi dimension khi giá trị nguồn là `NULL` hoặc không tra được (TV13). `dim_date` có thêm ngày `01/01/2026` vì chuyến đón cuối ngày `31/12/2025` có thể trả sau nửa đêm.

## **4.4 Định danh và khử trùng**

Nguồn không có mã chuyến. Nhóm dùng các cột sau để định danh và truy vết:

| **Cột** | **Vai trò** |
| :--- | :--- |
| `trip_key` | Khóa thay thế của Fact, sinh bằng `md5(source_file_id \|\| ':' \|\| source_row_number)` |
| `source_file_id` | Mã file nguồn dạng số nguyên `YYYYMM` (ví dụ `202401`) |
| `source_row_number` | Số thứ tự dòng trong file; cùng `source_file_id` định vị chính xác dòng nguồn |
| `record_hash` | Giá trị MD5 nối 20 cột nguồn (thay `NULL` bằng `<N>`) để phát hiện trùng |
| `source_batch_id` | Mã đợt nạp dữ liệu (`LOAD_yyyymmdd_hhmmss`) |

Quy tắc xử lý trùng:

- **Trùng toàn bộ nội dung (TV01 — 5 dòng):** Giữ dòng có `(source_file_id, source_row_number)` nhỏ nhất; các dòng còn lại không vào Fact và được ghi vào `audit.duplicate_log`.
- **Trùng 7 cột nhưng khác các cột khác (TV02 — 11 cặp, 22 dòng):** Gồm `VendorID`, giờ đón, giờ trả, vùng đón, vùng trả, `fare_amount`, `total_amount`. Giữ tất cả và gắn cờ `is_suspected_duplicate`.

## **4.5 Cờ chất lượng**

Mỗi quy tắc kiểm tra là một cờ riêng trong Fact (TV16). `quality_issue_count` chỉ đếm các cờ loại **Lỗi** đang bằng `1`. Cờ nhận `NULL` khi không đủ dữ liệu để đánh giá.

| **Cờ** | **Loại** | **Bằng 1 khi** | **NULL khi** | **Mã** |
| :--- | :--- | :--- | :--- | :--- |
| `is_flex_fare` | Mô tả | `payment_type = 0` | Không | TV13 |
| `is_cbd_applicable` | Mô tả | Giờ đón từ `05/01/2025` | Không | TV17 |
| `is_pickup_mappable` | Mô tả | Vùng đón có hình (`LocationID 1–263`) | Thiếu mã vùng | TV15 |
| `is_dropoff_mappable` | Mô tả | Vùng trả có hình (`LocationID 1–263`) | Thiếu mã vùng | TV15 |
| `is_negative_fare` | Lỗi | `fare_amount < 0` | `fare_amount` trống | TV05 |
| `is_negative_total` | Lỗi | `total_amount < 0` | `total_amount` trống | TV05 |
| `is_invalid_duration` | Lỗi | Thời lượng `≤ 0` hoặc `> 86.400` giây | Thiếu giờ đón/trả | TV10 |
| `is_distance_outlier` | Lỗi | `trip_distance > 100` dặm | `trip_distance` trống | TV09 |
| `is_speed_outlier` | Lỗi | Tốc độ `> 80` mph | Không tính được tốc độ | TV10 |
| `is_passenger_unknown` | Lỗi | `passenger_count` trống, `≤ 0` hoặc `> 6` | Không | TV12 |
| `is_total_inconsistent` | Lỗi | `\|amount_residual\| > 0,01` USD | Có khoản thành phần trống | TV08 |
| `is_fee_component_missing` | Lỗi | Có ít nhất một phụ phí trống (không xét CBD khi `is_cbd_applicable = 0`) | Không | TV13 |
| `is_suspected_duplicate` | Lỗi | Trùng 7 cột với dòng khác nhưng không trùng toàn bộ | Không | TV02 |

## **4.6 Các tập dòng dùng để tính KPI**

Mỗi KPI dùng một tập dòng riêng, đánh dấu bằng cột đếm `0/1` trong Fact (mục 6.2):

```text
Recorded (mọi dòng trong Fact)
├── Valid: thời gian, quãng đường, tiền đều hợp lý
│   ├── Passenger Eligible: số hành khách
│   ├── Speed Eligible: tốc độ
│   └── Tip Eligible: tip %
├── Revenue Eligible: doanh thu (không phụ thuộc Valid)
└── Pickup / Drop-off Eligible: lượt đón, lượt trả
    └── Spatial Eligible: bản đồ
```

| **Tập** | **Dùng cho KPI** | **Điều kiện** | **Mã** |
| :--- | :--- | :--- | :--- |
| Recorded | Số chuyến ghi nhận, tổng tiền ghi nhận | Mọi dòng trong Fact | TV04 |
| Valid | Số chuyến hợp lệ, quãng đường, thời lượng, tuyến | `0 < thời lượng ≤ 86.400` giây; `0 < quãng đường ≤ 100` dặm; `fare_amount ≥ 0`; `total_amount > 0` | TV04, TV09 |
| Revenue Eligible | Doanh thu, doanh thu mỗi chuyến | `0 < total_amount ≤ 1.000` USD; `0 ≤ fare_amount ≤ 1.000` USD; `payment_type` khác 3 và 4; không xét quãng đường | TV05, TV06, TV07 |
| Passenger Eligible | Số hành khách | Valid; `passenger_count` từ 1 đến 6 | TV12 |
| Speed Eligible | Tốc độ trung bình | Valid; thời lượng `≥ 60` giây; quãng đường `≥ 0,1` dặm; tốc độ `≤ 80` mph | TV10 |
| Tip Eligible | Tip trung bình (%) | Valid; `payment_type = 1`; `fare_amount ≥ 3` USD; `tip_amount ≥ 0` | TV11 |
| Pickup Eligible | Số lượt đón | Recorded | TV04 |
| Drop-off Eligible | Số lượt trả | Recorded; giờ trả sau giờ đón | TV10 |
| Spatial Eligible | Bản đồ | Pickup (hoặc Drop-off) Eligible và vùng tương ứng có hình | TV15 |

---

# **5 Dimensions, Hierarchies và Chiến lược SCD**

Mô hình có **7 dimension**. `dim_date`, `dim_time` và `dim_location` đóng hai vai trò (đón và trả) trong Fact.

## **5.1 Danh sách dimension và hierarchy**

| **Dimension** | **Mỗi dòng là** | **Surrogate Key** | **Business (Natural) Key** | **SCD** | **Chiến lược nạp dbt** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dim_date` | Một ngày | `date_key` | `full_date` | **Type 0** | `table` (dựng lại mỗi lần) |
| `dim_time` | Một phút trong ngày | `time_key` | `minute_of_day` | **Type 0** | `table` (dựng lại mỗi lần) |
| `dim_location` | Một Taxi Zone | `location_key` | `location_id` | **Type 1** | `incremental` (`unique_key='location_key'`) |
| `dim_vendor` | Một mã Vendor | `vendor_key` | `vendor_id` | **Type 1** | `dbt seed` (CSV khóa cố định) |
| `dim_rate_code` | Một mã biểu giá | `rate_code_key` | `rate_code_id` | **Type 1** | `dbt seed` (CSV khóa cố định) |
| `dim_payment_type` | Một hình thức thanh toán | `payment_type_key` | `payment_type_id` | **Type 1** | `dbt seed` (CSV khóa cố định) |
| `dim_trip_profile` | Một tổ hợp 3 thuộc tính | `trip_profile_key` | Tổ hợp 3 thuộc tính | **Type 0** | `table` (dựng lại mỗi lần) |

| **Dimension** | **Hierarchy** | **Thuộc tính độc lập** |
| :--- | :--- | :--- |
| Date | Năm → Quý → Tháng → Ngày | Thứ trong tuần, `is_weekend`, `is_holiday`, `holiday_name` |
| Time | Khung giờ → Giờ → Phút | Không có |
| Location | Nhóm vùng (`location_group`) → Borough → Zone | `service_zone`, `is_airport`, `has_geometry` |
| Rate Code | Nhóm biểu giá → Mã biểu giá | Không có |
| Payment Type | Nhóm thanh toán → Hình thức thanh toán | Không có |
| Vendor, Trip Profile | Không có thứ bậc | Các thuộc tính dùng để lọc và so sánh |

Ví dụ *drill-down*: `2025 → Q2 → 2025-05 → 2025-05-14`; *roll-up* đi ngược lại. Nhãn `year_month` và `year_quarter` giúp không gộp nhầm tháng 5/2024 với tháng 5/2025.

## **5.2 Dim Date**

Thuộc tính: `date_key` (`YYYYMMDD`), `full_date`, `day_of_month`, `day_of_week_number` (ISO 1–7), `day_of_week_name`, `month_number`, `month_name`, `quarter_number`, `calendar_year`, `year_month`, `year_quarter`, `is_weekend`, `is_holiday`, `holiday_name`.

Phạm vi: 731 ngày (`01/01/2024–31/12/2025`), cộng ngày `01/01/2026` cho chuyến đón cuối năm trả sau nửa đêm, cộng khóa `0` (Missing). `is_holiday` theo lịch nghỉ lễ liên bang Mỹ (11 ngày mỗi năm, cộng `New Year's Day` 2026). Ngày giữ theo giờ địa phương New York như nguồn.

## **5.3 Dim Time**

Thuộc tính: `time_key` (`minute_of_day + 1`; khóa `0` là Missing), `minute_of_day` (`0–1439`), `full_time`, `hour_number`, `minute_number`, `time_period`. Cộng 1 vào khóa để phút `00:00` không trùng với khóa `0`.

| **Khung giờ (`time_period`)** | **Thời gian** |
| :--- | :--- |
| Early Morning | 00:00–05:59 |
| Morning | 06:00–11:59 |
| Afternoon | 12:00–16:59 |
| Evening | 17:00–20:59 |
| Night | 21:00–23:59 |

## **5.4 Dim Location**

Thuộc tính: `location_key`, `location_id`, `zone_name`, `borough_name`, `service_zone`, `location_group`, `is_airport`, `has_geometry`, `dw_updated_at`.

| **LocationID** | **Borough nguồn** | **location_group** | **Ghi chú** |
| :--- | :--- | :--- | :--- |
| Thuộc 5 borough | Manhattan, Brooklyn, Queens, Bronx, Staten Island | NYC | `132` (JFK) và `138` (LaGuardia) có `is_airport = 1` |
| 1 | EWR | EWR | Newark Airport, `is_airport = 1` |
| 264 | Unknown | Unknown | Mã unknown của nguồn, không có hình (TV14, TV15) |
| 265 | N/A | Outside NYC | Ngoài NYC, không có hình (TV15) |
| `NULL` hoặc ngoài Lookup | Không có | Missing | Khóa `0` (TV13) |

Khi đọc CSV (`taxi_zone_csv.py`), phải tắt `keep_default_na=False` để chuỗi `"N/A"` ở Zone 265 không bị pandas chuyển nhầm thành `NULL`.

## **5.5 Bảng hình học `dim_location_geometry`**

Thuộc tính: `location_key` (PK, đồng thời FK 1:0..1 → `dim_location`), `geometry` (WKT), `geometry_type`, `centroid_lat`, `centroid_lon`. Lưu 263 dòng có hình học (tách khỏi Fact để không lặp hình học trên gần 90 triệu dòng).

Hệ tọa độ nguồn là `EPSG:2263` (NAD83 / New York Long Island, feet). Block `taxi_zone_shape.py` gọi `make_valid()`, tính **centroid trên hệ chiếu phẳng `EPSG:2263` trước** để không méo tâm hình, sau đó mới đổi cả centroid và polygon sang **`EPSG:4326` (kinh/vĩ độ)** phục vụ bản đồ Power BI.

## **5.6 Dim Vendor, Rate Code, Payment Type**

Ba bảng danh mục mã cố định nạp bằng `dbt seed` (`taxi_dbt/seeds/`):

- **Vendor (`dim_vendor`):** `1` = Creative Mobile Technologies (`CMT`); `2` = Curb Mobility (`VTS`); `6` = Myle Technologies; `7` = Helix (`is_assignment_vendor = 1` cho mã 1 và 2).
- **Rate Code (`dim_rate_code`):** `1` Standard Rate (`Standard`), `2` JFK (`Airport`), `3` Newark (`Airport`), `4` Nassau or Westchester (`Regional`), `5` Negotiated Fare (`Negotiated`), `6` Group Ride (`Group Ride`), `99` Null/Unknown (`Unknown`), `NULL` → khóa `0` Missing.
- **Payment Type (`dim_payment_type`):** `0` Flex Fare (`Flex`), `1` Credit Card (`Card / Cash`), `2` Cash (`Card / Cash`), `3` No Charge (`Other`), `4` Dispute (`Other`), `5` Unknown (`Unknown`), `6` Voided Trip (`Other`), `NULL` → khóa `0` Missing.

## **5.7 Dim Trip Profile**

Là *junk dimension* gom 3 thuộc tính nhỏ thành 1 bảng để Fact không phải thêm 3 cột khóa. Gồm `4 × 6 × 3 = 72` tổ hợp + khóa `0` (Missing) = **73 dòng**. Khóa tính theo công thức cố định `(p_idx * 18 + d_idx * 3 + s_idx + 1)` trong `dim_trip_profile.sql`, không dùng `ROW_NUMBER()`.

| **Thuộc tính** | **Giá trị** | **Điều kiện** |
| :--- | :--- | :--- |
| `passenger_group` | Solo / Small Group / Large Group / Unknown | `1` / `2–4` / `5–6` / `NULL`, `≤ 0` hoặc `> 6` (TV12) |
| `distance_band` | Short / Medium / Long / Very Long / Outlier / Invalid | `0<d<2` / `2≤d<5` / `5≤d<10` / `10≤d≤100` / `d>100` / `d≤0` hoặc trống (TV09) |
| `store_and_fwd_flag` | `N` / `Y` / `Unknown` | Theo nguồn |

## **5.8 Quản lý khóa (Natural Key vs Surrogate Key) và Chiến lược SCD**

### **Khóa tự nhiên (Natural Key) và Khóa thay thế (Surrogate Key)**

- **Natural Key (khóa tự nhiên):** Là định danh gốc từ hệ thống nguồn TLC (`VendorID`, `RatecodeID`, `payment_type`, `LocationID`, `full_date`, `minute_of_day`).
- **Surrogate Key (khóa thay thế):** Là khóa chính số nguyên do kho dữ liệu quản lý (ổn định, độc lập nguồn). Mọi dimension tuân theo quy ước chung:
  - **Khóa `0` = Missing** cho giá trị `NULL` hoặc không tra được (TV13).
  - **Mã nguồn có nghĩa unknown** (`RatecodeID 99`, `Payment Type 5`, `LocationID 264`) là thành viên thường có khóa riêng (TV14).
  - **Không dùng `ROW_NUMBER()`** để tránh lệch khóa khi chạy lại. Ví dụ `dim_payment_type`: khóa `0` = `NULL` (`Missing`), khóa `1` = mã `0` (`Flex Fare`), khóa `2` = mã `1` (`Credit Card`), ..., khóa `7` = mã `6` (`Voided Trip`). Tương tự `dim_rate_code` (khóa `1–6`, `7` cho mã `99`), `dim_vendor` (khóa `1, 2, 3, 4` cho mã `1, 2, 6, 7`), `dim_location` (khóa = `LocationID` `1–265`).

### **Chiến lược SCD (Slowly Changing Dimension)**

| **Loại SCD** | **Cơ chế xử lý** | **Ưu / Nhược điểm** | **Áp dụng trong đồ án** |
| :--- | :--- | :--- | :--- |
| **Type 0** (Cố định) | Không thay đổi theo thời gian | Đơn giản, ổn định tuyệt đối | `dim_date`, `dim_time`, `dim_trip_profile` (3 bảng tĩnh khóa cố định) |
| **Type 1** (Ghi đè / Overwrite) | Cập nhật giá trị mô tả mới, giữ nguyên Surrogate Key | Dễ triển khai, không phình bảng; mất lịch sử tên cũ | `dim_location`, `dim_location_geometry` (`incremental` upsert theo `location_key`); `dim_vendor`, `dim_rate_code`, `dim_payment_type` (sửa tên trong seed, giữ nguyên khóa) |
| **Type 2** (Thêm dòng mới) | Đóng dòng cũ, thêm dòng mới có khóa thay thế mới | Bảo toàn lịch sử đầy đủ; tăng kích thước và cần quản lý hiệu lực | **Không áp dụng**: dữ liệu TLC công bố không có lịch sử thay đổi thuộc tính vùng/nhà cung cấp |
| **Type 3** (Thêm cột trước/sau) | Lưu giá trị cũ và mới trên cùng 1 dòng | Gọn nhưng chỉ giữ được số ít phiên bản | **Không áp dụng**: không có nhu cầu so sánh thuộc tính cũ/mới của danh mục |

---

# **6 Thiết kế kho dữ liệu (Star Schema & KPI)**

## **6.1 Lược đồ Star Schema và lý do lựa chọn**

Mô hình gồm **1 Fact** (`fact_taxi_trip`), **7 dimension** và **1 bảng hình học hỗ trợ** (`dim_location_geometry`). Borough và Service Zone nằm phi chuẩn ngay trong `dim_location`, không tách thành bảng con (*subdimension*), nên đây là **Star Schema**.

```mermaid
erDiagram
    fact_taxi_trip }o--|| dim_date : "pickup_date_key / dropoff_date_key"
    fact_taxi_trip }o--|| dim_time : "pickup_time_key / dropoff_time_key"
    fact_taxi_trip }o--|| dim_location : "pickup_location_key / dropoff_location_key"
    fact_taxi_trip }o--|| dim_vendor : "vendor_key"
    fact_taxi_trip }o--|| dim_rate_code : "rate_code_key"
    fact_taxi_trip }o--|| dim_payment_type : "payment_type_key"
    fact_taxi_trip }o--|| dim_trip_profile : "trip_profile_key"
    dim_location ||--o| dim_location_geometry : "location_key (1:0..1)"
```

**Lý do chọn Star Schema so với Snowflake / Galaxy:**

- **So với Snowflake Schema:** Snowflake tách `borough` và `service_zone` ra bảng con để giảm dư thừa, nhưng `dim_location` chỉ có 266 dòng (rất nhỏ). Tách bảng làm tăng số phép `JOIN` khi truy vấn mà không tiết kiệm đáng kể dung lượng. Riêng `dim_location_geometry` được tách `1:0..1` vì cột WKT nặng (nhiều KB/dòng) và chỉ dùng cho bản đồ.
- **So với Galaxy Schema (Fact Constellation):** Galaxy phù hợp khi có nhiều quy trình nghiệp vụ với nhiều bảng Fact chia sẻ dimension chung. Đồ án chỉ có 1 quy trình `Taxi Trip Transaction` ở 1 grain duy nhất (mục 4.2) nên không cần thêm bảng Fact thứ hai.

## **6.2 Fact Taxi Trip**

Bảng `dds.fact_taxi_trip` có đúng **59 cột** (xác nhận từ `taxi_dbt/models/dds/fact_taxi_trip.sql`):

| **Nhóm (số cột)** | **Danh sách cột** |
| :--- | :--- |
| Khóa (**11**) | `trip_key` (PK); `pickup_date_key`, `dropoff_date_key`; `pickup_time_key`, `dropoff_time_key`; `pickup_location_key`, `dropoff_location_key`; `vendor_key`; `rate_code_key`; `payment_type_key`; `trip_profile_key` |
| Thời điểm gốc (**2**) | `pickup_ts`, `dropoff_ts` |
| Truy vết (**7**) | `source_file_id`, `source_row_number`, `record_hash`, `source_batch_id`, `rule_version`, `dw_created_at`, `dw_updated_at` |
| Vận tải (**4**) | `trip_distance`, `passenger_count`, `trip_duration_seconds`, `trip_speed_mph` |
| Tiền (**13**) | `fare_amount`, `extra_amount`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`, `congestion_surcharge`, `airport_fee`, `cbd_congestion_fee`, `total_amount`, `known_component_sum`, `amount_residual`, `tip_percentage` |
| Cột đếm 0/1 (**8**) | `recorded_trip_count`, `valid_trip_count`, `revenue_eligible_count`, `passenger_eligible_count`, `speed_eligible_count`, `tip_eligible_count`, `pickup_eligible_count`, `dropoff_eligible_count` |
| Cờ chất lượng (**14**) | 4 cờ mô tả + 9 cờ lỗi + `quality_issue_count` (định nghĩa tại mục 4.5) |

## **6.3 Phân loại measure**

| **Loại measure** | **Cột trong Fact / KPI** | **Cách sử dụng** |
| :--- | :--- | :--- |
| **Additive** (cộng được theo mọi chiều) | 8 cột đếm chuyến, `passenger_count`, `trip_distance`, `trip_duration_seconds`, các khoản tiền (`DECIMAL(18,2)`), `known_component_sum`, `amount_residual` | `SUM` được theo mọi chiều trên tập dòng đủ điều kiện |
| **Semi-additive** (chỉ cộng một số chiều) | *Không có* | Mô hình ghi giao dịch chuyến đi, không ghi số dư hay tồn kho cuối kỳ |
| **Non-additive** (không được cộng) | `trip_speed_mph`, `tip_percentage` | Tính trung bình theo chuyến trên tập đủ điều kiện hoặc tính từ `SUM(tử) / SUM(mẫu)` |
| **Calculated measure** (tính dẫn xuất) | `trip_duration_seconds`, `trip_speed_mph`, `tip_percentage`, `known_component_sum`, `amount_residual`, `Revenue per Trip`, `MoM %`, `YoY %`, `E_volume`, `E_amount` | Dẫn xuất tại `clean_stage` (cấp dòng) hoặc SQL/DAX (cấp tổng hợp) |

## **6.4 Truy vết yêu cầu: câu hỏi → dimension → thao tác OLAP**

| **BQ** | **Dimension dùng** | **Thao tác OLAP** |
| :--- | :--- | :--- |
| BQ01 | Date | Roll-up, drill-down Năm → Quý → Tháng → Ngày |
| BQ02 | Location, Vendor, Date, Time | Dice Borough × Vendor × thời gian; slice Vendor 1 và 2; drill-down Borough → Zone và Khung giờ → Giờ |
| BQ03 | Payment Type, Location, Date | Pivot hình thức thanh toán × tháng theo Borough; roll-up Hình thức → Nhóm thanh toán |
| BQ04 | Time, Date | Pivot Giờ × Thứ (heatmap); drill-down Khung giờ → Giờ; roll-up Ngày → Tháng |
| BQ05 | Trip Profile, Rate Code | Dice nhóm khách × biểu giá × nhóm quãng đường |
| BQ06 | Location (đón, trả) | Dice theo cặp zone, lấy Top N; drill-down Borough → Zone |
| BQ07 | Location | Roll-up Zone → Borough → Nhóm vùng |
| BQ08 | Rate Code | Slice theo mã biểu giá; roll-up lên Nhóm biểu giá |
| BQ09 | Date, Vendor, Location, Rate Code | Slice tháng 5 và tháng 6; drill-down theo Vendor, Zone, mã biểu giá |
| BQ10 | Date, Rate Code, các khoản tiền | So sánh hai kỳ; drill-down theo thành phần tiền và mã biểu giá |
| BQ11 | Date | So sánh với kỳ trước (`MoM`) và cùng kỳ năm trước (`YoY`) |
| BQ12 | Location (đón, trả) | Slice vai trò đón hoặc trả; drill-down Borough → Zone |
| BQ13 | Location, Date, Time | Pivot Borough × Tháng; drill-down Khung giờ → Giờ |
| BQ14 | Vendor, Date, cờ chất lượng | Slice theo Vendor, tháng; đếm theo từng cờ |

## **6.5 Công thức KPI**

Mỗi KPI nhân measure với cột đếm `0/1` của tập tương ứng (mục 4.6). Mọi tỷ lệ ở cấp nhóm tính bằng **`SUM(tử số) / NULLIF(SUM(mẫu số), 0)`** (trong DAX là `DIVIDE(SUM(...), SUM(...))`), tuyệt đối không lấy trung bình của các tỷ lệ đã tổng hợp.

| **KPI** | **Công thức trên Fact** | **Tập dòng** |
| :--- | :--- | :--- |
| Số chuyến ghi nhận | `SUM(recorded_trip_count)` | Recorded |
| Số chuyến hợp lệ | `SUM(valid_trip_count)` | Valid |
| Số hành khách | `SUM(passenger_count × passenger_eligible_count)` | Passenger Eligible |
| Độ phủ số khách | `SUM(passenger_eligible_count) ÷ SUM(valid_trip_count)` | Valid |
| Doanh thu | `SUM(total_amount × revenue_eligible_count)` | Revenue Eligible |
| Doanh thu mỗi chuyến | `Doanh thu ÷ SUM(revenue_eligible_count)` | Revenue Eligible |
| Tổng tiền ghi nhận | `SUM(total_amount)` (gồm số âm) | Recorded |
| Quãng đường TB | `SUM(trip_distance × valid_trip_count) ÷ SUM(valid_trip_count)` | Valid |
| Thời lượng TB (phút) | `SUM(trip_duration_seconds × valid_trip_count) ÷ SUM(valid_trip_count) ÷ 60` | Valid |
| Tốc độ TB (mph) | `SUM(trip_speed_mph × speed_eligible_count) ÷ SUM(speed_eligible_count)` | Speed Eligible |
| Tip TB (%) | `SUM(tip_percentage × tip_eligible_count) ÷ SUM(tip_eligible_count)`; chỉ số phụ: `100 × SUM(tip_amount × tip_eligible_count) ÷ SUM(fare_amount × tip_eligible_count)` | Tip Eligible |
| Tỷ trọng thanh toán | Số chuyến của một hình thức ÷ tổng chuyến (bỏ lọc Payment Type) | Recorded |
| Số lượt đón / trả | `SUM(pickup_eligible_count)` / `SUM(dropoff_eligible_count)` | Pickup / Drop-off Eligible |
| Top N tuyến & tỷ trọng | Sắp xếp `SUM(valid_trip_count)` theo `(zone đón, zone trả)` giảm dần; chia tổng chuyến cùng phạm vi | Valid |
| Tỷ lệ không hợp lệ | `(Ghi nhận − Hợp lệ) ÷ Ghi nhận` | Recorded |
| Độ phủ doanh thu | `SUM(revenue_eligible_count) ÷ SUM(recorded_trip_count)` | Recorded |

## **6.6 Quy tắc thời lượng, tốc độ, tip**

- **Thời lượng:** `D = dropoff_ts − pickup_ts` (giây). Dùng khi `0 < D ≤ 86.400` (TV10).
- **Tốc độ:** `v = 3.600 × d ÷ D` (mph). Chỉ tính khi `60 ≤ D ≤ 86.400` giây và `d ≥ 0,1` dặm; loại khỏi KPI tốc độ khi `v > 80` mph (TV10).
- **Tip %:** `p = 100 × tip_amount ÷ fare_amount`. Chỉ tính khi `payment_type = 1` (thẻ), `fare_amount ≥ 3` USD và `tip_amount ≥ 0` (TV11).

## **6.7 Tuyến đường phổ biến**

Tuyến là cặp có hướng `(zone đón, zone trả)`, dùng hai vai trò của `dim_location` (không tạo `Dim Route` riêng). Chuyến nội zone (đón và trả cùng zone) được tính như một tuyến. Zone 264 và 265 được báo cáo riêng.

## **6.8 So sánh MoM và YoY**

$$\text{MoM} = \frac{K_m - K_{m-1}}{K_{m-1}} \times 100\% \qquad \text{YoY} = \frac{K_m - K_{m-12}}{K_{m-12}} \times 100\%$$

Dữ liệu bắt đầu từ `01/2024` nên MoM bắt đầu từ `02/2024` và YoY có đủ 12 tháng từ `01/2025`. Do số ngày mỗi tháng khác nhau (ví dụ `02/2024` có 29 ngày, `02/2025` có 28 ngày), báo cáo trình bày thêm doanh thu/ngày. Mọi so sánh YoY phải tách riêng phí CBD (TV17) và kèm độ phủ số khách, độ phủ doanh thu (TV18).

## **6.9 Phân rã biến động doanh thu**

Với $N_i$ là số chuyến Revenue Eligible và $A_i$ là doanh thu mỗi chuyến ở kỳ $i$ ($R_i = N_i \times A_i$):

- **Bước 1 (Tách lượng và giá):**
  $$\Delta R = R_1 - R_0 = E_{\text{volume}} + E_{\text{amount}}$$
  với $E_{\text{volume}} = (N_1 - N_0) \times A_0$ và $E_{\text{amount}} = N_1 \times (A_1 - A_0)$.
- **Bước 2 (Giải thích $\Delta A$):**
  - *Theo thành phần:* $\Delta A$ bằng tổng thay đổi trung bình mỗi chuyến của 9 khoản (`fare`, `extra`, `mta_tax`, `tip`, `tolls`, `improvement_surcharge`, `congestion_surcharge`, `airport_fee`, `cbd_congestion_fee`) cộng phần lệch **`amount_residual`**.
  - *Theo cơ cấu Rate Code:* $\Delta A = \sum_j (w_{1,j} - w_{0,j}) a_{0,j} + \sum_j w_{1,j}(a_{1,j} - a_{0,j})$ (hiệu ứng cơ cấu *mix* + hiệu ứng giá).
  - Mọi kết quả phân rã phải ghi kèm **tỷ trọng `residual` trong $\Delta A$** (TV08); phần lệch lớn thì độ tin cậy khi giải thích nguyên nhân theo thành phần càng thấp.

---

# **7 Kiến trúc kho dữ liệu và Luồng dữ liệu**

## **7.1 Đặc trưng của Data Warehouse trong đồ án**

Hệ thống đáp ứng đầy đủ **5 đặc trưng vận hành** và **4 đặc trưng Inmon** của một kho dữ liệu chuẩn:

| **Nhóm đặc trưng** | **Đặc trưng** | **Cách thể hiện trong đồ án Yellow Taxi** |
| :--- | :--- | :--- |
| **5 đặc trưng vận hành** | **Retrieve data** | Pipeline Mage trích xuất từ 3 nguồn (Parquet, CSV, Shapefile) vào `stage` |
| | **Consolidate data** | Đồng nhất schema 2024 (19 cột) và 2025 (20 cột — TV17); xử lý *Data Availability* (`cbd_congestion_fee`), *Conversion* (hệ tọa độ `EPSG:2263 → EPSG:4326`, ép tiền `DECIMAL(18,2)`), *Definition* (gắn `is_flex_fare`, phân biệt `Missing` vs `Unknown`), *Matching* (nối `LocationID`, không nối tên zone trùng) |
| | **Periodically** | Lịch trigger `monthly_nyc_taxi_etl` chạy định kỳ `@monthly` |
| | **History** | Lưu toàn bộ 24 tháng (`01/2024–12/2025`) để phân tích MoM, YoY và xu hướng dài hạn |
| | **Update in batches** | Cập nhật theo đợt tối đa 2 file tháng/batch (không cài trigger lên nguồn tác nghiệp) |
| **4 đặc trưng Inmon** | **Subject-oriented** | Tổ chức quanh chủ đề chuyến taxi, doanh thu, thanh toán và địa lý |
| | **Integrated** | Hợp nhất 3 nguồn (Chuyến đi + Lookup CSV + Shapefile) + 3 bảng mã seed về một Star Schema thống nhất |
| | **Time-variant** | Mọi chuyến gắn nhãn thời điểm đón/trả qua `dim_date` và `dim_time` (có thể truy vấn ngược mọi tháng) |
| | **Nonvolatile** | Người dùng cuối chỉ đọc từ `dds`/`olap` và Parquet xuất ra; không sửa dữ liệu lịch sử đã nạp |

## **7.2 So sánh phương pháp tiếp cận Kimball và Inmon**

| **Tiêu chí** | **Inmon's CIF (Top-Down)** | **Kimball's Data Bus (Bottom-Up)** |
| :--- | :--- | :--- |
| **Khối xây dựng chính** | EDW chuẩn hóa (3NF) | Data Marts theo mô hình chiều (Star Schema) |
| **Trọng tâm quản lý dữ liệu** | Tích hợp dữ liệu toàn doanh nghiệp (Data integration) | Trí tuệ kinh doanh (Business intelligence) |
| **Phạm vi** | Toàn doanh nghiệp (Enterprise-wide) | Từng quy trình nghiệp vụ (Business processes) |
| **Kỹ thuật mô hình hóa** | Chuẩn hóa 3NF cho EDW | Mô hình chiều (Dimensional models) |
| **Data Warehouse riêng?** | Bắt buộc | Không bắt buộc (liên kết qua *conformed dimensions*) |
| **Data Marts** | Tổng hợp từ EDW | Là thành phần cốt lõi |
| **Ưu / Nhược điểm** | Ít trùng lặp, dữ liệu chuẩn hóa nhưng xây dựng lâu, truy vấn báo cáo cần nhiều join | Triển khai tăng dần (*incremental*), dễ truy vấn/dùng cho BI; tốn dung lượng hơn do phi chuẩn |

**Lựa chọn của đồ án:** Nhóm chọn **Kimball (Bottom-up)** vì đồ án tập trung một quy trình nghiệp vụ cụ thể (`Taxi Trip Transaction`), hướng tới xây dựng nhanh kho chiều Star Schema dễ hiểu, dễ truy vấn OLAP/Power BI và đáp ứng 5C (*Consistent, Clean, Comprehensive, Conformed, Current*) ngay tại tầng ETL/Staging.

## **7.3 Phân loại Data Store và lựa chọn Data Flow Architecture (`Single DDS`)**

### **Phân loại 5 schema trong DuckDB (`sql/00_schemas.sql`)**

| **Schema** | **Loại Data Store** | **Vai trò** | **Các bảng chính** |
| :--- | :--- | :--- | :--- |
| `stage` | **Internal Data Store** | Lưu tạm bản sao thô và bản đã làm sạch của batch hiện tại | `yellow_trip`, `taxi_zone`, `taxi_zone_shape`, `clean_trip` |
| `etl` | **Internal Data Store** | Lưu mốc nạp tăng dần (`LSET`, `CET`) | `metadata` |
| `audit` | **Internal Data Store** | Nhật ký vận hành, kiểm toán và lỗi chất lượng | `etl_batch`, `etl_step_log`, `source_manifest`, `test_log`, `duplicate_log` |
| `dds` | **User-facing Data Store** | Kho dữ liệu chiều Star Schema (Master data store phân tích) | `fact_taxi_trip` (59 cột), 7 dimension, `dim_location_geometry` |
| `olap` | **User-facing Data Store** | Khối tổng hợp đa chiều (MDB/OLAP) phục vụ BI nhanh | `cube_taxi_trip` |

### **So sánh 4 kiến trúc luồng dữ liệu (Data Flow Architecture)**

| **Kiến trúc** | **Đặc điểm** | **Đánh giá cho đồ án** |
| :--- | :--- | :--- |
| **Single DDS (`Stage → DDS`)** *(đã chọn)* | Dữ liệu từ Stage vào thẳng DDS không qua NDS/ODS | **Phù hợp nhất**: gọn nhẹ, chỉ 1 bộ ETL, dễ hiểu, hợp với 1 nguồn chính (TLC) và RAM 2 GB. *Nhược điểm chấp nhận*: khó tách thêm nhiều DDS độc lập mới từ ETL cũ |
| `NDS + DDS` | Thêm kho chuẩn hóa lịch sử (NDS) làm master store | Tốn gấp đôi công sức (2 bộ ETL), không cần thiết khi chỉ có 1 nguồn chuyến đi |
| `ODS + DDS` | Thêm kho chuẩn hóa hiện hành (ODS) phục vụ ứng dụng tác nghiệp | Đồ án không có ứng dụng tác nghiệp cần truy vấn bản ghi hiện hành |
| `Federated DW` | Hợp nhất nhiều kho dữ liệu độc lập | Quá phức tạp, ngoài phạm vi 1 tổ chức/chủ đề |

**Kiến trúc thực tế của đồ án:** `Source → Stage (ELT + DQ) → DDS (Star Schema) → OLAP Cube → Power BI` (có tầng kiểm soát `Control + Metadata + Audit` bao phủ toàn luồng):

```mermaid
flowchart LR
    subgraph SRC["Nguồn dữ liệu (data/raw/)"]
        S1["24 file Parquet<br/>(Yellow Taxi)"]
        S2["taxi_zone_lookup.csv"]
        S3["taxi_zones.zip<br/>(Shapefile)"]
    end

    subgraph DW["DuckDB: warehouse/taxi_t3.duckdb"]
        STG["Internal: stage<br/>yellow_trip, taxi_zone,<br/>taxi_zone_shape, clean_trip"]
        DDS["User-facing: dds<br/>fact_taxi_trip (59 cột)<br/>7 Dimensions + Geometry"]
        OLAP["User-facing: olap<br/>cube_taxi_trip (34.387 dòng)"]
        CTRL["Internal: etl + audit<br/>metadata (LSET/CET), etl_batch,<br/>etl_step_log, source_manifest,<br/>test_log, duplicate_log"]
    end

    subgraph BI["Trình bày"]
        EXP["data/export_parquet/<br/>(14 file ZSTD, ~6,9 MB)"]
        PBI["Power BI Desktop<br/>(nyc_taxi_t3.pbip, 7 trang)"]
    end

    S1 --> STG
    S2 --> STG
    S3 --> STG
    STG -->|"sql/clean_stage.sql + dbt"| DDS
    DDS -->|"ROLLUP × CUBE"| OLAP
    OLAP --> EXP
    DDS --> EXP
    EXP --> PBI
    CTRL -.->|"Điều phối, Checkpoint, Kiểm toán"| STG
    CTRL -.->|"57 dbt test"| DDS
    CTRL -.->|"olap_cube_reconciliation"| OLAP
```

---

# **8 Thiết kế và triển khai Pipeline ETL**

## **8.1 Kiến trúc ETL/ELT và luồng điều phối 17 block trên Mage**

Pipeline **`nyc_taxi_etl_pipeline`** áp dụng cách tiếp cận **ELT lai** (nạp thẳng dữ liệu thô từ Parquet vào DuckDB rồi mới biến đổi bằng SQL và dbt ngay bên trong DuckDB — *Execute on the data warehouse server*), đáp ứng các nguyên tắc ETL chuẩn: **không tác động nguồn** (chỉ đọc file tĩnh), **nhanh** (không đẩy ~90 triệu dòng qua pandas), **không rò rỉ dữ liệu** (đối soát từng dòng qua `fact_reconciliation.sql`) và **phục hồi không mất dữ liệu** (transaction + `LSET`/`CET`).

Môi trường chạy trong container **`taxi-mage-t3`** (`http://127.0.0.1:6791`), tổng RAM container ~3,83 GB (còn ~1,86 GB trống khi chạy), nên DuckDB được giới hạn `memory_limit = 2GB`, `threads = 2`, `temp_directory = /home/src/tmp`.

### **Luồng điều phối 17 block thực tế (`taxi_etl/pipelines/nyc_taxi_etl_pipeline/metadata.yaml`)**

```mermaid
flowchart LR
    B1["1. init_duckdb"] --> B2["2. get_lset_cet"]
    B2 --> B3["3. taxi_parquet"]
    B2 --> B4["4. taxi_zone_csv"]
    B2 --> B5["5. taxi_zone_shape"]
    B3 --> B6["6. duckdbloader"]
    B4 --> B6
    B5 --> B6
    B6 --> B7["7. clean_stage"]
    B7 --> B8["8. dbt_seed"]
    B8 --> B9["9. dim_date"]
    B9 --> B10["10. dim_time"]
    B10 --> B11["11. dim_trip_profile"]
    B11 --> B12["12. dim_location"]
    B12 --> B13["13. dim_location_geometry"]
    B13 --> B14["14. fact_taxi_trip (YAML)"]
    B14 --> B15["15. cube_taxi_trip (YAML)"]
    B15 --> B16["16. export_parquet"]
    B16 --> B17["17. ket_thuc_batch"]
```

- **Lưu ý độ chính xác số lượng block:** Một số tài liệu tóm tắt cũ (`docs/bao-cao-etl-olap.md`) ghi "15 block" trước khi thêm `cube_taxi_trip` và `export_parquet`; cấu hình thực tế trong `metadata.yaml` hiện có đủ **17 block**.
- **Chạy song song vs nối tiếp:** 3 block đọc nguồn (`taxi_parquet`, `taxi_zone_csv`, `taxi_zone_shape`) chạy **song song** vì không mở DuckDB (`get_lset_cet` đọc sẵn mốc `LSET` và SHA-256 truyền xuống). Toàn bộ các block ghi DuckDB còn lại chạy **nối tiếp** vì DuckDB chỉ cho một tiến trình ghi tại một thời điểm.
- **Tránh tràn RAM khi qua Mage:** `taxi_parquet` chỉ trả về danh sách đường dẫn file; `duckdbloader` dùng `read_parquet()` đọc luồng thẳng vào DuckDB. Hai block dbt nặng (`fact_taxi_trip`, `cube_taxi_trip`) dùng block dbt dạng YAML (`--select ...`) để Mage không tự chạy `dbt show --limit -1` kéo hàng chục triệu dòng vào RAM.
- **Lập lịch tự động:** Trigger `monthly_nyc_taxi_etl` (`triggers.yaml`) chạy theo chu kỳ `@monthly` với cấu hình `allow_blocks_to_fail: false` và `skip_if_previous_running: true`.

## **8.2 Chiến lược rút trích (Extract) và Incremental Load bằng `LSET` / `CET`**

Trong 4 cơ chế lấy dữ liệu nguồn (Pull, Trigger, Schedule trên nguồn, Đọc logfile), đồ án dùng **Pull định kỳ** từ các file tĩnh TLC đặt tại `data/raw/` (cấu trúc file phẳng Parquet/CSV/Shapefile cố định schema trước khi đọc). Không dùng *streaming* vì TLC công bố dữ liệu theo đợt tháng.

| **Nguồn** | **Chiến lược rút trích** | **Cơ chế cụ thể** |
| :--- | :--- | :--- |
| `yellow_tripdata_YYYY-MM.parquet` | **Incremental Extract (`LSET` / `CET`)** | Dùng mốc `LSET` (cuối tháng file mới nhất nạp `SUCCESS`, khởi tạo `1990-01-01 00:00:00`) và `CET` (cuối tháng file lớn nhất trong batch). Lấy file có `month_end > LSET` **hợp với** file tháng `≤ LSET` không có trong manifest hoặc đổi **SHA-256** |
| `taxi_zone_lookup.csv` (265 dòng) | **Whole Table** | Bảng nhỏ, không có nhãn thời gian → đọc toàn bộ (`keep_default_na=False`), thay thế toàn bộ `stage.taxi_zone` |
| `taxi_zones.zip` (263 hình) | **Whole Table** | Bảng nhỏ, không có nhãn thời gian → đọc toàn bộ bằng GeoPandas, chuẩn hóa `EPSG:4326`, thay thế `stage.taxi_zone_shape` |

*(Không dùng **Fixed Range** vì file Parquet đã được TLC tách sẵn theo tháng rõ ràng và có thể định vị chính xác qua tên file `YYYY-MM` + `SHA-256`.)*

### **3 quyết định thiết kế ETL cốt lõi (`docs/quyet-dinh.md`)**

| **Quyết định** | **Lựa chọn** | **Lý do chính** | **Nhược điểm chấp nhận** |
| :--- | :--- | :--- | :--- |
| **A. Số file tháng tối đa / batch** | Tối đa **2 file/lần** (`MAX_FILES_PER_RUN=2`) | Giữ mỗi batch ~95–148 MB (~6–9 triệu dòng), an toàn với `memory_limit = 2GB` của DuckDB; lỗi giữa chừng chỉ nạp lại tối đa 2 tháng | Nạp đủ 24 tháng lần đầu cần 12 lượt chạy (hoặc tạm nâng biến) |
| **B. TLC đăng lại file tháng cũ** | So sánh **SHA-256** với bản `SUCCESS` gần nhất trong `audit.source_manifest`; **không lùi `LSET`** | Cách lọc `(LSET, CET]` thuần sẽ bỏ sót file cũ bị sửa; so SHA-256 tự bắt đúng file thay đổi và xóa-rồi-chèn sạch theo `source_file_id` | Mỗi lần chạy đọc băm SHA-256 ~1,45 GB (vài giây) |
| **C. 3 dimension tĩnh** (`dim_date`, `dim_time`, `dim_trip_profile`) | **Dựng lại mỗi lần** (`materialized='table'`) | Cả 3 bảng chỉ có 2.247 dòng khóa cố định, chạy `< 1` giây, bỏ hoàn toàn nhánh `is_incremental()` phức tạp | Ghi đè 2.247 dòng mỗi batch (chi phí gần 0) |

## **8.3 Tổ chức tầng Staging và quy trình Transform 3 bước (`sql/clean_stage.sql`)**

Đối chiếu 3 cách tổ chức bảng Staging trong lý thuyết môn BI:

- `stage.yellow_trip`: **Giữ lịch sử nhiều kỳ trong cùng 1 bảng** (đủ 24 tháng đã nạp), xóa-rồi-chèn (`DELETE + INSERT`) theo `source_file_id` để nạp lại không trùng và đối soát được toàn kho.
- `stage.clean_trip`: **1 bảng chỉ giữ dữ liệu của batch hiện tại** (`CREATE OR REPLACE TABLE` lọc `source_file_id in ({file_ids})`) để tiết kiệm RAM/thời gian biến đổi.
- `stage.taxi_zone` và `stage.taxi_zone_shape`: **Ghi đè toàn bộ** mỗi lần chạy (`CREATE OR REPLACE TABLE`).

Trước khi nạp, `duckdbloader.py` đóng vai trò kiểm tra schema bắt buộc (**19 cột gốc** `RAW_COLS`; nếu file 2024 thiếu `cbd_congestion_fee` thì chèn `CAST(NULL AS DOUBLE)` — TV17). Sau đó `clean_stage.sql` thực hiện đúng **3 bước**:

1. **Bước 1 — Khử trùng (TV01, TV02):** Sinh `trip_key` và `record_hash` (MD5 trên 20 cột); dùng `row_number()` giữ dòng có `source_row_number` nhỏ nhất cho các bản trùng toàn bộ trong kỳ 2024–2025 và ghi bản dư vào `audit.duplicate_log` (`rule_code = 'TV01'`, `rule_version = 1`); đếm cửa sổ 7 cột để gắn cờ `is_suspected_duplicate` (TV02).
2. **Bước 2 — Chuẩn hóa (TV03, TV08, TV10, TV11):** Lọc giờ đón trong `[2024-01-01, 2026-01-01)` (TV03); ép toàn bộ tiền sang `DECIMAL(18,2)`; tính `trip_duration_seconds`, `trip_speed_mph` (khi `60 ≤ D ≤ 86.400` và `d ≥ 0,1`), `tip_percentage` (khi `payment_type = 1`, `fare ≥ 3`, `tip ≥ 0`), `known_component_sum` và `amount_residual`.
3. **Bước 3 — Quy tắc nghiệp vụ (TV04–TV17):** Gắn 4 cờ mô tả, 9 cờ lỗi, `quality_issue_count`, 8 cột đếm `0/1` và 3 nhóm Trip Profile (`passenger_group`, `distance_band`, `store_and_fwd_group`).

## **8.4 Chiến lược nạp (Load), Rollback, Checkpoint và Kiểm thử phục hồi lỗi**

Thứ tự nạp tuân thủ đúng nguyên tắc: **Stage → Data Firewall / Clean → Dimensions (tra khóa) → Fact → OLAP Cube → Export → Test & Checkpoint**. Phải nạp 7 dimension trước `fact_taxi_trip` vì Fact cần tra 10 khóa ngoại (dùng `LEFT JOIN` kèm `COALESCE(..., 0)` để không phát sinh khóa `NULL`).

| **Bảng đích** | **Chiến lược nạp** | **Phạm vi Transaction / An toàn** |
| :--- | :--- | :--- |
| `stage.yellow_trip` | `DELETE + INSERT` theo `source_file_id` | **1 transaction / file** (`BEGIN ... COMMIT / ROLLBACK`); lỗi file nào rollback sạch file đó, ghi `audit.etl_step_log` |
| `stage.taxi_zone`, `stage.taxi_zone_shape`, `stage.clean_trip` | `CREATE OR REPLACE TABLE` | Thay thế nguyên bảng |
| `dim_vendor`, `dim_rate_code`, `dim_payment_type` | `dbt seed` | Nạp từ CSV khóa cứng |
| `dim_date`, `dim_time`, `dim_trip_profile`, `olap.cube_taxi_trip` | `materialized='table'` | Dựng lại toàn bộ |
| `dim_location`, `dim_location_geometry` | `incremental` (`unique_key='location_key'`) | **UPSERT SCD Type 1** (ghi đè thuộc tính, giữ khóa) |
| `dds.fact_taxi_trip` | `incremental` (`delete+insert`, `unique_key='source_file_id'`) | **1 transaction / batch** do dbt quản lý |

**Cơ chế Checkpoint & Restartability:**

- `duckdbloader` chỉ cập nhật `CET` **sau khi vòng `for` nạp file kết thúc** (không cập nhật trước vòng lặp).
- Mốc `LSET` trong `etl.metadata` **chỉ được `ket_thuc_batch` đẩy lên `greatest(LSET, CET)`** sau khi toàn bộ `dbt test` đạt và batch chuyển `SUCCESS`.
- Nếu lỗi ở bất kỳ block nào trước đó (kể cả `cube_taxi_trip` hoặc `export_parquet`), `LSET` đứng yên; lần chạy kế tiếp `init_duckdb` chuyển batch `RUNNING` còn sót thành `FAILED` và tự động nạp lại đúng các file của đợt bị lỗi mà không sinh trùng dòng.

**Kết quả thử gây lỗi thật và chạy lại phục hồi (trên bản sao `.duckdb`, `2024-01` + `2024-02`):**

| **Điểm gây lỗi** | **Trạng thái ngay sau lỗi** | **Sau khi gỡ lỗi & chạy lại** |
| :--- | :--- | :--- |
| `duckdbloader` lỗi khi nạp file 2 (`2024-02`) | `stage = 2.964.624` (file 2 rollback sạch), `fact` chưa có, `LSET = 1990-01-01`, batch `RUNNING` | Batch 1 `FAILED`, batch 2 `SUCCESS`; `stage = 5.972.150`, `fact = 5.972.132`, `LSET = 2024-02-29`, 56/56 test đạt\* |
| `fact_taxi_trip` lỗi sau khi `stage` xong | `stage = 5.972.150`, `clean = 5.972.132`, `fact` chưa có, `LSET = 1990-01-01`, batch `RUNNING` | Batch 1 `FAILED`, batch 2 `SUCCESS`; `stage = 5.972.150`, `fact = 5.972.132`, `LSET = 2024-02-29`, 56/56 test đạt\* |
| Một `dbt test` lỗi trong `ket_thuc_batch` | `stage = 5.972.150`, `fact = 5.972.132`, `test_log` ghi `1 fail / 56 pass`, batch `FAILED`, `LSET = 1990-01-01` | Batch 2 `SUCCESS` (56 `pass`); `stage = 5.972.150`, `fact = 5.972.132`, `LSET = 2024-02-29` |

*\*Ghi chú:* Bộ 3 kịch bản thử lỗi được thực hiện trước khi bổ sung bài kiểm thử thứ 57 (`olap_cube_reconciliation.sql`), nên log lịch sử ghi `56` test. Hiện tại bộ test trong `taxi_dbt/` có đủ **57 `dbt test`** (mục 9.2).

## **8.5 Minh họa đường đi của một chuyến taxi thật qua 17 block**

Chuyến mẫu lấy trực tiếp từ `warehouse/taxi_t3.duckdb`: **dòng 442.833** file `yellow_tripdata_2024-01.parquet`:

1. `init_duckdb` mở batch `LOAD_20261205_032132` (`RUNNING`); `get_lset_cet` đọc `lset = 1990-01-01 00:00:00` và manifest rỗng `{}`.
2. 3 block nguồn chạy song song: `taxi_parquet` lập danh sách `2024-01` (`source_file_id = 202401`, SHA-256 `c4d59da7bbc8...`) và `2024-02`; `taxi_zone_csv` giữ `233 → Manhattan / UN/Turtle Bay South`, `68 → Manhattan / East Chelsea`; `taxi_zone_shape` chuyển zone `233` thành centroid `(40.7499, -73.9704)`.
3. `duckdbloader` nạp thẳng dòng 442.833 (`VendorID=2`, đón `2024-01-06 10:01:50`, trả `10:18:03`, `2.93` dặm, `1` khách, `RatecodeID=1`, `payment_type=1`, `fare=17.0`, `mta_tax=0.5`, `tip=5.25`, `imp=1.0`, `cong=2.5`, `airport=0.0`, `cbd_congestion_fee=NULL` [TV17], `total=26.25`).
4. `clean_stage` sinh `trip_key = a9f48cd04b6a8a251daf90a7f370d8ad`, `record_hash = 000460a8e3f8ed3c8638411cbb8931f4`; tính `trip_duration_seconds = 973`, `trip_speed_mph = 10.84`, `tip_percentage = 30.88`, `known_component_sum = 26.25`, `amount_residual = 0.00`; `quality_issue_count = 0`; cả 8 cột đếm đều `= 1`; hồ sơ `('Solo', 'Medium', 'N')`.
5. `dbt_seed` và 5 block dimension ánh xạ thành: `pickup_date_key = 20240106`, `pickup_time_key = 602`, `dropoff_time_key = 619`, `pickup_location_key = 233`, `dropoff_location_key = 68`, `vendor_key = 2`, `rate_code_key = 1`, `payment_type_key = 2` (vì mã `0` Flex chiếm khóa `1`), `trip_profile_key = 4`.
6. `fact_taxi_trip` tạo 1 dòng 59 cột; `cube_taxi_trip` cộng `+1` chuyến / `+26,25 USD` vào ô `(Month, 2024, Q1, 1, Manhattan, VTS, Credit Card, Standard Rate)` và các dòng tổng `ALL`; `export_parquet` xuất Parquet; `ket_thuc_batch` chạy đạt `dbt test`, ghi `audit.test_log`, đóng batch `SUCCESS` và đẩy `LSET = 2024-02-29 23:59:59`.

## **8.6 Đánh giá 3 cấp độ thiết kế và hướng mở rộng Production**

Tổng hợp phản biện thiết kế (`docs/gop-y-cai-tien-thiet-ke.md`):

- **Level 1 — Essential (ĐÃ hoàn thành trong code hiện tại):** Nạp *idempotent* (`DELETE + INSERT` theo `source_file_id`); quản lý batch và tự đóng batch `RUNNING` sót; `audit.source_manifest` đã có `source_file_id INTEGER` và dùng `INSERT` thuần (*append-only*); kiểm tra đủ 19 cột bắt buộc của Parquet; chỉ cập nhật `CET` sau vòng `for`; kiểm tra `name not in manifest or checksum != manifest[name]` để bắt file đến sai thứ tự.
- **Level 2 — Recommended (ĐÃ có):** Lưu đủ 26 file gốc ở `data/raw/`, lưu SHA-256, lưu `column_list`, giữ lịch sử các batch và hỗ trợ retry gọn ở cấp batch nhỏ (2 file/batch).
- **Level 3 — Production-grade (KHÔNG triển khai trong đồ án — định hướng mở rộng):**
  - Đạt **Reproducibility** hoàn chỉnh (hiện tại hệ thống đạt *Idempotency* nhưng chưa tái tạo nguyên trạng lịch sử nếu file gốc bị ghi đè và `stage.yellow_trip` đã `DELETE` bản cũ): cần lưu raw bất biến theo `(source_file, checksum)` + *Stage-then-Swap* hoặc *Time Travel* (Iceberg/Delta).
  - **File-level State Machine** (`DISCOVERED → STAGED → LOADED_DDS → VERIFIED`) cho pipeline quy mô hàng chục/trăm file mỗi đợt.

---

# **9 Quản trị Chất lượng dữ liệu (Data Quality) và Hệ thống Metadata**

## **9.1 Quy trình Data Quality theo mô hình lý thuyết**

Đồ án triển khai đầy đủ 3 thành phần của *Data Quality Process*:

- **Data Firewall** (*chốt chặn kiểm tra trước/sau khi vào kho*):
  1. Kiểm tra đủ 19 cột bắt buộc và checksum SHA-256 tại `duckdbloader`.
  2. Khử trùng TV01/TV02, lọc kỳ TV03 và đánh giá 13 cờ chất lượng tại `clean_stage`.
  3. Kiểm thử tự động **57 `dbt test`** tại `ket_thuc_batch` trước khi cho phép đẩy `LSET`.
- **Data Quality Database (kho lưu vi phạm):**
  - `audit.duplicate_log` (lưu 5 bản trùng TV01 bị loại khỏi Fact).
  - `audit.test_log` (lưu toàn bộ lịch sử đạt/lỗi của từng `dbt test` theo `batch_id`).
  - Các dòng có lỗi nghiệp vụ nhưng vẫn giữ để đối soát được lưu trực tiếp trong `dds.fact_taxi_trip` kèm cờ lỗi và `quality_issue_count` (TV04, TV16).
- **Data Quality Reports:** Truy vấn `BQ14` (`sql/cau_hoi_nghiep_vu.sql`) và biểu đồ `Tỷ lệ không hợp lệ %` / `Tỷ lệ Flex Fare %` trên Trang 5 Dashboard Power BI.

## **9.2 Bộ kiểm thử tự động (Unit test và 57 `dbt test`)**

1. **Unit test quy tắc nghiệp vụ (`scripts/test_clean_stage.py`):** Chạy 6 chuyến mẫu **A–F** (A: hợp lệ; B: quãng đường `0`; C: Flex thiếu phụ phí; D: Dispute tiền âm; E: 150 dặm / 1.200 USD; F: 8 khách / giờ trả trước giờ đón) đi qua đúng hàm `run_clean_sql` đọc `sql/clean_stage.sql` — **đạt 6/6**.
2. **57 `dbt test` chạy tự động tại `ket_thuc_batch` (lưu vào `audit.test_log`):**

| **Nhóm kiểm thử** | **Tệp định nghĩa** | **Số lượng test** |
| :--- | :--- | ---: |
| Khóa chính (`unique`, `not_null`) trên 4 dim model + `dim_location_geometry` + `fact_taxi_trip.trip_key` | `taxi_dbt/models/dds/schema.yml` | 12 |
| Toàn vẹn tham chiếu (`relationships`) của `dim_location_geometry → dim_location` | `taxi_dbt/models/dds/schema.yml` | 1 |
| Khóa ngoại (`not_null`, `relationships`) trên 10 FK của `fact_taxi_trip` | `taxi_dbt/models/dds/schema.yml` | 20 |
| Miền giá trị (`not_null`, `accepted_values [0, 1]`) trên 8 cột đếm KPI | `taxi_dbt/models/dds/schema.yml` | 16 |
| Khóa chính (`unique`, `not_null`) trên 3 bảng seed (`dim_vendor`, `dim_rate_code`, `dim_payment_type`) | `taxi_dbt/seeds/schema.yml` | 6 |
| Đối soát từng file: `fact_taxi_trip == stage.yellow_trip − TV01 − TV03` | `taxi_dbt/tests/fact_reconciliation.sql` | 1 |
| Đối soát dòng tổng: `olap.cube_taxi_trip == dds.fact_taxi_trip` | `taxi_dbt/tests/olap_cube_reconciliation.sql` | 1 |
| **Tổng cộng** | | **57** |

## **9.3 Hệ thống 7 loại Metadata trong kho dữ liệu**

Theo khung lý thuyết môn BI, dưới đây là ánh xạ đầy đủ **7 loại Metadata** tới hiện thực trong kho mã nguồn:

| **Loại Metadata** | **Ý nghĩa lý thuyết** | **Hiện thực trong đồ án** |
| :--- | :--- | :--- |
| **1. Data definition & mapping** | Ý nghĩa từng cột fact/dimension và ánh xạ nguồn → đích | Chương 3–6 báo cáo này, `sql/clean_stage.sql`, `taxi_dbt/models/dds/fact_taxi_trip.sql`, chú thích đầu mỗi file |
| **2. Data structure** | Cấu trúc các bảng ở từng data store | `sql/00_schemas.sql`, `taxi_dbt/models/dds/schema.yml`, `sources.yml`, `seeds/schema.yml`, `powerbi/.../tables/*.tmdl` |
| **3. Source system** | Cấu trúc, schema, checksum của dữ liệu nguồn | `audit.source_manifest` (`source_file_id`, `source_file`, `source_checksum`, `row_count`, `column_list`) |
| **4. ETL process** | Luồng điều phối, cấu hình và trạng thái tiến trình ETL | `taxi_etl/pipelines/nyc_taxi_etl_pipeline/metadata.yaml`, `triggers.yaml`, `etl.metadata` (`source_name`, `lset`, `cet`) |
| **5. Data quality** | Quy tắc chất lượng, mức độ rủi ro và hành động xử lý | Bảng truy vết `TV01–TV18` (mục 3.3), `rule_version = 1` (`dbt_project.yml`), 13 cờ ở Fact (4 mô tả, 9 lỗi), `audit.duplicate_log` |
| **6. Audit** | Nhật ký mọi đợt chạy và hoạt động kiểm thử trong DW | `audit.etl_batch`, `audit.etl_step_log`, `audit.source_manifest` (*append-only*), `audit.test_log` |
| **7. Usage** | Nhật ký sự kiện người dùng cuối truy cập ứng dụng BI | *Chưa thu thập* (giới hạn do chạy Power BI Desktop cục bộ, không triển khai Power BI Service/máy chủ log) |

---

# **10 Tầng OLAP Cube và Dashboard Power BI**

## **10.1 Thiết kế khối đa chiều `olap.cube_taxi_trip` (MDB / OLAP từ DDS)**

Bảng tổng hợp đa chiều `olap.cube_taxi_trip` (`taxi_dbt/models/olap/cube_taxi_trip.sql`) được xây dựng trực tiếp từ `dds.fact_taxi_trip` kết nối 5 dimension (`dim_date`, `dim_location`, `dim_vendor`, `dim_payment_type`, `dim_rate_code`) bằng câu lệnh SQL:

```sql
GROUP BY
    ROLLUP (calendar_year, quarter_number, month_number),
    CUBE (borough_name, vendor_label, payment_type_name, rate_code_name)
```

- **Quy tắc bất biến:** Chỉ lưu **tử số và mẫu số** (8 cột đếm, `passenger_sum`, `distance_sum`, `duration_seconds_sum`, `speed_sum`, `tip_pct_sum`, `tip_amount_tip_sum`, `fare_amount_tip_sum`, `recorded_amount`, `negative_amount`, `revenue_amount`, 10 cột thành phần doanh thu + residual, `trips_with_issue_count`, `flex_fare_count`). **Không lưu sẵn tỷ lệ hay trung bình** để Power BI luôn tính đúng `SUM(tử) / SUM(mẫu)` ở mọi lát cắt.
- **Kích thước thực tế (24 tháng):** **34.387 dòng** — gồm `All`: **1.253** dòng, `Year`: **2.307** dòng, `Quarter`: **8.283** dòng, `Month`: **22.544** dòng; nén ZSTD ra Parquet chỉ **2,2 MB**.
- **Đối soát:** Dòng tổng `(All, ALL, ALL, ALL, ALL)` khớp **100% từng dòng và từng cent** với `dds.fact_taxi_trip` (`olap_cube_reconciliation.sql` PASS).

## **10.2 Minh họa 4 phép toán OLAP trên dữ liệu Yellow Taxi**

| **Phép toán OLAP** | **Định nghĩa lý thuyết** | **Ví dụ trực tiếp trên `cube_taxi_trip` / Power BI** |
| :--- | :--- | :--- |
| **Roll-up** | Tổng hợp lên mức cao hơn theo hierarchy | Từ `Month` (`2025-01..2025-03`) cuộn lên `Quarter` (`Q1/2025`), rồi `Year` (`2025`), hoặc `Zone → Borough → location_group` |
| **Drill-down** | Đi ngược xuống mức chi tiết hơn | Từ tổng doanh thu `2025` khoan xuống `Q2 → 2025-05 → Borough Manhattan → Zone Midtown Center` |
| **Slice & Dice** | **Slice**: cố định 1 chiều; **Dice**: lọc đồng thời ≥ 2 chiều | *Slice*: chọn `time_level = 'Month'` và `month_number = 6`. *Dice*: lọc `borough_name = 'Manhattan'` × `vendor_label IN ('CMT','VTS')` × `payment_type_name = 'Credit Card'` |
| **Pivot / Rotate** | Xoay trục hàng – cột để đổi góc nhìn | Đổi bảng ma trận từ *Borough (hàng) × Năm (cột)* thành *Tháng (hàng) × Hình thức thanh toán (cột)* (BQ03, BQ04) |

## **10.3 Triển khai Semantic Model và Dashboard Power BI**

Block `export_parquet` (`taxi_etl/data_exporters/export_parquet.py`) xuất tổng cộng **14 file Parquet nén ZSTD (~6,9 MB)** tại `data/export_parquet/`:

| **File Parquet** | **Số dòng** | **Dung lượng** | **Phục vụ câu hỏi** |
| :--- | ---: | ---: | :--- |
| `cube_taxi_trip.parquet` | 34.387 | 2,2 MB | `BQ01–BQ03, BQ07 (borough), BQ08–BQ11, BQ13 (tháng), BQ14` + Demo OLAP |
| `pbi_daily.parquet` | 228.336 | 2,8 MB | `BQ01` (chuyến, hành khách theo ngày), `BQ02` (doanh thu borough × Vendor theo ngày, giờ) |
| `pbi_hourly.parquet` | 61.569 | 442 KB | `BQ04` (khung giờ & thứ đón/trả), `BQ13` (doanh thu theo giờ) |
| `pbi_trip_profile.parquet` | 340 | 5 KB | `BQ05` (nhóm khách × Rate Code × khoảng cách) |
| `pbi_od_routes.parquet` | 105.023 | 907 KB | `BQ06` (Top N tuyến `zone đón → zone trả`) |
| `pbi_zone_map.parquet` | 682 | 9 KB | `BQ07` (top zone), `BQ12` (bản đồ 263 zone + ngoài bản đồ) |
| 8 file dimension (`dim_*`) | 5 – 1.441 | ~666 KB | Bảng chiều tra tên, lọc và tọa độ centroid (`EPSG:4326`) |

**Cấu hình Semantic Model (`powerbi/nyc_taxi_t3.SemanticModel/definition/relationships.tmdl`):**

- **Chống cộng đúp dòng `ALL`:** Nhân đôi `cube_taxi_trip` thành `cube_monthly_detail` với bộ lọc `time_level = "Month"` và các cột `borough_name`, `vendor_label`, `payment_type_name`, `rate_code_name` khác `"ALL"`. Bảng `cube_taxi_trip` gốc giữ nguyên để trình diễn trực tiếp `ROLLUP`/`CUBE` ở Trang 6.
- **Quan hệ chính (8 relationships):** `cube_monthly_detail[month_date] → dim_date[full_date]`; `pbi_daily[full_date] → dim_date[full_date]`; `pbi_trip_profile → dim_trip_profile` và `dim_rate_code`; `pbi_zone_map → dim_location`; `dim_location_geometry ↔ dim_location` (1:1); `pbi_od_routes[pickup_location_key] → dim_location`; `pbi_od_routes[dropoff_location_key] → dim_location_dropoff` (bản sao `dim_location` tránh phải dùng `USERELATIONSHIP`).
- **Bộ DAX Measures cốt lõi:** Tất cả tỷ lệ dùng `DIVIDE(SUM(tử), SUM(mẫu))`, kèm `DATEADD(..., -1, MONTH/YEAR)` cho `MoM`/`YoY`, các hàm `E_volume`, `E_amount`, `Tỷ trọng Residual trong ΔA (%)` cho `BQ09/BQ10`, và tách riêng `Lượt đón bản đồ` (`has_geometry = 1`) với `Lượt đón ngoài bản đồ` (`has_geometry = 0`).

**Thiết kế 7 trang Dashboard (`docs/huong-dan-powerbi.md` & `powerbi/nyc_taxi_t3.Report/report.json`):**

| **Trang** | **Tiêu đề** | **Câu BQ** | **Visual chính** |
| :--- | :--- | :--- | :--- |
| **Trang 1** | Tổng quan & Tăng trưởng | BQ01 (tháng, năm), BQ11 | 5 Card KPI, cột doanh thu và đường số chuyến theo tháng, bảng `MoM %` & `YoY %` (ghi chú CBD 01/2025) |
| **Trang 2** | Doanh thu Borough, Vendor & Giờ | BQ02, BQ07, BQ13 | Cột theo `borough_name × vendor_label`, Top 10 Zone theo doanh thu, đường doanh thu theo giờ đón, bảng doanh thu tháng × borough |
| **Trang 3** | Thanh toán, Tốc độ & Tip | BQ03, BQ08 | Cột 100% tỷ trọng thanh toán theo borough và theo tháng, 2 biểu đồ thanh Tốc độ TB & Tip % TB theo Rate Code |
| **Trang 4** | Đón–Trả, Profile & Tuyến | BQ04, BQ05, BQ06 | Ma trận `day_of_week_name × time_period` và cột theo tháng (slicer `Pickup`/`Drop-off`, không cộng chung), cột nhóm Trip Profile kèm slicer Rate Code, bảng top tuyến |
| **Trang 5** | Bản đồ, Phân rã & Lỗi | BQ09, BQ10, BQ12, BQ14 | 2 map chấm tròn `centroid_lat/lon` (lượt đón, lượt trả) và card ngoài bản đồ, bảng phân rã theo tháng `E_volume`/`E_amount`/Residual, biểu đồ tỷ lệ không hợp lệ & Flex Fare |
| **Trang 6** | Demo OLAP Cube | Trình diễn OLAP | Slicer đọc thẳng từ `cube_taxi_trip` gốc minh họa Roll-up / Drill-down / Slice / Dice |
| **Trang 7** | Theo ngày & giờ | BQ01 (ngày), BQ02 (ngày, giờ) | Đường số chuyến và hành khách theo ngày, ma trận drill-down Năm → Tháng → Ngày, ma trận borough × Vendor và đường doanh thu theo giờ (đọc từ `pbi_daily`) |

> **Trạng thái file `.pbip` trong repo:** Semantic model có 16 bảng, 8 relationships và 28 DAX measures; cả 7 trang đã dựng biểu đồ trong `report.json`. Truy vấn của các biểu đồ bổ sung đã được chạy đối chiếu trên file Parquet và khớp kho; bước Refresh và kiểm tra hiển thị trên Power BI Desktop thực hiện theo `docs/huong-dan-powerbi-tu-a-den-z.md`.

---

# **11 Kết quả thực nghiệm 24 tháng, Trả lời BQ01–BQ14 và Kết luận**

## **11.1 Đối soát số liệu toàn kho 24 tháng**

Toàn bộ 24 tháng (`01/2024–12/2025`) đã được nạp và kiểm chứng trên `warehouse/taxi_t3.duckdb` (`LSET = 2025-12-31 23:59:59`):

| **Tầng / Bảng** | **Số dòng thực tế** | **Ghi chú đối soát** |
| :--- | ---: | :--- |
| 24 file Parquet (`data/raw/`) | **89.892.322** | 1.452,4 MB (`2024-01` đến `2025-12`) |
| `stage.yellow_trip` | **89.892.322** | Khớp 100% file nguồn |
| Trừ TV01 (`audit.duplicate_log`) | **−5** | Trùng toàn bộ 20 cột trong kỳ |
| Trừ TV03 (ngoài 2024–2025) | **−59** | Giờ đón nằm ngoài `[2024-01-01, 2026-01-01)` |
| **`dds.fact_taxi_trip`** | **89.892.258** | **Khớp:** `89.892.322 − 5 − 59 = 89.892.258` |
| 7 Dimension + Hình học | `733` / `1.441` / `266` / `5` / `8` / `8` / `73` / `263` | Khớp 100% thiết kế mục 4.3 & 5.5 |
| `olap.cube_taxi_trip` | **34.387** | Dòng tổng khớp 100% `fact_taxi_trip` |

## **11.2 Kết quả KPI chính 2024 vs 2025**

| **Chỉ tiêu** | **2024** | **2025** | **Tổng 24 tháng** |
| :--- | ---: | ---: | ---: |
| Số chuyến ghi nhận (Recorded) | 41.169.681 | 48.722.577 | **89.892.258** |
| Số chuyến hợp lệ (Valid) | 39.709.885 | 44.176.450 | **83.886.335** |
| Tổng hành khách (Passenger Eligible) | 48.000.397 | 45.664.145 | **93.664.542** |
| Doanh thu (Revenue Eligible, USD) | 1.145.446.436,05 | 1.303.891.342,09 | **2.449.337.778,14** |
| Doanh thu mỗi chuyến (USD) | 28,7749 | 28,9247 | **28,8545** |
| Tiền âm (Negative Amount, USD) | −17.018.899,63 | −24.809.497,43 | **−41.828.397,06** |
| Tỷ lệ chuyến không hợp lệ (%) | 3,5458% | 9,3306% | **6,6812%** |
| Tỷ lệ Flex Fare (%) | 9,9375% | 23,8327% | **17,4688%** |
| Độ phủ số khách (%) | 89,7264% | 79,4071% | **84,2920%** |

## **11.3 Trả lời chi tiết 14 câu hỏi nghiệp vụ (BQ01–BQ14) và đối chiếu nhánh cũ**

Nguồn: chạy `sql/cau_hoi_nghiep_vu.sql` trên `warehouse/taxi_t3.duckdb` (`docs/tra-loi-nghiep-vu.md`).

- **BQ01 (Số chuyến & hành khách):** **89.892.258** chuyến ghi nhận (**83.886.335** hợp lệ) và **93.664.542** lượt khách. Năm 2025 chuyến tăng **+18,35%** (`41,17M → 48,72M`), nhưng tổng hành khách ghi nhận giảm (`48,00M → 45,66M`) vì độ phủ số khách giảm từ **89,73%** xuống **79,41%** do Flex Fare tăng (TV18). Theo ngày, trung bình **112.485** chuyến/ngày năm 2024 và **133.487** chuyến/ngày năm 2025; cao nhất là **01/11/2025** (`183.035` chuyến), thấp nhất là **25/12/2024** (`54.764` chuyến), đông khách nhất là **14/12/2024** (`193.421` khách).
- **BQ02 (Doanh thu theo borough & Vendor):** Tổng **2.449.337.778,14 USD** (**28,8545 USD/chuyến**). Hai Vendor chính chiếm 99,40%: **VTS (Curb Mobility)** **1.914.798.174 USD** (`29,29 USD/chuyến`), **CMT** **519.799.373 USD** (`27,42 USD/chuyến`); **Helix** (`13,89M`) và **Myle** (`0,85M`) gần như chỉ có ở năm 2025 (năm 2024 mới có `230` chuyến Helix và `2.069` chuyến Myle). Tại một thời điểm, ví dụ 18h ngày 14/05/2025 ở Manhattan: VTS `239.948,18 USD` (`8.164` chuyến), CMT `58.752,64 USD` (`2.132` chuyến); ngày doanh thu cao nhất là **11/12/2025** (`6.053.322,39 USD`).
- **BQ03 (Thanh toán theo borough):** **Credit Card** **68,42%** (`61.506.125`), **Flex Fare** **17,47%** (`15.703.126`), **Cash** **11,34%** (`10.194.405`), **Dispute** `2,10%`, **No Charge** `0,67%`. Ở Brooklyn/Bronx, Flex Fare chiếm tới 38–45% ngay từ 2024.
- **BQ04 (Khung giờ & thứ cao điểm):** Đón cao nhất vào **Afternoon** (`25.470.830`) và **Evening** (`23.387.561`), thấp nhất **Early Morning** (`7.739.019`). Theo thứ: **Thursday** (`13.905.464`) và **Saturday** (`13.767.654`) cao nhất, **Monday** (`11.063.437`) thấp nhất; lượt trả đỉnh vào **Evening Thứ Năm** (`3.856.130`).
- **BQ05 (Nhóm khách × Rate Code × quãng đường):** Lớn nhất là **Solo + Standard + Short (<2 dặm)** (`31.862.223`), tiếp theo **Solo + Standard + Medium** (`14.211.517`) và **Small Group + Standard + Short** (`7.432.601`). Chuyến **JFK** tập trung ở **Very Long (10–100 dặm)** (`1.501.081` Solo, `919.680` Small Group).
- **BQ06 (Top tuyến phổ biến):** Đông nhất là **Upper East Side South → Upper East Side North** (**566.134** chuyến, **0,6749%**), tiếp theo là chiều ngược lại (`484.977`, `0,5781%`). Cả 10 tuyến đứng đầu nằm trong Manhattan.
- **BQ07 (Doanh thu theo borough & zone):** **Manhattan** **1.809,93 triệu USD** (`73,89%`), **Queens** **545,82 triệu USD** (`22,28%`), **Brooklyn** `65,97M` (`2,69%`), **Bronx** `15,72M` (`0,64%`). Top 3 zone: **JFK Airport** (`303,59M`), **LaGuardia Airport** (`171,56M`), **Midtown Center** (`98,53M`).
- **BQ08 (Tip % & tốc độ TB theo Rate Code):** Tốc độ TB **10,9624 mph** (`83.362.063` chuyến): **Nassau/Westchester** (`29,48 mph`), **Newark** (`25,39 mph`), **JFK** (`22,46 mph`), **Standard** (`10,20 mph`). Tip TB theo chuyến **24,9821%** (tổng/tổng **22,0004%** trên `60.524.098` chuyến thẻ): **Standard** `25,81%`, **JFK** `20,03%`, **Null/Unknown (99)** `0,0005%`.
- **BQ09 (Tháng 5 vs tháng 6 từng năm):** Tháng 5 cao hơn ở cả hai năm: **2024** `+6.440.874,86 USD` (`+6,52%`, mỗi ngày `3,40M` vs `3,29M USD`, `E_volume = +5.364.223,84 USD`, `E_amount = +1.076.651,02 USD`, tỷ trọng residual **−7,39%**); **2025** `+5.520.435,56 USD` (`+4,71%`, mỗi ngày `3,96M` vs `3,91M USD`, `E_volume = +6.354.493,31 USD`, `E_amount = −834.057,75 USD`, tỷ trọng residual **28,17%**).
- **BQ10 (Doanh thu tăng khi số chuyến gần như không đổi, 12/2024 vs 11/2024):** Số chuyến Revenue Eligible chỉ tăng **0,21%** (`3.515.963` → `3.523.284`) nhưng doanh thu tăng **3,42%** (`+3.442.236,07 USD`). Gần như toàn bộ mức tăng đến từ tiền mỗi chuyến (`E_amount = +3.232.688,78 USD`; `E_volume = +209.547,29 USD`). Doanh thu mỗi chuyến tăng từ `28,62` lên `29,54 USD` (`ΔA = +0,9175 USD`), chủ yếu do **cước (`fare`: +0,6656 USD)** và **tip (+0,1630)**; góp phần nhỏ là **extra (+0,0516)**, **congestion (+0,0259)**, **tolls (+0,0216)**. `residual` là `−0,0054 USD`, chỉ chiếm **−0,59%** trong `ΔA`, nên cách giải thích theo từng khoản là đáng tin.
- **BQ11 (MoM & YoY):** Doanh thu 2025 tăng **YoY dương cả 12 tháng** (`+5,78%` T11 đến `+27,74%` T12; riêng `06/2025` đạt **`+18,68% YoY`**, **`−4,50% MoM`**). Từ `01/2025` thêm phí **CBD** TB `0,49–0,56 USD/chuyến` (TV17), độ phủ doanh thu giảm từ ~96–97% xuống ~89–94% (riêng `12/2025` đạt `97,64%`).
- **BQ12 (Phân bố bản đồ):** **89.643.014** lượt đón (**99,72%**) và **88.656.699** lượt trả trên 263 zone có hình. Điểm nóng đón khách: **JFK Airport** (`4.052.439`), **Upper East Side South** (`4.040.998`), **Midtown Center** (`4.004.359`). Ngoài bản đồ (zone 264, 265): **249.244** lượt đón, **675.745** lượt trả (`Drop-off Eligible`).
- **BQ13 (Doanh thu borough theo tháng & giờ):** Đạt đỉnh giờ tan tầm **17h (`174,11M`)**, **18h (`173,70M`)**, **16h (`165,74M`)** rồi giảm mạnh sau 22h. Manhattan chiếm 69,1% (`08/2025`) đến 76,8% (`02/2025`) mỗi tháng, phần lớn phần còn lại từ hai sân bay ở Queens.
- **BQ14 (Chuyến không đủ điều kiện KPI & nguyên nhân):** **6.005.923** chuyến không thuộc tập Valid (**6,6812%**), tăng từ **3,5458%** năm 2024 lên **9,3306%** năm 2025. Lý do bị loại, theo đúng điều kiện của tập Valid (một chuyến có thể vướng nhiều lý do nên không cộng lại): **tiền không hợp lệ** (`fare_amount` âm hoặc `total_amount` ≤ 0) **3.599.341** chuyến (59,93% số chuyến bị loại); **quãng đường ≤ 0** **2.179.260** chuyến (36,29%); **thời lượng ≤ 0 hoặc trên 24 giờ** **560.396** chuyến (9,33%, riêng năm 2025 là 546.656); **quãng đường trên 100 dặm** **4.483** chuyến (0,07%). **Flex Fare không phải điều kiện loại**, nhưng chuyến Flex bị loại nhiều hơn hẳn: **20,12%** so với **3,84%** ở chuyến thường, chiếm 3.160.182 chuyến (52,62%) số bị loại; tỷ lệ Flex tăng từ 9,94% lên 23,83% vì vậy đi kèm với mức tăng của năm 2025. Tách biệt với tập Valid, có **32.929.089** chuyến mang ít nhất một cờ lỗi (2025: 20.038.028), phần lớn do thiếu số khách hoặc phụ phí ở 15.703.126 chuyến Flex và do `total_amount` lệch tổng thành phần (15.497.906 chuyến, 20,89% số dòng xét được); phần lớn các chuyến này vẫn hợp lệ.

**Đối chiếu với nhánh cũ `t2-merge-main`:** Khớp **100%** (từng dòng và từng cent) ở mọi KPI cốt lõi (`89.892.258` ghi nhận, `83.886.335` hợp lệ, `93.664.542` hành khách, `2.449.337.778,14 USD` doanh thu, `−41.828.397,06 USD` tiền âm, BQ09, phân rã 06/2025 so với 05/2025, BQ11, Manhattan 2025, tốc độ TB). Chỉ có 2 khác biệt nhỏ đã giải thích rõ:
1. **Tip % TB theo chuyến (BQ08):** `24,9821%` vs `24,9820%` (lệch `0,0001` điểm %) do `clean_stage` làm tròn `tip_percentage` 2 chữ số thập phân trước khi lấy trung bình.
2. **Số chuyến có vấn đề năm 2025 (BQ14):** `20.038.028` vs `20.041.656` (lệch `−3.628` dòng) do bản `t3` chỉ tính `trip_speed_mph` khi `60 ≤ D ≤ 86.400` và `d ≥ 0,1` theo đúng mục 6.6 nên các chuyến quá ngắn không bị gắn `is_speed_outlier = 1`.

## **11.4 Kết luận, hạn chế và hướng phát triển**

**Kết quả đạt được:**
- Thiết kế và triển khai thành công hệ thống BI hoàn chỉnh từ **Source → Staging → DDS → OLAP → Power BI** theo chuẩn khung lý thuyết môn BI (Kimball, Single DDS, Star Schema, SCD 0/1, Data Firewall, 7 loại Metadata, các phép toán OLAP).
- Nạp sạch và đối soát chính xác 100% toàn bộ **89.892.322** bản ghi Yellow Taxi 24 tháng (`01/2024–12/2025`) trong giới hạn phần cứng **2 GB RAM DuckDB**.
- Pipeline **17 block Mage AI** vận hành an toàn với `LSET`/`CET`, SHA-256 phát hiện file đăng lại, transaction rollback, **57 `dbt test`** tự động và đã qua kiểm chứng gây lỗi – phục hồi thực tế.
- Tầng OLAP Cube nén dữ liệu ~90 triệu dòng còn **34.387 dòng (2,2 MB)** mà không mất độ chính xác; cùng 5 bảng tổng hợp nhỏ `pbi_*`, dashboard có biểu đồ cho cả **14 câu hỏi `BQ01–BQ14`**.

**Hạn chế còn tồn tại:**
- Chưa thu thập *Usage Metadata* (do chạy Power BI Desktop cục bộ).
- Doanh thu theo Vendor (BQ02) mới xuống tới cấp borough, chưa tách theo từng zone × Vendor trên dashboard.
- Chưa triển khai Level 3 *Full Reproducibility* (immutable versioned raw + Time Travel / Iceberg) và *File-level State Machine*.
- Dữ liệu gốc TLC không có chi phí, lộ trình GPS và giải thích chính thức cho các khoản tiền âm / lệch `total_amount`.

**Hướng phát triển:**
- Bổ sung Shape Map TopoJSON từ `dim_location_geometry` để tô màu theo ranh giới zone thay cho map chấm tròn.
- Mở rộng sang dữ liệu Green Taxi / FHV (High Volume For-Hire Vehicle) theo mô hình **Galaxy Schema** chia sẻ các conformed dimension (`dim_date`, `dim_time`, `dim_location`).
- Nâng cấp tầng lưu trữ sang **Iceberg/Delta + File-level State Machine** nếu quy mô vượt hàng trăm file/lô và triển khai Power BI Service để thu thập *Usage Metadata*.
