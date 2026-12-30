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

> **Ghi chú:** Nội dung file này chép từ Google Docs *Đồ án Taxi*, tab `Final_v2`. Ảnh dashboard (Hình 5–9) sẽ được chèn trên Google Docs.

---

## Mục lục

- **1 Tổng quan đề tài và khung kiến trúc BI**
  - 1.1 Bối cảnh
  - 1.2 Đối tượng sử dụng
  - 1.3 Phạm vi và giới hạn
  - 1.4 Yêu cầu hệ thống
  - 1.5 Khung kiến trúc BI
- **2 Câu hỏi nghiệp vụ và KPI**
  - 2.1 Câu hỏi nghiệp vụ
  - 2.2 Định nghĩa doanh thu
  - 2.3 Quy tắc thời gian và địa lý
- **3 Dữ liệu nguồn và khảo sát dữ liệu (Data Profiling)**
  - 3.1 Các bảng nguồn
  - 3.2 Phát hiện chính và cách xử lý
  - 3.3 Ảnh hưởng đến thiết kế (bảng truy vết TV01–TV18)
- **4 Quy trình nghiệp vụ và độ chi tiết của dữ liệu (Grain)**
  - 4.1 Quy trình nghiệp vụ
  - 4.2 Độ chi tiết của bảng Fact
  - 4.3 Độ chi tiết của các bảng chiều
  - 4.4 Định danh và xử lý trùng
  - 4.5 Các cột đánh dấu chất lượng
  - 4.6 Các tập chuyến dùng để tính KPI
- **5 Bảng chiều, phân cấp và cách xử lý thay đổi (SCD)**
  - 5.1 Danh sách bảng chiều và phân cấp
  - 5.2 Bảng Date
  - 5.3 Bảng Time
  - 5.4 Bảng Location
  - 5.5 Bảng hình dạng vùng (dim_location_geometry)
  - 5.6 Bảng Vendor, Rate Code và Payment Type
  - 5.7 Bảng Trip Profile
  - 5.8 Quản lý khóa và chiến lược SCD
- **6 Thiết kế kho dữ liệu: mô hình ngôi sao (Star Schema) và KPI**
  - 6.1 Mô hình ngôi sao
  - 6.2 Các cột của bảng Fact
  - 6.3 Phân loại số đo (Measure)
  - 6.4 Mỗi câu hỏi dùng bảng chiều và thao tác OLAP nào
  - 6.5 Công thức KPI
  - 6.6 Cách tính thời lượng, tốc độ và tiền boa
  - 6.7 Tuyến phổ biến
  - 6.8 So sánh theo tháng (MoM) và theo năm (YoY)
  - 6.9 Phân rã biến động doanh thu
- **7 Kiến trúc kho dữ liệu và Luồng dữ liệu**
  - 7.1 Luồng dữ liệu tổng thể
  - 7.2 Các khu vực trong kho dữ liệu
  - 7.3 Đặc điểm của kho dữ liệu
- **8 Thiết kế và triển khai Pipeline ETL**
  - 8.1 Các bước của pipeline
  - 8.2 Chọn file cần nạp
  - 8.3 Làm sạch dữ liệu
  - 8.4 Nạp vào kho và xử lý khi lỗi
  - 8.5 Ví dụ: đường đi của một chuyến
  - 8.6 Phần chưa làm
- **9 Chất lượng dữ liệu (Data Quality) và Metadata**
  - 9.1 Kiểm soát chất lượng dữ liệu
  - 9.2 Kiểm thử
  - 9.3 Metadata
- **10 Bảng tổng hợp (OLAP Cube) và dashboard Power BI**
  - 10.1 Bảng tổng hợp cube_taxi_trip
  - 10.2 Ví dụ các thao tác OLAP
  - 10.3 Dữ liệu cho Power BI
  - 10.4 Dashboard
- **11 Kết quả và kết luận**
  - 11.1 Đối chiếu số dòng
  - 11.2 Các chỉ tiêu chính
  - 11.3 Trả lời 14 câu hỏi nghiệp vụ
  - 11.4 Kết luận

---

# 1 Tổng quan đề tài và khung kiến trúc BI

## 1.1 Bối cảnh

Yellow Taxi là loại taxi quen thuộc ở New York. Cơ quan quản lý taxi của thành phố (NYC Taxi and Limousine Commission, viết tắt là TLC) công bố dữ liệu của từng chuyến đi, gồm thời gian, điểm đón, điểm trả, số hành khách, quãng đường, giá cước, phụ phí và hình thức thanh toán.

Mỗi năm có hàng chục triệu chuyến. Các nhà cung cấp (Vendor) ghi dữ liệu không giống nhau, và cấu trúc file cũng thay đổi theo năm. Ví dụ, phí vào khu trung tâm (cột `cbd_congestion_fee`) chỉ có từ năm 2025. Vì vậy, nhóm xây dựng một kho dữ liệu, quy trình nạp dữ liệu tự động (ETL), khối dữ liệu tổng hợp (OLAP) và dashboard để phân tích số chuyến, doanh thu và nhu cầu đi lại. Chất lượng dữ liệu được kiểm tra trong mỗi lần nạp.

## 1.2 Đối tượng sử dụng

| Đối tượng | Nhu cầu |
|---|---|
| Quản lý vận tải | Theo dõi số chuyến, doanh thu và mức tăng trưởng |
| Chuyên viên phân tích | Tìm lý do doanh thu tăng giảm so với tháng trước (MoM) và cùng kỳ năm trước (YoY), xem cơ cấu giá cước |
| Chuyên viên quy hoạch | Tìm khu vực đông khách, giờ cao điểm và tuyến phổ biến |
| Chuyên viên chất lượng dữ liệu | Theo dõi dữ liệu thiếu, bất thường hoặc sai lệch theo nhà cung cấp |

## 1.3 Phạm vi và giới hạn

Phạm vi: Nhóm dùng 24 file Parquet từ tháng 01/2024 đến 12/2025 (89.892.322 bản ghi, 1.452,4 MB), danh mục vùng taxi (Taxi Zones Lookup, file CSV, 265 dòng) và ranh giới vùng taxi (Taxi Zones Boundary, Shapefile, 263 hình). Khi có tháng mới, hệ thống chỉ nạp thêm tháng đó (Incremental Load, dùng hai mốc LSET và CET), và bảng `dim_date` có thể kéo dài thêm.

Giới hạn dữ liệu:

- Dữ liệu không có mã hành khách, tài xế hay xe, nên số hành khách là số lượt, không phải số người khác nhau.
- Mã nhà cung cấp (VendorID) chỉ đơn vị cung cấp thiết bị trên xe, không phải hãng taxi.
- Dữ liệu không có chi phí nên không tính được lợi nhuận.
- Tiền boa (Tip) trả bằng tiền mặt không được ghi đầy đủ. Tổng tiền của chuyến cũng không phải doanh thu thuần.
- Tuyến đi chỉ là cặp vùng đón và vùng trả, không phải lộ trình GPS.
- TLC chưa giải thích rõ các khoản tiền âm và phụ phí. Nhóm giữ nguyên giá trị thiếu, không tự điền 0.

## 1.4 Yêu cầu hệ thống

| Nhóm yêu cầu | Nội dung |
|---|---|
| Phân tích | Số chuyến, hành khách, doanh thu, tốc độ, quãng đường, thanh toán; so sánh theo tháng và theo năm; tìm nguyên nhân doanh thu thay đổi |
| OLAP | Lọc theo thời gian, địa lý, nhà cung cấp, biểu giá (Rate Code) và hình thức thanh toán (Payment Type); xem chi tiết (drill-down), xem tổng hợp (roll-up), lọc theo một hoặc nhiều chiều (slice & dice), xoay bảng (pivot) |
| ETL | Nạp toàn bộ (Full Load), nạp thêm theo tháng, phát hiện file được đăng lại, chạy lại không sinh dòng trùng |
| Chất lượng | Kiểm tra khóa, độ chi tiết của bảng (grain), khoảng giá trị hợp lệ; đối chiếu số dòng ở từng tầng |
| Truy vết | Lưu thông tin từng file và từng lần nạp (batch), mã SHA-256 để nhận biết file thay đổi, phiên bản quy tắc (`rule_version`) và nhật ký kiểm thử |
| Công cụ | Python, DuckDB, GeoPandas, Mage AI, dbt Core, Power BI Desktop |

## 1.5 Khung kiến trúc BI

### 1.5.1 Mục tiêu và 4 thành phần của hệ thống BI

Hệ thống BI (Business Intelligence) thu thập dữ liệu và chuyển thành thông tin giúp người dùng phân tích và ra quyết định. Đồ án có đủ 4 thành phần:

| Thành phần BI | Trong đồ án |
|---|---|
| Kho dữ liệu (Data Warehouse) | Kho DuckDB lưu dữ liệu gốc, dữ liệu đã làm sạch, dữ liệu tổng hợp và nhật ký các lần nạp |
| Phân tích nghiệp vụ (Business Analytics) | Các câu truy vấn trả lời BQ01–BQ14, khối dữ liệu tổng hợp và các công thức giải thích biến động doanh thu |
| Quản lý hiệu quả hoạt động (Business Performance Management) | Bộ chỉ số KPI cho BQ01–BQ14, gồm tăng trưởng theo tháng và theo năm, tỷ lệ chuyến có số khách và tỷ lệ chuyến không hợp lệ |
| Giao diện người dùng (User Interface) | Dashboard Power BI 5 trang |

### 1.5.2 Khung BI theo 3 lớp và 4 tầng công nghệ

- Kiến trúc thông tin (Information Architecture):
  - Phân tích gì (What)? Số chuyến, doanh thu, giờ và vùng đón – trả, tuyến phổ biến, chất lượng dữ liệu.
  - Ai dùng (Who)? 4 nhóm người dùng ở mục 1.2.
  - Dữ liệu ở đâu (Where)? File của TLC được làm sạch và lưu trong kho DuckDB, sau đó xuất ra file Parquet cho Power BI.
  - Vì sao cần BI (Why)? Dữ liệu có gần 90 triệu dòng và mỗi nhà cung cấp ghi một kiểu. Tỷ lệ chuyến giá linh hoạt (Flex Fare), nhóm thường thiếu dữ liệu, tăng từ 9,94% năm 2024 lên 23,83% năm 2025.
- Kiến trúc dữ liệu (Data Architecture): Dữ liệu đi một chiều: Source → Staging → DDS → OLAP → Power BI. File nguồn không bị sửa. Người dùng chỉ đọc hai schema dds và olap.
- Kiến trúc công nghệ và sản phẩm (Technology & Product Architecture): gồm 4 tầng như Hình 1.

![Kiến trúc công nghệ 4 tầng](hinh/Hinh-1-kien-truc-4-tang.png)

*Hình 1: Kiến trúc công nghệ 4 tầng.*

# 2 Câu hỏi nghiệp vụ và KPI

## 2.1 Câu hỏi nghiệp vụ

Các câu hỏi lấy từ phần yêu cầu cơ bản và nâng cao của đề bài. Mỗi câu có một mã BQ, dùng chung cho cả báo cáo và dashboard để dễ tra cứu.

| Mã | Câu hỏi | KPI | Xem theo |
|---|---|---|---|
| BQ01 | Có bao nhiêu chuyến và bao nhiêu hành khách theo ngày, tháng, năm? | Số chuyến, số hành khách | Ngày, tháng, năm |
| BQ02 | Doanh thu của từng quận (Borough), vùng (Zone) và nhà cung cấp (Vendor: CMT, VTS) theo giờ, ngày, tháng, năm là bao nhiêu? | Doanh thu, doanh thu mỗi chuyến | Quận, vùng, nhà cung cấp, giờ, ngày, tháng, năm |
| BQ03 | Mỗi tháng, từng quận có bao nhiêu chuyến theo mỗi hình thức thanh toán (Payment Type)? | Số chuyến, tỷ trọng từng hình thức | Hình thức thanh toán, quận, tháng |
| BQ04 | Khách đón và trả nhiều nhất vào khung giờ, thứ và tháng nào? | Số lượt đón, số lượt trả | Khung giờ, thứ, tháng |
| BQ05 | Số chuyến của từng nhóm khách (1, 2–4, từ 5 người) thay đổi thế nào theo biểu giá (Rate Code) và quãng đường? | Số chuyến | Nhóm khách, biểu giá, nhóm quãng đường |
| BQ06 | Những tuyến nào (vùng đón → vùng trả) có nhiều chuyến nhất? | Số chuyến và tỷ trọng của tuyến | Vùng đón, vùng trả |
| BQ07 | Tổng doanh thu của từng quận và từng vùng là bao nhiêu? | Doanh thu | Quận, vùng |
| BQ08 | Tỷ lệ tiền boa (Tip) và tốc độ trung bình khác nhau thế nào giữa các biểu giá? | Tiền boa trung bình (%), tốc độ trung bình | Biểu giá |
| BQ09 | Trong mỗi năm, doanh thu tháng 5 cao hay thấp hơn tháng 6? Vì sao? | Doanh thu, doanh thu mỗi ngày, mức thay đổi | Tháng, nhà cung cấp, vùng, biểu giá |
| BQ10 | Khi doanh thu tăng mà số chuyến gần như không đổi, khoản nào làm doanh thu mỗi chuyến tăng? | Phần tăng do số chuyến, phần tăng do tiền mỗi chuyến | Giá cước, tiền boa, phụ phí, biểu giá |
| BQ11 | Doanh thu và số chuyến thay đổi thế nào so với tháng trước và cùng kỳ năm trước? | Tăng trưởng theo tháng (MoM), theo năm (YoY) | Tháng, năm |
| BQ12 | Lượt đón và lượt trả phân bố ra sao trên bản đồ? | Số lượt đón, số lượt trả | Vùng trên bản đồ |
| BQ13 | Doanh thu của từng quận thay đổi thế nào theo tháng và theo giờ trong ngày? | Doanh thu | Quận, tháng, giờ |
| BQ14 | Có bao nhiêu chuyến không đủ điều kiện tính KPI, và vì sao? | Tỷ lệ chuyến không hợp lệ | Nhà cung cấp, tháng, lý do |

## 2.2 Định nghĩa doanh thu

Cột `total_amount` là tổng tiền của chuyến, đã gồm thuế, phí cầu đường và tiền boa. Dữ liệu cũng không có chi phí. Vì vậy, doanh thu trong báo cáo là tổng số tiền khách trả, không phải doanh thu thuần. Nhóm dùng 4 chỉ tiêu:

| Chỉ tiêu | Định nghĩa |
|---|---|
| Tổng tiền ghi nhận (Recorded Transaction Amount) | Tổng `total_amount` của mọi chuyến trong bảng Fact, giữ cả số âm |
| Doanh thu (Revenue) | Tổng `total_amount` của các chuyến đủ điều kiện tính doanh thu (Revenue Eligible, mục 4.6) |
| Doanh thu mỗi chuyến (Revenue per Trip) | Doanh thu chia cho số chuyến đủ điều kiện tính doanh thu |
| Tiền âm (Negative Amount) | Tổng các giá trị `total_amount` âm, báo cáo riêng. Nhóm không gọi đây là tiền hoàn lại vì TLC chưa xác nhận (TV05) |

Khi tính doanh thu, nhóm theo các quy tắc sau:

- **Dùng tổng tiền có sẵn trong nguồn, không tự cộng lại.** Có 28.848.843 dòng (32,09%) mà tổng tiền khác tổng các khoản thành phần. Phần lệch được lưu ở cột `amount_residual` (TV08).
- **Không tính doanh thu cho chuyến không thu tiền (No Charge) và chuyến tranh chấp (Dispute).** Các chuyến này vẫn nằm trong tổng tiền ghi nhận và trong số chuyến của BQ03 (TV06).
- **Không loại chuyến chỉ vì quãng đường bằng 0 hoặc âm (TV07).** Dữ liệu nguồn có 2.049.664 dòng như vậy nhưng vẫn có tiền, trong đó 1.705.185 dòng đủ điều kiện tính doanh thu, tổng 58,58 triệu USD. Các dòng này được tính vào doanh thu, nhưng không tính vào số chuyến hợp lệ, quãng đường và tốc độ.
- **Cẩn thận khi so sánh các nhà cung cấp.** CMT (VendorID 1) thường không cộng một số phụ phí vào tổng tiền, nên doanh thu của CMT có thể thấp hơn thực tế (mục 3.2).

## 2.3 Quy tắc thời gian và địa lý

Số chuyến và doanh thu tính theo giờ đón và vùng đón. Ví dụ, chuyến từ Queens đến Manhattan được tính cho Queens. Riêng số lượt trả (Drop-off Count) tính theo giờ trả và vùng trả.

Không cộng lượt đón với lượt trả, vì như vậy mỗi chuyến bị đếm hai lần. Dashboard ghi rõ đang xem theo lượt đón hay lượt trả.

# 3 Dữ liệu nguồn và khảo sát dữ liệu (Data Profiling)

## 3.1 Các bảng nguồn

| Nguồn | Định dạng | Quy mô | Nội dung | Dùng làm |
|---|---|---|---|---|
| Yellow Taxi 2024 | Parquet (12 file) | 41.169.720 dòng | Mỗi dòng là một chuyến taxi | Bảng Fact |
| Yellow Taxi 2025 | Parquet (12 file) | 48.722.602 dòng | Như trên | Bảng Fact |
| Taxi Zones Lookup | CSV | 265 dòng | Mã vùng, tên vùng, tên quận | Bảng chiều Location |
| Taxi Zones Boundary | Shapefile | 263 hình | Ranh giới từng vùng | Bảng hình học, bản đồ |

Tổng cộng có 89.892.322 chuyến, 24 file Parquet nặng 1.452,4 MB. File nhỏ nhất là tháng 01/2024 (47,6 MB, 2.964.624 dòng), lớn nhất là tháng 05/2025 (74,2 MB, 4.591.845 dòng).

Các nguồn liên quan với nhau như sau:

- **Chuyến đi và bảng tra cứu vùng (Lookup):** nối qua PULocationID (vùng đón) và DOLocationID (vùng trả). Mọi mã vùng trong dữ liệu chuyến đi đều có trong bảng tra cứu.
- **Bảng tra cứu và ranh giới vùng (Boundary):** nối qua LocationID. Mỗi mã từ 1 đến 263 có đúng một hình, mã 264 và 265 không có hình. Nhóm không nối theo tên vùng vì tên bị trùng: "Corona" dùng cho mã 56 và 57, "Governor's Island/Ellis Island/Liberty Island" dùng cho mã 103, 104 và 105.
- **Cột `cbd_congestion_fee`:** chỉ có trong các file năm 2025. Đây là phí cho mỗi chuyến vào khu vực thu phí ùn tắc của MTA (Congestion Relief Zone), áp dụng từ 05/01/2025. Khi gộp 24 file, cột này để trống (NULL) ở các file năm 2024. Cột đánh dấu (Flag) `is_cbd_applicable` cho biết chuyến có nằm trong thời gian thu phí hay không (TV17).

## 3.2 Phát hiện chính và cách xử lý

Cột Xử lý ghi mã quy tắc, xem chi tiết ở mục 3.3.

| Nhóm | Phát hiện | Số dòng | Xử lý |
|---|---|---|---|
| Dữ liệu thiếu | 5 cột cùng trống (`passenger_count`, RatecodeID, `store_and_fwd_flag`, `congestion_surcharge`, `Airport_fee`), đúng ở các chuyến giá linh hoạt (Flex Fare) | 15.703.126 (17,47%) | Giữ, không điền giá trị thay thế (TV13) |
|  | Số khách bằng 0, trống hoặc lớn hơn 6 | 16.364.972 (18,2%) | Xếp vào nhóm không rõ (Unknown) (TV12) |
| Mã nguồn | Mã biểu giá 99 (TLC ghi là "Null/unknown") | 1.271.371 | Giữ thành một dòng riêng trong bảng chiều Rate Code (TV14) |
|  | Hình thức thanh toán 5 (Unknown) | 7 | Giữ thành một dòng riêng trong bảng chiều Payment Type (TV14) |
| Tiền | Tổng tiền khác tổng các khoản thành phần | 28.848.843 (32,09%) | Giữ số gốc, lưu phần lệch (Residual) (TV08) |
|  | Giá cước (`fare_amount`) âm | 3.579.644 (3,98%) | Đánh dấu, không đổi dấu âm (TV05) |
| Quãng đường, thời gian | Quãng đường bằng 0 hoặc âm | 2.179.263 (2,42%) | Không tính là chuyến hợp lệ (Valid) (TV07) |
|  | Quãng đường bằng 0 hoặc âm nhưng tổng tiền lớn hơn 0 | 2.049.664 | Vẫn có thể tính doanh thu (TV07) |
|  | Quãng đường trên 100 dặm | 4.483 | Xếp vào nhóm bất thường (Outlier) (TV09) |
|  | Tốc độ trên 80 dặm/giờ | 26.945 | Không dùng để tính tốc độ (TV10) |
|  | Giờ trả trước giờ đón | 3.810 | Không tính thời lượng và tốc độ (TV10) |
|  | Giờ đón ngoài 2024–2025 | 59 | Không đưa vào bảng Fact (TV03) |
| Trùng lặp | Trùng 7 cột (nhà cung cấp, giờ đón, giờ trả, vùng đón, vùng trả, giá cước, tổng tiền) nhưng khác ở cột khác | 22 dòng (11 cặp) | Giữ và đánh dấu (TV02) |
|  | Trùng toàn bộ mọi cột | 5 | Chỉ giữ một dòng (TV01) |
| Vùng địa lý | Vùng 264, 265 không có hình trên bản đồ | 249.244 lượt đón, 694.524 lượt trả\* | Báo cáo riêng là "ngoài bản đồ" (TV15) |

\*694.524 là số lượt trả trong dữ liệu nguồn. Bảng Fact còn 694.519 lượt. BQ12 dùng 675.745 lượt, vì chỉ tính chuyến có giờ trả sau giờ đón (mục 4.6).

Một số điểm cần lưu ý:

- **Các lỗi có thể nằm trên cùng một dòng**, nên không cộng các dòng trong bảng để ra tổng số dòng lỗi. Có 5.468.851 dòng (6,08%) gặp ít nhất một lỗi sau: quãng đường bằng 0 hoặc âm, giá cước âm, tổng tiền bằng 0 hoặc âm.
- **Phần lệch của tổng tiền đến từ hai nhóm.** Nhóm thứ nhất có 15.498.060 dòng không phải giá linh hoạt, trong đó 97,5% là của CMT. Tổng tiền của các dòng này thường thiếu phụ phí ùn tắc, phí CBD hoặc phí sân bay, chủ yếu từ 1,75 đến 5,00 USD. Nhóm thứ hai có 13.350.783 dòng giá linh hoạt. Cột `congestion_surcharge` của chúng bị trống nhưng tổng tiền vẫn gồm khoản này, nên 84,4% số dòng lệch đúng 2,50 USD.
- **Quãng đường trung bình tăng do vài giá trị quá lớn.** Số thô tăng từ 4,98 lên 6,84 dặm. Khi bỏ các chuyến trên 100 dặm, mức tăng chỉ từ 3,36 lên 3,40 dặm.
- **Năm 2025 thiếu dữ liệu nhiều hơn năm 2024.** Tỷ lệ chuyến giá linh hoạt tăng từ 9,94% lên 23,83%, nên số khách và phụ phí bị trống nhiều hơn. Khi so sánh hai năm phải ghi kèm tỷ lệ chuyến có dữ liệu (TV18).

## 3.3 Ảnh hưởng đến thiết kế (bảng truy vết TV01–TV18)

Tầng Staging giữ nguyên toàn bộ dữ liệu gốc. Tầng DDS giữ mọi chuyến có giờ đón trong 2024–2025, chỉ bỏ các dòng trùng hoàn toàn. Dòng có lỗi được đánh dấu chứ không bị xóa, và mỗi KPI chỉ dùng các dòng đủ điều kiện (mục 4.6). Nhờ vậy dữ liệu không bị mất và vẫn đối chiếu được với nguồn.

Cột Bước cho biết quy tắc ảnh hưởng đến phần nào của thiết kế: độ chi tiết (Grain), bảng chiều (Dimensions), bảng Fact (Facts) hay cách tính KPI (Measures).

| Mã | Phát hiện | BQ | Quyết định thiết kế | Bước | Mục |
|---|---|---|---|---|---|
| TV01 | Trùng toàn bộ mọi cột: 5 dòng | BQ01, BQ06, BQ07 | Giữ dòng đứng trước trong file. Dòng còn lại không vào bảng Fact và được ghi vào `duplicate_log` | Grain | 4.2, 4.4 |
| TV02 | Trùng 7 cột nhưng khác cột khác: 11 cặp, 22 dòng | BQ01, BQ14 | Giữ tất cả và đánh dấu ở cột `is_suspected_duplicate`, vì hai chuyến khác nhau vẫn có thể trùng 7 cột này | Grain, Facts | 4.4, 4.5 |
| TV03 | Giờ đón ngoài 2024–2025: 59 dòng | BQ01, BQ11 | Không vào bảng Fact, vẫn giữ ở Staging để đối chiếu | Grain | 4.2 |
| TV04 | Lỗi quãng đường hoặc tiền: 5.468.851 dòng (6,08%) | Tất cả | Giữ trong bảng Fact và đánh dấu. Mỗi KPI chỉ dùng các dòng đủ điều kiện | Grain, Measures | 4.2, 4.6 |
| TV05 | Giá cước âm: 3.579.644 dòng; có cả tổng tiền âm | BQ02, BQ07, BQ09, BQ10 | Chỉ tính doanh thu khi 0 &lt; `total_amount` ≤ 1.000 USD và 0 ≤ `fare_amount` ≤ 1.000 USD. Tiền âm báo cáo riêng | Measures | 2.2, 4.6 |
| TV06 | Chuyến không thu tiền (No Charge) và chuyến tranh chấp (Dispute) | BQ02, BQ07, BQ09 | Không tính doanh thu, nhưng vẫn nằm trong tổng tiền ghi nhận và số chuyến của BQ03 | Measures | 2.2, 4.6 |
| TV07 | Quãng đường bằng 0 hoặc âm: 2.179.263 dòng (2.049.664 dòng có tổng tiền lớn hơn 0) | BQ02, BQ06, BQ07 | Không phải chuyến hợp lệ, nhưng vẫn tính doanh thu nếu đủ các điều kiện về tiền | Measures | 2.2, 4.6 |
| TV08 | Tổng tiền khác tổng các khoản: 28.848.843 dòng (32,09%) | BQ10 | Dùng `total_amount` gốc, lưu thêm `known_component_sum` và `amount_residual`. Khi giải thích doanh thu, ghi kèm tỷ trọng phần lệch của từng kỳ | Facts, Measures | 2.2, 6.2, 6.9 |
| TV09 | Quãng đường trên 100 dặm: 4.483 dòng | BQ05 | Chuyến hợp lệ phải có quãng đường trên 0 và không quá 100 dặm. Chuyến dài hơn xếp vào nhóm Outlier | Dimensions, Measures | 4.6, 5.7 |
| TV10 | Tốc độ trên 80 dặm/giờ: 26.945 dòng; giờ trả trước giờ đón: 3.810 dòng | BQ08 | Chỉ tính tốc độ cho chuyến hợp lệ, dài từ 60 giây và 0,1 dặm trở lên, tốc độ không quá 80 dặm/giờ | Measures | 4.6, 6.6 |
| TV11 | Tiền boa trả bằng tiền mặt không được ghi đầy đủ; có giá cước âm hoặc bằng 0 | BQ08 | Chỉ tính tỷ lệ tiền boa cho chuyến hợp lệ trả bằng thẻ, giá cước từ 3 USD, tiền boa không âm | Measures | 4.6, 6.6 |
| TV12 | Số khách bằng 0, trống hoặc lớn hơn 6: 16.364.972 dòng | BQ01, BQ05 | Chỉ tính số khách cho chuyến hợp lệ có 1–6 khách. Nhóm "từ 5 người" gồm 5–6 khách, trên 6 xếp vào Unknown | Dimensions, Measures | 4.6, 5.7 |
| TV13 | 5 cột cùng trống ở chuyến giá linh hoạt: 15.703.126 dòng | BQ03, BQ05, BQ08 | Không điền giá trị thay thế. Giá trị trống được nối vào khóa 0 (Missing) | Dimensions | 4.3, 5.6, 5.8 |
| TV14 | Mã có nghĩa "không rõ": biểu giá 99, hình thức thanh toán 5, vùng 264 | BQ03, BQ05, BQ08 | Mỗi mã có khóa riêng, không dùng khóa 0. Hình thức thanh toán 0 (Flex Fare) cũng là giá trị hợp lệ | Dimensions | 5.4, 5.6, 5.8 |
| TV15 | Vùng 264, 265 không có hình; một số tên vùng bị trùng | BQ12 | Đặt `has_geometry` = 0 và báo cáo riêng là "ngoài bản đồ". Luôn nối theo LocationID | Dimensions | 4.6, 5.4, 5.5 |
| TV16 | Một dòng có thể có nhiều lỗi | BQ14 | Mỗi lỗi có một cột đánh dấu riêng. `quality_issue_count` là số lỗi của dòng | Facts | 4.5, 6.2 |
| TV17 | `cbd_congestion_fee` chỉ có trong file năm 2025 | BQ10, BQ11 | Để trống (NULL) với các file năm 2024. `is_cbd_applicable` = 1 từ 05/01/2025. Khi cộng các khoản, giá trị trống tính là 0. So sánh theo năm phải tách riêng phí CBD | Facts, Measures | 3.1, 6.2, 6.8 |
| TV18 | Tỷ lệ chuyến giá linh hoạt tăng từ 9,94% lên 23,83% | BQ11 | So sánh hai năm phải ghi kèm tỷ lệ chuyến có số khách và tỷ lệ chuyến tính được doanh thu | Measures | 6.5, 6.8 |

Các ngưỡng trong bảng là phiên bản 1 của bộ quy tắc (`rule_version` = 1). Nếu sau này đổi quy tắc, mã TV giữ nguyên và số phiên bản tăng lên.

Nhóm phân biệt hai loại giá trị thiếu (Missing Value):

- **Thiếu cả cột (Schema-level missing):** file năm 2024 không có cột `cbd_congestion_fee` vì khi đó chưa thu phí. Khi nạp, hệ thống thêm cột này với giá trị trống để mọi file có cùng 20 cột. Đây không phải lỗi dữ liệu. Danh sách cột gốc của từng file được lưu trong bảng `audit.source_manifest`, chỉ 24 dòng cho 24 file.
- **Thiếu ở từng dòng (Row-level missing):** file có cột nhưng một số dòng bị trống. Ví dụ là 5 cột trống ở các chuyến giá linh hoạt (TV13). Đây là thiếu dữ liệu thật, được đánh dấu bằng cột `is_fee_component_missing`.

Cột `is_cbd_applicable` phải lưu theo từng chuyến, không lưu theo file. Lý do là trong cùng file tháng 01/2025, chuyến ngày 01–04/01 chưa thuộc thời gian thu phí, còn chuyến từ 05/01 thì có.

# 4 Quy trình nghiệp vụ và độ chi tiết của dữ liệu (Grain)

## 4.1 Quy trình nghiệp vụ

Đồ án phân tích các chuyến taxi. Mỗi dòng dữ liệu nguồn ghi lại một chuyến, từ lúc đón đến lúc trả. Ví dụ, ngày 06/01/2024 có một chuyến của VTS đón khách lúc 10:01, trả lúc 10:18, đi 2,93 dặm, chở 1 khách và thu 26,25 USD qua thẻ.

Từ một chuyến như vậy, nhóm tách dữ liệu thành hai phần:

- **Bảng Fact** lưu các con số của chuyến: quãng đường, số khách, thời lượng, tốc độ, giá cước, phụ phí, tiền boa và tổng tiền (mục 6.2).
- **7 bảng chiều** cho biết thông tin đi kèm: chuyến diễn ra khi nào (Date, Time), ở đâu (Location), của nhà cung cấp nào (Vendor), theo biểu giá nào (Rate Code), trả tiền bằng gì (Payment Type) và thuộc nhóm chuyến nào (Trip Profile). Chi tiết ở phần 5.

Cách tách này trả lời được cả 14 câu hỏi. Chẳng hạn, BQ02 lấy tổng tiền trong bảng Fact rồi xem theo Location, Vendor, Date và Time.

## 4.2 Độ chi tiết của bảng Fact

**Một dòng là một chuyến taxi** trong file nguồn, có giờ đón từ 01/01/2024 đến 31/12/2025 (TV03), sau khi bỏ các dòng trùng hoàn toàn (TV01). Dữ liệu do thiết bị trên xe gửi về nên có thể có chuyến hủy hoặc chuyến lỗi. Các chuyến này vẫn được giữ lại để đối chiếu (TV04).

**Vì sao chỉ dùng một bảng Fact?** Mỗi dòng nguồn đã có đủ thời gian, vùng đón và trả, số khách, quãng đường, biểu giá và tiền của cùng một chuyến. Nguồn không có dữ liệu riêng cho từng hành khách hay từng lần thanh toán. Nếu tách ra nhiều bảng Fact, dữ liệu sẽ bị lặp và khó đối chiếu. Để phân biệt lúc đón và lúc trả, mỗi dòng Fact nối hai lần vào các bảng Date, Time và Location (role-playing dimensions).

## 4.3 Độ chi tiết của các bảng chiều

| Bảng chiều | Mỗi dòng là | Số dòng |
|---|---|---|
| `dim_date` | Một ngày | 733: 731 ngày của 2024–2025, ngày 01/01/2026 và khóa 0 |
| `dim_time` | Một phút trong ngày | 1.441: 1.440 phút và khóa 0 |
| `dim_location` | Một vùng taxi | 266: 265 vùng và khóa 0 |
| `dim_vendor` | Một nhà cung cấp | 5: 4 mã và khóa 0 |
| `dim_rate_code` | Một biểu giá | 8: mã 1–6, mã 99 và khóa 0 |
| `dim_payment_type` | Một hình thức thanh toán | 8: mã 0–6 và khóa 0 |
| `dim_trip_profile` | Một tổ hợp nhóm khách, nhóm quãng đường và trạng thái lưu tạm (`store_and_fwd_flag`) | 73: 72 tổ hợp (4 × 6 × 3) và khóa 0 |

Khóa 0 là dòng "thiếu dữ liệu" (Missing), dùng khi giá trị nguồn bị trống hoặc không tìm thấy trong bảng chiều (TV13). Bảng `dim_date` có thêm ngày 01/01/2026 vì chuyến đón cuối ngày 31/12/2025 có thể trả sau nửa đêm. Chỉ có 3 chuyến trả sau ngày này, và chúng dùng khóa 0 cho ngày trả.

## 4.4 Định danh và xử lý trùng

Nguồn không có mã chuyến, nên nhóm tạo các cột sau để nhận biết từng dòng và tìm lại dòng gốc:

| Cột | Vai trò |
|---|---|
| `trip_key` | Khóa của bảng Fact, tạo bằng MD5 từ `source_file_id` và `source_row_number` |
| `source_file_id` | Mã file nguồn theo năm và tháng, ví dụ 202401 |
| `source_row_number` | Số thứ tự dòng trong file. Cùng với `source_file_id`, cột này chỉ ra đúng dòng gốc |
| `record_hash` | Mã MD5 của cả 20 cột nguồn, dùng để phát hiện dòng trùng |
| `source_batch_id` | Mã của lần nạp, dạng `LOAD_yyyymmdd_hhmmss` |

Quy tắc xử lý trùng, áp dụng trong từng file:

- **Trùng toàn bộ mọi cột (TV01, 5 dòng):** giữ dòng đứng trước trong file. Dòng còn lại không vào bảng Fact và được ghi vào `audit.duplicate_log`.
- **Trùng 7 cột nhưng khác ở cột khác (TV02, 11 cặp, 22 dòng):** 7 cột này là nhà cung cấp, giờ đón, giờ trả, vùng đón, vùng trả, giá cước và tổng tiền. Nhóm giữ tất cả và đánh dấu ở cột `is_suspected_duplicate`.

## 4.5 Các cột đánh dấu chất lượng

Bảng Fact có 13 cột đánh dấu: 4 cột mô tả và 9 cột báo lỗi (TV16). Cột `quality_issue_count` đếm số cột báo lỗi đang bằng 1. Cột đánh dấu để trống (NULL) khi không đủ dữ liệu để đánh giá. Riêng quãng đường bằng 0 hoặc âm không có cột đánh dấu riêng: các chuyến này được xếp vào nhóm quãng đường Invalid và không được tính là chuyến hợp lệ (TV07).

| Cột đánh dấu | Loại | Bằng 1 khi | Để trống khi | Mã |
|---|---|---|---|---|
| `is_flex_fare` | Mô tả | Hình thức thanh toán là 0 (giá linh hoạt) | Không | TV13 |
| `is_cbd_applicable` | Mô tả | Giờ đón từ 05/01/2025 | Không | TV17 |
| `is_pickup_mappable` | Mô tả | Vùng đón có hình (mã 1–263) | Thiếu mã vùng | TV15 |
| `is_dropoff_mappable` | Mô tả | Vùng trả có hình (mã 1–263) | Thiếu mã vùng | TV15 |
| `is_negative_fare` | Lỗi | Giá cước âm | Thiếu giá cước | TV05 |
| `is_negative_total` | Lỗi | Tổng tiền âm | Thiếu tổng tiền | TV05 |
| `is_invalid_duration` | Lỗi | Thời lượng từ 0 giây trở xuống hoặc trên 24 giờ | Thiếu giờ đón hoặc giờ trả | TV10 |
| `is_distance_outlier` | Lỗi | Quãng đường trên 100 dặm | Thiếu quãng đường | TV09 |
| `is_speed_outlier` | Lỗi | Tốc độ trên 80 dặm/giờ | Không tính tốc độ (chuyến dưới 60 giây, trên 24 giờ hoặc dưới 0,1 dặm) | TV10 |
| `is_passenger_unknown` | Lỗi | Số khách trống, bằng 0 hoặc lớn hơn 6 | Không | TV12 |
| `is_total_inconsistent` | Lỗi | Phần lệch lớn hơn 0,01 USD (tính cả lệch âm) | Có khoản tiền bị trống, ví dụ chuyến giá linh hoạt | TV08 |
| `is_fee_component_missing` | Lỗi | Có ít nhất một khoản thuế hoặc phụ phí bị trống (chỉ xét phí CBD từ 05/01/2025) | Không | TV13 |
| `is_suspected_duplicate` | Lỗi | Trùng 7 cột với dòng khác nhưng không trùng toàn bộ | Không | TV02 |

## 4.6 Các tập chuyến dùng để tính KPI

Mỗi KPI chỉ dùng những chuyến đủ điều kiện, gọi là một tập. Hầu hết các tập được đánh dấu bằng một cột đếm 0/1 trong bảng Fact (mục 6.2), riêng tập bản đồ dùng thêm cột đánh dấu vùng có hình:

```text
Mọi chuyến trong bảng Fact (Recorded)
├── Chuyến hợp lệ (Valid): thời gian, quãng đường và tiền đều hợp lý
│   ├── Passenger Eligible: số hành khách
│   ├── Speed Eligible: tốc độ
│   └── Tip Eligible: tỷ lệ tiền boa
├── Revenue Eligible: doanh thu (không phụ thuộc Valid)
└── Pickup / Drop-off Eligible: lượt đón, lượt trả
    └── Spatial Eligible: bản đồ
```

| Tập | Dùng cho KPI | Điều kiện | Mã |
|---|---|---|---|
| Recorded | Số chuyến ghi nhận, tổng tiền ghi nhận | Mọi chuyến trong bảng Fact | TV04 |
| Valid | Số chuyến hợp lệ, quãng đường, thời lượng, tuyến | Thời lượng trên 0 và không quá 24 giờ; quãng đường trên 0 và không quá 100 dặm; giá cước không âm; tổng tiền lớn hơn 0 | TV04, TV09 |
| Revenue Eligible | Doanh thu, doanh thu mỗi chuyến | 0 &lt; `total_amount` ≤ 1.000 USD; 0 ≤ `fare_amount` ≤ 1.000 USD; không phải No Charge hoặc Dispute; không xét quãng đường | TV05, TV06, TV07 |
| Passenger Eligible | Số hành khách | Thuộc tập Valid; có 1–6 khách | TV12 |
| Speed Eligible | Tốc độ trung bình | Thuộc tập Valid; từ 60 giây và 0,1 dặm trở lên; tốc độ không quá 80 dặm/giờ | TV10 |
| Tip Eligible | Tiền boa trung bình (%) | Thuộc tập Valid; trả bằng thẻ; giá cước từ 3 USD; tiền boa không âm | TV11 |
| Pickup Eligible | Số lượt đón | Mọi chuyến trong bảng Fact | TV04 |
| Drop-off Eligible | Số lượt trả | Giờ trả sau giờ đón | TV10 |
| Spatial Eligible | Bản đồ | Thuộc tập Pickup (hoặc Drop-off) Eligible và vùng đó có hình | TV15 |

# 5 Bảng chiều, phân cấp và cách xử lý thay đổi (SCD)

Mô hình có 7 bảng chiều (Dimension). Ba bảng Date, Time và Location được dùng hai lần trong bảng Fact: một lần cho lúc đón, một lần cho lúc trả.

## 5.1 Danh sách bảng chiều và phân cấp

| Bảng chiều | Khóa thay thế (Surrogate Key) | Khóa tự nhiên (Natural Key) | SCD | Cách nạp bằng dbt |
|---|---|---|---|---|
| `dim_date` | `date_key` | `full_date` | Type 0 | Dựng lại mỗi lần chạy (table) |
| `dim_time` | `time_key` | `minute_of_day` | Type 0 | Dựng lại mỗi lần chạy (table) |
| `dim_location` | `location_key` | `location_id` | Type 1 | Cập nhật theo khóa (incremental) |
| `dim_vendor` | `vendor_key` | `vendor_id` | Type 1 | Nạp từ file CSV (seed) |
| `dim_rate_code` | `rate_code_key` | `rate_code_id` | Type 1 | Nạp từ file CSV (seed) |
| `dim_payment_type` | `payment_type_key` | `payment_type_id` | Type 1 | Nạp từ file CSV (seed) |
| `dim_trip_profile` | `trip_profile_key` | Tổ hợp 3 thuộc tính | Type 0 | Dựng lại mỗi lần chạy (table) |

Ý nghĩa của hai loại khóa và SCD được giải thích ở mục 5.8.

| Bảng chiều | Phân cấp (Hierarchy) | Thuộc tính khác |
|---|---|---|
| Date | Năm → Quý → Tháng → Ngày | Thứ trong tuần, cuối tuần, ngày lễ |
| Time | Khung giờ → Giờ → Phút | Không có |
| Location | Nhóm vùng → Quận (Borough) → Vùng (Zone) | `service_zone`, `is_airport`, `has_geometry` |
| Rate Code | Nhóm biểu giá → Biểu giá | Không có |
| Payment Type | Nhóm thanh toán → Hình thức thanh toán | Không có |
| Vendor, Trip Profile | Không có | Dùng để lọc và so sánh |

Phân cấp cho phép xem số liệu từ tổng quát đến chi tiết (drill-down), ví dụ 2025 → 2025-Q2 → 2025-05 → 14/05/2025, hoặc xem ngược lại (roll-up). Nhãn tháng và quý luôn kèm năm để không gộp nhầm tháng 5/2024 với tháng 5/2025.

## 5.2 Bảng Date

- **Các cột:** `date_key`, `full_date`, `day_of_month`, `day_of_week_number` (1 là thứ Hai, 7 là Chủ nhật), `day_of_week_name`, `month_number`, `month_name`, `quarter_number`, `calendar_year`, `year_month`, `year_quarter`, `is_weekend`, `is_holiday`, `holiday_name`.
- **Phạm vi:** 731 ngày của 2024–2025, ngày 01/01/2026 và khóa 0 (mục 4.3).
- **Ngày lễ:** theo lịch nghỉ lễ liên bang Mỹ, 11 ngày mỗi năm. Ngày 01/01/2026 cũng là ngày lễ.

Ngày và giờ được giữ theo giờ New York như trong nguồn.

## 5.3 Bảng Time

Các cột gồm `time_key`, `minute_of_day` (0–1439), `full_time`, `hour_number`, `minute_number` và `time_period` (khung giờ). Khóa `time_key` bằng `minute_of_day` cộng 1, để phút 00:00 không trùng với khóa 0.

| Khung giờ (`time_period`) | Thời gian |
|---|---|
| Early Morning (rạng sáng) | 00:00–05:59 |
| Morning (sáng) | 06:00–11:59 |
| Afternoon (chiều) | 12:00–16:59 |
| Evening (tối) | 17:00–20:59 |
| Night (đêm) | 21:00–23:59 |

## 5.4 Bảng Location

Các cột gồm `location_key`, `location_id`, `zone_name`, `borough_name`, `service_zone`, `location_group` (nhóm vùng), `is_airport`, `has_geometry` và `dw_updated_at` (thời điểm cập nhật).

| Mã vùng (LocationID) | Quận trong nguồn | Nhóm vùng | Ghi chú |
|---|---|---|---|
| 262 vùng thuộc 5 quận | Manhattan, Brooklyn, Queens, Bronx, Staten Island | NYC | Mã 132 (JFK) và 138 (LaGuardia) là sân bay |
| 1 | EWR | EWR | Sân bay Newark |
| 264 | Unknown | Unknown | Nguồn ghi là không rõ vùng; không có hình (TV14, TV15) |
| 265 | N/A | Outside NYC | Ngoài thành phố New York; không có hình (TV15) |
| Trống hoặc không có trong danh mục | Không có | Missing | Khóa 0 (TV13) |

Hai vùng 264 và 265 có chữ "N/A" trong file danh mục. Thư viện pandas mặc định coi "N/A" là giá trị trống, nên nhóm đã tắt mặc định này để giữ đúng chữ trong nguồn.

## 5.5 Bảng hình dạng vùng (dim_location_geometry)

Bảng này lưu hình dạng của 263 vùng để vẽ bản đồ, gồm `location_key`, geometry (đường biên của vùng, dạng WKT), `geometry_type`, `centroid_lat` và `centroid_lon` (tọa độ tâm vùng). Đây là bảng phụ của `dim_location`, không tính vào 7 bảng chiều. Nhóm tách riêng để đường biên của mỗi vùng chỉ lưu một lần, không lặp lại trên gần 90 triệu dòng Fact.

Khi nạp, dữ liệu được xử lý theo ba bước:

1. Sửa các hình bị lỗi.
2. Tính tâm vùng trên hệ tọa độ gốc của nguồn (EPSG:2263, đơn vị feet), vì tính trên mặt phẳng cho kết quả đúng hơn.
3. Đổi đường biên và tâm vùng sang kinh độ, vĩ độ (EPSG:4326) để dùng cho bản đồ.

## 5.6 Bảng Vendor, Rate Code và Payment Type

Ba bảng này có rất ít dòng và gần như không đổi, nên nhóm ghi sẵn trong file CSV và nạp bằng dbt seed.

- **Vendor:** 1 = Creative Mobile Technologies (CMT), 2 = Curb Mobility (VTS), 6 = Myle Technologies, 7 = Helix. Cột `is_assignment_vendor` bằng 1 cho mã 1 và 2, là hai nhà cung cấp được so sánh trong BQ02.

| Biểu giá (Rate Code) | Nhóm biểu giá |
|---|---|
| 1 Standard Rate | Standard |
| 2 JFK, 3 Newark | Airport |
| 4 Nassau or Westchester | Regional |
| 5 Negotiated Fare | Negotiated |
| 6 Group Ride | Group Ride |
| 99 Null/Unknown | Unknown |

| Hình thức thanh toán (Payment Type) | Nhóm thanh toán |
|---|---|
| 0 Flex Fare | Flex |
| 1 Credit Card, 2 Cash | Card / Cash |
| 3 No Charge, 4 Dispute, 6 Voided Trip | Other |
| 5 Unknown | Unknown |

## 5.7 Bảng Trip Profile

Bảng này gom ba thuộc tính nhỏ vào một chỗ (junk dimension), nên bảng Fact chỉ cần một cột khóa thay vì ba.

| Thuộc tính | Giá trị | Điều kiện |
|---|---|---|
| `passenger_group` (nhóm khách) | Solo / Small Group / Large Group / Unknown | 1 / 2–4 / 5–6 / trống, bằng 0 hoặc trên 6 (TV12) |
| `distance_band` (nhóm quãng đường, dặm) | Short / Medium / Long / Very Long / Outlier / Invalid | Trên 0 đến dưới 2 / từ 2 đến dưới 5 / từ 5 đến dưới 10 / từ 10 đến 100 / trên 100 / từ 0 trở xuống hoặc trống (TV09) |
| `store_and_fwd_flag` (trạng thái lưu tạm) | N / Y / Unknown | Theo nguồn; Unknown khi trống |

Ba thuộc tính tạo thành 4 × 6 × 3 = 72 tổ hợp, cộng khóa 0 là 73 dòng. Dữ liệu 2024–2025 dùng tới 51 tổ hợp.

## 5.8 Quản lý khóa và chiến lược SCD

### 5.8.1 Khóa tự nhiên và khóa thay thế

- **Khóa tự nhiên (Natural Key)** là mã có sẵn trong nguồn, ví dụ VendorID hoặc LocationID.
- **Khóa thay thế (Surrogate Key)** là số nguyên do kho dữ liệu đặt, dùng để nối bảng Fact với bảng chiều.

Nhóm đặt khóa thay thế theo quy tắc cố định, không đánh số bằng `ROW_NUMBER()`. Nhờ vậy, chạy lại bao nhiêu lần thì khóa vẫn như cũ và bảng Fact không bị nối sai.

| Bảng chiều | Cách đặt khóa | Ví dụ |
|---|---|---|
| `dim_date` | Ngày viết dạng YYYYMMDD | 06/01/2024 → 20240106 |
| `dim_time` | Số phút tính từ 00:00, cộng 1 | 10:01 → 602 |
| `dim_location` | Bằng LocationID | JFK → 132 |
| `dim_vendor` | Mã 1, 2, 6, 7 → khóa 1, 2, 3, 4 | Helix (mã 7) → 4 |
| `dim_rate_code` | Mã 1–6 giữ nguyên, mã 99 → khóa 7 | JFK (mã 2) → 2 |
| `dim_payment_type` | Mã nguồn cộng 1 | Credit Card (mã 1) → 2 |
| `dim_trip_profile` | Đánh số các giá trị từ 0 theo thứ tự ở mục 5.7, rồi tính: nhóm khách × 18 + nhóm quãng đường × 3 + trạng thái lưu tạm + 1 | Solo, Medium, N → 0 × 18 + 1 × 3 + 0 + 1 = 4 |

Có hai trường hợp dễ nhầm:

- **Nguồn để trống hoặc mã không có trong danh mục:** dùng khóa 0 (TV13). Hiện chỉ có hai chỗ dùng đến: biểu giá của 15.703.126 chuyến giá linh hoạt và ngày trả của 3 chuyến.
- **Nguồn có ghi mã "không rõ"** (biểu giá 99, thanh toán 5, vùng 264): giữ thành dòng riêng với khóa riêng (TV14), vì đây là giá trị nguồn đã ghi, không phải bị trống.

### 5.8.2 Chiến lược SCD (Slowly Changing Dimension)

SCD là cách xử lý khi thông tin trong bảng chiều thay đổi, ví dụ TLC đổi tên một vùng.

| Loại | Cách xử lý | Trong đồ án |
|---|---|---|
| Type 0 | Giữ nguyên, không đổi | `dim_date`, `dim_time`, `dim_trip_profile` |
| Type 1 | Ghi đè giá trị mới, giữ nguyên khóa | `dim_location`, `dim_vendor`, `dim_rate_code`, `dim_payment_type` và bảng phụ `dim_location_geometry` |
| Type 2 | Thêm dòng mới, giữ dòng cũ làm lịch sử | Không dùng |
| Type 3 | Thêm cột để giữ giá trị cũ | Không dùng |

Với Type 1, nếu TLC đổi tên một vùng thì tên mới ghi đè tên cũ, và các chuyến trước đó cũng hiện tên mới. Nhóm chấp nhận mất tên cũ vì nguồn chỉ có danh mục hiện tại, không kèm lịch sử thay đổi, và không câu hỏi nào cần so sánh tên cũ với tên mới.

# 6 Thiết kế kho dữ liệu: mô hình ngôi sao (Star Schema) và KPI

## 6.1 Mô hình ngôi sao

Kho dữ liệu có 1 bảng Fact ở giữa, nối trực tiếp với 7 bảng chiều xung quanh nên gọi là mô hình ngôi sao. Ngoài ra có bảng phụ `dim_location_geometry` lưu hình dạng vùng để vẽ bản đồ.

![Mô hình ngôi sao của kho dữ liệu](hinh/Hinh-2-mo-hinh-ngoi-sao.png)

*Hình 2: Mô hình ngôi sao của kho dữ liệu. Mỗi dòng của bảng chiều nối với nhiều dòng Fact (1:N).*

## 6.2 Các cột của bảng Fact

Bảng `fact_taxi_trip` có 59 cột, chia thành 7 nhóm:

| Nhóm (số cột) | Các cột |
|---|---|
| Khóa (11) | `trip_key` là khóa chính; `pickup_date_key`, `dropoff_date_key`; `pickup_time_key`, `dropoff_time_key`; `pickup_location_key`, `dropoff_location_key`; `vendor_key`; `rate_code_key`; `payment_type_key`; `trip_profile_key` |
| Giờ đón, giờ trả (2) | `pickup_ts`, `dropoff_ts` |
| Truy vết (7) | `source_file_id`, `source_row_number`, `record_hash`, `source_batch_id`, `rule_version`, `dw_created_at`, `dw_updated_at` |
| Vận tải (4) | `trip_distance`, `passenger_count`, `trip_duration_seconds`, `trip_speed_mph` |
| Tiền (13) | `fare_amount`, `extra_amount`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`, `congestion_surcharge`, `airport_fee`, `cbd_congestion_fee`, `total_amount`, `known_component_sum`, `amount_residual`, `tip_percentage` |
| Cột đếm 0/1 (8) | `recorded_trip_count`, `valid_trip_count`, `revenue_eligible_count`, `passenger_eligible_count`, `speed_eligible_count`, `tip_eligible_count`, `pickup_eligible_count`, `dropoff_eligible_count` |
| Cột đánh dấu (14) | 4 cột mô tả, 9 cột báo lỗi và `quality_issue_count` (mục 4.5) |

## 6.3 Phân loại số đo (Measure)

Số đo là các con số dùng để tính toán. Không phải số nào cũng cộng được, nên nhóm chia thành các loại sau:

| Loại | Số đo trong đồ án | Cách dùng |
|---|---|---|
| Additive | 8 cột đếm, số khách, quãng đường, thời lượng, các khoản tiền | Cộng được theo mọi chiều. Dùng SUM trên các chuyến đủ điều kiện |
| Semi-additive | Không có | Chỉ cộng được theo một số chiều, ví dụ số dư hoặc tồn kho. Đồ án không có dữ liệu như vậy |
| Non-additive | Tốc độ (`trip_speed_mph`), tỷ lệ tiền boa (`tip_percentage`) | Không cộng được nên phải tính trung bình. Ví dụ, hai chuyến 10 và 20 dặm/giờ không thể cộng thành 30 |

Một số số đo không có sẵn trong nguồn mà do nhóm tính ra (Calculated Measure):

- **Tính cho từng chuyến khi làm sạch:** thời lượng, tốc độ, tỷ lệ tiền boa, tổng các khoản và phần lệch.
- **Tính khi xem báo cáo, bằng SQL hoặc DAX:** doanh thu mỗi chuyến, MoM, YoY và hai phần phân rã doanh thu (mục 6.9).

## 6.4 Mỗi câu hỏi dùng bảng chiều và thao tác OLAP nào

Đồ án dùng 5 thao tác OLAP: roll-up (gộp lên mức tổng quát), drill-down (xem chi tiết hơn), slice (lọc theo một điều kiện), dice (lọc theo nhiều điều kiện) và pivot (đổi hàng và cột).

| Mã | Bảng chiều | Thao tác OLAP |
|---|---|---|
| BQ01 | Date | Roll-up, drill-down: Năm → Quý → Tháng → Ngày |
| BQ02 | Location, Vendor, Date, Time | Dice theo quận, nhà cung cấp và thời gian; drill-down Quận → Vùng, Khung giờ → Giờ |
| BQ03 | Payment Type, Location, Date | Pivot hình thức thanh toán × tháng cho từng quận; roll-up lên nhóm thanh toán |
| BQ04 | Time, Date | Pivot khung giờ × thứ; drill-down Khung giờ → Giờ |
| BQ05 | Trip Profile, Rate Code | Dice theo nhóm khách, biểu giá và nhóm quãng đường |
| BQ06 | Location (đón và trả) | Dice theo cặp vùng đón, vùng trả rồi lấy các tuyến đông nhất |
| BQ07 | Location | Roll-up Vùng → Quận → Nhóm vùng |
| BQ08 | Rate Code | Slice theo từng biểu giá; roll-up lên nhóm biểu giá |
| BQ09 | Date, Vendor, Location, Rate Code | Dice tháng 5 và tháng 6 của từng năm; drill-down theo nhà cung cấp, vùng, biểu giá |
| BQ10 | Date, Rate Code | So sánh hai tháng; drill-down theo từng khoản tiền và biểu giá |
| BQ11 | Date | So sánh với tháng trước (MoM) và cùng kỳ năm trước (YoY) |
| BQ12 | Location (đón và trả) | Slice theo lượt đón hoặc lượt trả; drill-down Quận → Vùng |
| BQ13 | Location, Date, Time | Pivot quận × tháng; drill-down Khung giờ → Giờ |
| BQ14 | Vendor, Date | Slice theo nhà cung cấp, tháng; đếm theo từng lý do |

## 6.5 Công thức KPI

Mỗi KPI chỉ tính trên các chuyến đủ điều kiện (mục 4.6). Để làm vậy, nhóm nhân số đo với cột đếm 0/1: chuyến đủ điều kiện nhân với 1, chuyến còn lại nhân với 0 nên không được tính.

Khi tính tỷ lệ hoặc trung bình cho một nhóm, nhóm cộng riêng tử số và mẫu số rồi mới chia, không lấy trung bình của các kết quả đã tính trước đó.

| KPI | Công thức | Tập chuyến |
|---|---|---|
| Số chuyến ghi nhận | SUM(`recorded_trip_count`) | Recorded |
| Số chuyến hợp lệ | SUM(`valid_trip_count`) | Valid |
| Số hành khách | SUM(`passenger_count` × `passenger_eligible_count`) | Passenger Eligible |
| Độ phủ số khách | SUM(`passenger_eligible_count`) ÷ SUM(`valid_trip_count`) | Valid |
| Doanh thu | SUM(`total_amount` × `revenue_eligible_count`) | Revenue Eligible |
| Doanh thu mỗi chuyến | Doanh thu ÷ SUM(`revenue_eligible_count`) | Revenue Eligible |
| Tổng tiền ghi nhận | SUM(`total_amount`), gồm cả số âm | Recorded |
| Độ phủ doanh thu | SUM(`revenue_eligible_count`) ÷ SUM(`recorded_trip_count`) | Recorded |
| Quãng đường trung bình (dặm) | SUM(`trip_distance` × `valid_trip_count`) ÷ SUM(`valid_trip_count`) | Valid |
| Thời lượng trung bình (phút) | SUM(`trip_duration_seconds` × `valid_trip_count`) ÷ SUM(`valid_trip_count`) ÷ 60 | Valid |
| Tốc độ trung bình (dặm/giờ) | SUM(`trip_speed_mph` × `speed_eligible_count`) ÷ SUM(`speed_eligible_count`) | Speed Eligible |
| Tiền boa trung bình (%) | SUM(`tip_percentage` × `tip_eligible_count`) ÷ SUM(`tip_eligible_count`) | Tip Eligible |
| Tiền boa trên giá cước (%) | 100 × SUM(`tip_amount` × `tip_eligible_count`) ÷ SUM(`fare_amount` × `tip_eligible_count`) | Tip Eligible |
| Tỷ trọng thanh toán | Số chuyến của một hình thức ÷ số chuyến của mọi hình thức | Recorded |
| Số lượt đón, số lượt trả | SUM(`pickup_eligible_count`), SUM(`dropoff_eligible_count`) | Pickup, Drop-off Eligible |
| Tỷ trọng của tuyến | Số chuyến hợp lệ của tuyến ÷ tổng số chuyến hợp lệ | Valid |
| Tỷ lệ không hợp lệ | (Số chuyến ghi nhận − số chuyến hợp lệ) ÷ số chuyến ghi nhận | Recorded |

Hai KPI tiền boa cho kết quả khác nhau: 24,98% và 22,00% trên dữ liệu 24 tháng. Cách đầu coi mọi chuyến quan trọng như nhau, cách sau để chuyến có giá cước cao ảnh hưởng nhiều hơn. Báo cáo dùng cách đầu làm KPI chính.

## 6.6 Cách tính thời lượng, tốc độ và tiền boa

Lấy lại chuyến ở mục 4.1 làm ví dụ: đón lúc 10:01:50, trả lúc 10:18:03, đi 2,93 dặm, giá cước 17,00 USD, tiền boa 5,25 USD.

| Số đo | Cách tính | Ví dụ | Khi nào được tính vào KPI |
|---|---|---|---|
| Thời lượng | Giờ trả − giờ đón | 973 giây | Trên 0 và không quá 24 giờ (TV10) |
| Tốc độ | 3.600 × quãng đường ÷ số giây | 10,84 dặm/giờ | Từ 60 giây và 0,1 dặm trở lên, không quá 80 dặm/giờ (TV10) |
| Tỷ lệ tiền boa | 100 × tiền boa ÷ giá cước | 30,88% | Trả bằng thẻ, giá cước từ 3 USD, tiền boa không âm (TV11) |

## 6.7 Tuyến phổ biến

Một tuyến gồm vùng đón và vùng trả, có tính chiều đi. Ví dụ, Upper East Side South → Upper East Side North có 566.134 chuyến, là tuyến đông nhất. Chiều ngược lại là một tuyến khác, có 484.977 chuyến.

- Chuyến đón và trả trong cùng một vùng cũng được tính là một tuyến.
- Nhóm không tạo bảng chiều riêng cho tuyến, mà dùng `dim_location` hai lần cho vùng đón và vùng trả.
- Các chuyến có vùng 264 hoặc 265 (704.819 chuyến, 0,84%) vẫn nằm trong tổng khi tính tỷ trọng.

## 6.8 So sánh theo tháng (MoM) và theo năm (YoY)

- **MoM** = (tháng này − tháng trước) ÷ tháng trước × 100%
- **YoY** = (tháng này − cùng tháng năm trước) ÷ cùng tháng năm trước × 100%

Dữ liệu bắt đầu từ 01/2024, nên MoM có từ 02/2024 và YoY có từ 01/2025. Khi so sánh cần chú ý:

- **Số ngày khác nhau.** Tháng 02/2025 có 28 ngày, tháng 02/2024 có 29 ngày. Doanh thu tháng 02/2025 tăng 11,23% so với cùng kỳ, nhưng tính theo ngày thì tăng 15,21%. Vì vậy báo cáo có thêm doanh thu mỗi ngày.
- **Phí CBD chỉ có từ 05/01/2025.** Khi so sánh tiền mỗi chuyến giữa hai năm, khoản này được tách riêng (TV17).
- **Dữ liệu bị thiếu nhiều hay ít.** Kết quả được xem kèm độ phủ số khách và độ phủ doanh thu (TV18).

## 6.9 Phân rã biến động doanh thu

Doanh thu = số chuyến × doanh thu mỗi chuyến. Khi doanh thu thay đổi, nhóm tìm nguyên nhân qua hai bước. Ví dụ dưới đây so sánh 12/2024 với 11/2024 (BQ10): số chuyến chỉ tăng 0,21% nhưng doanh thu tăng 3,42%, tức 3,44 triệu USD.

**Bước 1: do số chuyến hay do tiền mỗi chuyến?**

| Phần | Công thức | Kết quả |
|---|---|---|
| Do số chuyến (`E_volume`) | (Số chuyến kỳ này − kỳ trước) × doanh thu mỗi chuyến kỳ trước | 0,21 triệu USD |
| Do tiền mỗi chuyến (`E_amount`) | Số chuyến kỳ này × (doanh thu mỗi chuyến kỳ này − kỳ trước) | 3,23 triệu USD |

Khoảng 94% phần tăng đến từ tiền mỗi chuyến, từ 28,62 lên 29,54 USD (tăng 0,92 USD).

**Bước 2: vì sao tiền mỗi chuyến tăng?** Nhóm xem theo hai cách, cách nào cộng lại cũng ra đúng 0,92 USD:

- **Theo từng khoản tiền:** so sánh trung bình mỗi chuyến của 9 khoản tiền và phần lệch. Giá cước tăng 0,67 USD, tiền boa tăng 0,16 USD, các khoản còn lại cộng thêm 0,09 USD.
- **Theo biểu giá:** 0,06 USD do tỷ lệ chuyến giữa các biểu giá thay đổi, 0,86 USD do tiền mỗi chuyến trong từng biểu giá thay đổi.

Kết quả luôn ghi kèm phần lệch (TV08), vì phần lệch lớn thì cách giải thích theo khoản tiền kém tin cậy. Trong ví dụ này, phần lệch chỉ chiếm khoảng 0,6% nên không đáng kể. Phân rã cho biết khoản nào làm doanh thu thay đổi, chưa chứng minh được nguyên nhân thật.

# 7 Kiến trúc kho dữ liệu và Luồng dữ liệu

## 7.1 Luồng dữ liệu tổng thể

Dữ liệu đi qua bốn bước, từ file của TLC đến dashboard:

![Luồng dữ liệu từ nguồn TLC đến Power BI](hinh/Hinh-3-luong-du-lieu.png)

*Hình 3: Luồng dữ liệu từ nguồn TLC đến Power BI.*

- **Nguồn → stage:** nạp 24 file chuyến đi, danh sách 265 vùng và 263 hình vùng vào kho.
- **Trong stage:** loại dòng trùng, kiểm tra lỗi và thêm các cột đánh dấu cho từng chuyến.
- **stage → dds → olap:** đưa dữ liệu đã làm sạch vào mô hình ngôi sao, rồi cộng sẵn số liệu theo tháng, quận, nhà cung cấp, hình thức thanh toán và biểu giá.
- **Kho → Power BI:** xuất 15 file Parquet để Power BI đọc. Power BI không đọc trực tiếp 89.892.258 dòng của bảng Fact, nên mở báo cáo nhẹ hơn.

## 7.2 Các khu vực trong kho dữ liệu

Kho DuckDB được chia thành 5 khu vực (Schema), mỗi khu vực giữ một loại dữ liệu:

| Schema | Dùng để làm gì | Các bảng |
|---|---|---|
| stage | Giữ dữ liệu gốc của cả 24 tháng và dữ liệu đã làm sạch của lần chạy hiện tại | `yellow_trip`, `taxi_zone`, `taxi_zone_shape`, `clean_trip` |
| dds | Giữ mô hình ngôi sao để phân tích | `fact_taxi_trip`, 7 bảng chiều, `dim_location_geometry` |
| olap | Giữ số liệu đã tổng hợp sẵn | `cube_taxi_trip` (34.387 dòng) |
| etl | Ghi nhớ đã nạp dữ liệu đến tháng nào | metadata |
| audit | Ghi lại từng lần chạy: file nào, bao nhiêu dòng, có lỗi không, kiểm thử có đạt không | `etl_batch`, `etl_step_log`, `source_manifest`, `test_log`, `duplicate_log` |

Số liệu phân tích lấy từ dds và olap. Ba khu vực còn lại phục vụ việc nạp và kiểm tra dữ liệu.

## 7.3 Đặc điểm của kho dữ liệu

Kho của nhóm có đủ bốn đặc điểm của một kho dữ liệu (Data Warehouse):

| Đặc điểm | Thể hiện trong đồ án |
|---|---|
| Hướng chủ đề (Subject-oriented) | Chỉ xoay quanh chuyến taxi: số chuyến, doanh thu, thanh toán, địa điểm |
| Tích hợp (Integrated) | Ghép ba nguồn bằng mã vùng. File 2024 có 19 cột, file 2025 có 20 cột (thêm phí CBD) được đưa về cùng một cấu trúc (TV17) |
| Theo thời gian (Time-variant) | Lưu 24 tháng, mỗi chuyến gắn với ngày và giờ đón, trả, nên so sánh được theo tháng và theo năm |
| Ổn định (Nonvolatile) | Người xem báo cáo chỉ đọc, không sửa. Dữ liệu một tháng chỉ được thay khi TLC đăng lại file của tháng đó |

Dữ liệu được nạp theo đợt, mỗi đợt tối đa 2 file tháng. Vì vậy 24 tháng được nạp trong 12 đợt. Cách nạp được trình bày ở phần 8.

# 8 Thiết kế và triển khai Pipeline ETL

## 8.1 Các bước của pipeline

Pipeline ETL là chuỗi bước tự động đưa dữ liệu từ file nguồn vào kho. Nhóm dùng Mage để chạy 17 bước, mỗi bước là một khối (Block):

![17 bước của pipeline trên Mage](hinh/Hinh-4-17-block.png)

*Hình 4: 17 bước của pipeline trên Mage.*

| Nhóm bước | Các block | Việc làm |
|---|---|---|
| Chuẩn bị | `init_duckdb`, `get_lset_cet` | Mở một lần chạy mới, xem kho đã có dữ liệu đến tháng nào |
| Đọc nguồn | `taxi_parquet`, `taxi_zone_csv`, `taxi_zone_shape` | Tìm file tháng cần nạp, đọc danh sách vùng và hình vùng |
| Nạp dữ liệu gốc | duckdbloader | Đưa dữ liệu gốc vào stage |
| Làm sạch | `clean_stage` | Loại dòng trùng, tính số đo, thêm cột đánh dấu |
| Nạp bảng chiều | `dbt_seed`, `dim_date`, `dim_time`, `dim_trip_profile`, `dim_location`, `dim_location_geometry` | Tạo và cập nhật 7 bảng chiều và bảng hình vùng |
| Nạp bảng Fact và tổng hợp | `fact_taxi_trip`, `cube_taxi_trip` | Tạo bảng Fact, rồi cộng sẵn số liệu |
| Xuất và kết thúc | `export_parquet`, `ket_thuc_batch` | Xuất 15 file cho Power BI, chạy 57 kiểm thử, ghi lại mốc đã nạp |

- Ba block đọc nguồn chạy cùng lúc. Các block còn lại chạy lần lượt, vì DuckDB chỉ cho một chương trình ghi tại một thời điểm.
- DuckDB đọc dữ liệu chuyến đi thẳng từ file Parquet, không đưa qua bộ nhớ của Mage. Môi trường chạy chỉ có khoảng 4 GB RAM, nên DuckDB được giới hạn ở 2 GB.
- Pipeline được đặt lịch chạy mỗi tháng một lần.

## 8.2 Chọn file cần nạp

TLC công bố mỗi tháng một file. Vì vậy mỗi lần chạy, pipeline chỉ nạp những tháng chưa có trong kho (Incremental Load), dựa vào hai mốc:

- **LSET (Last Successful Extraction Time):** cuối tháng mới nhất đã nạp thành công.
- **CET (Current Extraction Time):** cuối tháng mới nhất được nạp trong lần chạy này.

Ví dụ, kho đã có dữ liệu đến hết tháng 02/2024 thì LSET là 29/02/2024. Lần chạy tiếp theo lấy file tháng 03 và 04/2024, nên CET là 30/04/2024. Khi mọi kiểm thử đều đạt, LSET mới được chuyển thành 30/04/2024.

- **Mỗi lần nạp tối đa 2 file tháng**, khoảng 6 đến 9 triệu chuyến, để vừa với bộ nhớ. Nhóm nạp 24 tháng trong 12 lần chạy, mỗi lần mất từ 5 đến 16 phút.
- **Nhận biết file được đăng lại:** pipeline lưu mã SHA-256 của từng file, giống như dấu vân tay. Nếu mã thay đổi, tháng đó được nạp lại.
- **Danh sách vùng và hình vùng** là file nhỏ nên được đọc lại toàn bộ mỗi lần chạy.

## 8.3 Làm sạch dữ liệu

Trước khi nạp, pipeline kiểm tra file có đủ 19 cột bắt buộc. File 2024 không có cột phí CBD nên cột này để trống (TV17). Sau đó dữ liệu được làm sạch qua ba bước:

- **Bước 1, loại dòng trùng:** các dòng giống nhau ở mọi cột chỉ giữ lại một (TV01). Các dòng chỉ giống nhau ở 7 cột chính được giữ và đánh dấu nghi trùng (TV02).
- **Bước 2, chuẩn hóa:** bỏ chuyến có giờ đón ngoài 2024–2025 (TV03), đưa số tiền về hai chữ số thập phân, tính thời lượng, tốc độ, tỷ lệ tiền boa và phần lệch.
- **Bước 3, đánh dấu:** thêm các cột đánh dấu lỗi, 8 cột đếm 0/1 và ba thuộc tính của hồ sơ chuyến.

Chuyến có lỗi về tiền, quãng đường hay thời gian không bị xóa, chỉ bị đánh dấu. Trong 89.892.322 dòng gốc, chỉ 64 dòng bị loại: 5 dòng trùng và 59 dòng ngoài kỳ.

## 8.4 Nạp vào kho và xử lý khi lỗi

### 8.4.1 Cách nạp từng bảng

| Bảng | Cách nạp |
|---|---|
| `yellow_trip`, `fact_taxi_trip` | Xóa dữ liệu cũ của tháng đó rồi chèn lại, nên nạp lại không bị trùng |
| `clean_trip`, `taxi_zone`, `taxi_zone_shape` | Thay toàn bộ ở mỗi lần chạy |
| `dim_vendor`, `dim_rate_code`, `dim_payment_type` | Nạp từ danh sách mã do nhóm soạn sẵn |
| `dim_date`, `dim_time`, `dim_trip_profile`, `cube_taxi_trip` | Tạo lại toàn bộ ở mỗi lần chạy |
| `dim_location`, `dim_location_geometry` | Cập nhật vùng đã có, thêm vùng mới, giữ nguyên khóa (SCD Type 1) |

Các bảng chiều được nạp trước bảng Fact, vì mỗi chuyến phải tra khóa trong các bảng chiều. Chuyến không tìm thấy khóa được gán khóa 0 (mục 4.3).

### 8.4.2 Khi pipeline bị lỗi

- **Không để lại dữ liệu dở dang:** mỗi file tháng được ghi vào stage trong một giao dịch (Transaction). Nếu lỗi giữa chừng, phần đã ghi của file đó được hoàn tác (Rollback). Bảng Fact cũng được ghi theo cách này.
- **Chạy lại đúng chỗ:** LSET chỉ thay đổi ở bước cuối cùng. Nếu lỗi trước đó, LSET giữ nguyên và lần chạy sau nạp lại đúng các file đó.

Nhóm đã thử gây lỗi ở ba chỗ, trên một bản sao của kho với dữ liệu tháng 01 và 02/2024:

| Chỗ gây lỗi | Ngay sau khi lỗi |
|---|---|
| Đang nạp file tháng 02/2024 | stage chỉ có 2.964.624 dòng của tháng 01, chưa có bảng Fact |
| Đang tạo bảng Fact | stage đủ 5.972.150 dòng, chưa có bảng Fact |
| Một kiểm thử không đạt | Bảng Fact đủ 5.972.132 dòng, nhưng lần chạy bị ghi là lỗi |

Cả ba trường hợp, LSET đều giữ nguyên. Sau khi chạy lại, kết quả giống nhau: stage có 5.972.150 dòng, bảng Fact có 5.972.132 dòng, không bị trùng. Toàn bộ 56 kiểm thử tại thời điểm đó đều đạt (hiện nay là 57).

## 8.5 Ví dụ: đường đi của một chuyến

Đây là chuyến đã dùng làm ví dụ ở mục 4.1, theo từng bước của pipeline:

| Bước | Điều xảy ra với chuyến này |
|---|---|
| File nguồn | Dòng 442.833 của file tháng 01/2024: đón lúc 10:01:50 ngày 06/01/2024 ở vùng 233, trả lúc 10:18:03 ở vùng 68, đi 2,93 dặm, 1 khách, trả bằng thẻ, tổng tiền 26,25 USD |
| Nạp dữ liệu gốc | Được đưa vào stage, cột phí CBD để trống vì file 2024 không có cột này |
| Làm sạch | Tính được 973 giây, 10,84 dặm/giờ, tiền boa 30,88%, phần lệch 0. Chuyến không có lỗi, cả 8 cột đếm đều bằng 1 |
| Tra khóa | Vùng 233 là UN/Turtle Bay South, vùng 68 là East Chelsea, đều ở Manhattan. Nhà cung cấp là VTS, biểu giá là Standard Rate |
| Bảng Fact | Trở thành một dòng trong `fact_taxi_trip` |
| Tổng hợp | Cộng thêm 1 chuyến và 26,25 USD vào nhóm tháng 01/2024, Manhattan, VTS, thẻ, Standard Rate |
| Kết thúc | Mọi kiểm thử đạt, LSET chuyển thành 29/02/2024 |

## 8.6 Phần chưa làm

- **Tự tải file:** nhóm tải file từ trang web của TLC về trước, sau đó pipeline mới tự nhận ra file mới.
- **Giữ các phiên bản cũ:** khi TLC đăng lại một file, dữ liệu cũ của tháng đó bị thay thế nên không xem lại được.
- **Theo dõi từng file:** khi lỗi, cả lần chạy (tối đa 2 file) được nạp lại, chưa bỏ qua được file đã nạp xong.

# 9 Chất lượng dữ liệu (Data Quality) và Metadata

## 9.1 Kiểm soát chất lượng dữ liệu

Dữ liệu được kiểm tra ở ba chỗ trong pipeline:

| Khi nào | Kiểm tra gì | Nếu không đạt |
|---|---|---|
| Trước khi nạp (duckdbloader) | File có đủ 19 cột bắt buộc | Pipeline dừng, file không được nạp |
| Khi làm sạch (`clean_stage`) | Dòng trùng, giờ đón ngoài 2024–2025 và 9 loại lỗi ở mục 4.5 | Dòng trùng hoàn toàn và dòng ngoài kỳ không vào bảng Fact. Chuyến có lỗi được giữ và đánh dấu |
| Sau khi nạp (`ket_thuc_batch`) | 57 kiểm thử ở mục 9.2.2 | Lần chạy bị ghi là lỗi, LSET giữ nguyên |

Kết quả kiểm tra được lưu lại để tra cứu:

- **`duplicate_log`:** 5 dòng trùng hoàn toàn đã bị loại.
- **`test_log`:** kết quả của từng kiểm thử trong mỗi lần chạy.
- **`fact_taxi_trip`:** các cột đánh dấu lỗi và cột `quality_issue_count` (số lỗi của mỗi chuyến).

## 9.2 Kiểm thử

### 9.2.1 Kiểm thử quy tắc làm sạch

Nhóm tạo 6 chuyến mẫu, mỗi chuyến có một tình huống khác nhau, rồi cho chạy qua đúng đoạn code làm sạch của pipeline:

| Chuyến | Tình huống | Kết quả đúng phải là |
|---|---|---|
| A | Chuyến bình thường | Hợp lệ, không có lỗi |
| B | Quãng đường bằng 0 | Không hợp lệ, vẫn tính doanh thu |
| C | Giá linh hoạt, thiếu số khách và phụ phí | Hợp lệ, không tính số khách, có 2 lỗi |
| D | Chuyến tranh chấp, tiền âm | Không hợp lệ, không tính doanh thu, có 2 lỗi |
| E | Đi 150 dặm trong 15 phút, 1.200 USD | Không hợp lệ, không tính doanh thu, có 2 lỗi |
| F | 8 khách, giờ trả trước giờ đón | Không hợp lệ, vẫn tính doanh thu, có 2 lỗi |

Cả 6 chuyến đều cho kết quả đúng.

### 9.2.2 Kiểm thử trên kho dữ liệu

57 kiểm thử được viết bằng dbt và chạy tự động ở bước cuối của mỗi lần chạy:

| Nhóm | Kiểm tra gì | Số lượng |
|---|---|---|
| Khóa chính | Khóa của 7 bảng chiều, bảng hình vùng và bảng Fact không trống, không trùng | 18 |
| Khóa ngoại | 10 khóa trong bảng Fact không trống và đều có trong bảng chiều | 20 |
| Hình vùng | Mỗi hình thuộc về một vùng có trong `dim_location` | 1 |
| Cột đếm | 8 cột đếm không trống và chỉ nhận giá trị 0 hoặc 1 | 16 |
| Đối chiếu số dòng | Số chuyến trong bảng Fact bằng số dòng gốc trừ dòng trùng và dòng ngoài kỳ, tính theo từng file | 1 |
| Đối chiếu bảng tổng hợp | Số chuyến, số khách và doanh thu trong `cube_taxi_trip` bằng bảng Fact | 1 |
| Tổng |  | 57 |

Ví dụ về đối chiếu số dòng: file tháng 01/2024 có 2.964.624 dòng gốc, trong đó 15 dòng ngoài kỳ. Vì vậy bảng Fact phải có đúng 2.964.609 chuyến của file này. Lần chạy gần nhất đạt cả 57 kiểm thử.

## 9.3 Metadata

Metadata là thông tin mô tả về dữ liệu: dữ liệu lấy từ đâu, có cấu trúc thế nào, được nạp khi nào. Nhóm sắp xếp theo 7 loại:

| Loại | Trả lời câu hỏi | Lưu ở đâu |
|---|---|---|
| Ý nghĩa dữ liệu (Data Definition and Mapping) | Mỗi cột nghĩa là gì, lấy từ đâu? | Phần 3 đến 6 của báo cáo, chú thích trong code |
| Cấu trúc dữ liệu (Data Structure) | Kho có những bảng và cột nào? | File SQL tạo bảng, file cấu hình dbt |
| Nguồn dữ liệu (Source System) | Đã nạp file nào, bao nhiêu cột, bao nhiêu dòng? | `source_manifest` |
| Quy trình nạp (ETL Process) | Các bước chạy theo thứ tự nào, đã nạp đến tháng nào? | Cấu hình pipeline trên Mage, bảng metadata |
| Chất lượng dữ liệu (Data Quality) | Có quy tắc nào, dòng nào vi phạm? | Quy tắc TV01–TV18 (mục 3.3), cột đánh dấu, `duplicate_log` |
| Nhật ký chạy (Audit) | Chạy lúc nào, kết quả ra sao? | `etl_batch`, `etl_step_log`, `test_log` |
| Việc sử dụng (Usage) | Ai xem báo cáo, xem khi nào? | Chưa có, vì Power BI chạy trên máy cá nhân |

# 10 Bảng tổng hợp (OLAP Cube) và dashboard Power BI

## 10.1 Bảng tổng hợp cube_taxi_trip

Bảng Fact có gần 90 triệu dòng, nên nếu dashboard tính trực tiếp trên đó thì sẽ chậm. Vì vậy nhóm cộng sẵn số liệu vào bảng `cube_taxi_trip`, chỉ còn 34.387 dòng. Bảng này gộp theo thời gian và 4 chiều khác: quận đón, nhà cung cấp, hình thức thanh toán và biểu giá.

```sql
GROUP BY
    ROLLUP (calendar_year, quarter_number, month_number),
    CUBE (borough_name, vendor_label, payment_type_name, rate_code_name)
```

- **ROLLUP** cộng số liệu theo từng cấp thời gian: tháng, quý, năm và toàn bộ.
- **CUBE** cộng số liệu cho mọi cách kết hợp 4 chiều còn lại. Chiều nào được gộp hết thì ghi là "ALL".

| Cấp thời gian | Số dòng |
|---|---|
| Tháng | 22.544 |
| Quý | 8.283 |
| Năm | 2.307 |
| Toàn bộ | 1.253 |
| Tổng | 34.387 |

Bảng chỉ lưu tổng và số chuyến, không lưu sẵn giá trị trung bình, vì lấy trung bình của các số trung bình sẽ ra kết quả sai. Ví dụ, doanh thu mỗi chuyến là 28,7749 USD năm 2024 và 28,9247 USD năm 2025. Lấy trung bình hai số này được 28,8498 USD, trong khi giá trị đúng là 28,8545 USD, vì năm 2025 có nhiều chuyến hơn.

## 10.2 Ví dụ các thao tác OLAP

Các ví dụ sau lấy số liệu từ `cube_taxi_trip`:

| Thao tác | Ví dụ | Kết quả (doanh thu) |
|---|---|---|
| Roll-up | Gộp tháng 01, 02, 03/2025 thành quý 1/2025 | 88,063 + 89,035 + 108,354 = 285,452 triệu USD |
| Drill-down | Từ năm 2025 xuống quý 1, rồi xuống tháng 03 | 1.303,89 → 285,45 → 108,35 triệu USD |
| Slice | Chỉ lấy tháng 05/2025 | 122,80 triệu USD |
| Dice | Năm 2025, quận Manhattan, trả bằng thẻ, nhà cung cấp CMT và VTS | 676,00 triệu USD |
| Pivot | Đặt quận ở hàng, năm ở cột | Manhattan: 849,96 (2024) và 959,97 (2025) triệu USD |

## 10.3 Dữ liệu cho Power BI

### 10.3.1 Các file được xuất

Pipeline xuất 15 file Parquet, tổng cộng khoảng 6,9 MB:

| File | Số dòng | Nội dung | Câu hỏi |
|---|---|---|---|
| `cube_taxi_trip` | 34.387 | Số liệu theo tháng, quận, nhà cung cấp, hình thức thanh toán, biểu giá | BQ01, BQ02, BQ03, BQ07–BQ11, BQ14 |
| `pbi_daily` | 228.336 | Số liệu theo ngày và giờ | BQ01, BQ02, BQ11, BQ13 |
| `pbi_hourly` | 61.569 | Lượt đón, lượt trả theo thứ và giờ | BQ02, BQ04, BQ13 |
| `pbi_trip_profile` | 340 | Nhóm khách, nhóm quãng đường, biểu giá | BQ05 |
| `pbi_od_routes` | 105.023 | Tuyến từ vùng đón đến vùng trả | BQ06 |
| `pbi_zone_map` | 682 | Lượt đón, lượt trả, doanh thu theo vùng | BQ07, BQ12 |
| `pbi_invalid_reason` | 1.494 | Lý do chuyến không hợp lệ | BQ14 |
| 7 bảng chiều và bảng hình vùng | 5–1.441 | Tên gọi, bộ lọc, vị trí trên bản đồ | Dùng chung |

### 10.3.2 Cách nối bảng và tính số liệu

- **Nối bảng:** các bảng số liệu được nối với các bảng chiều qua 20 quan hệ (Relationship). Nhờ vậy, một bộ lọc tác động được lên nhiều biểu đồ.
- **Tránh cộng trùng:** `cube_taxi_trip` có cả dòng tháng, quý, năm và dòng "ALL". Power BI chỉ lấy dòng theo tháng và bỏ các dòng "ALL", nên mỗi chuyến chỉ được tính một lần.
- **Tính tỷ lệ:** mọi tỷ lệ và trung bình đều lấy tổng chia cho số chuyến, đúng theo mục 10.1. Các công thức được viết bằng DAX, ngôn ngữ tính toán của Power BI.

## 10.4 Dashboard

Dashboard có 5 trang. Trang nào cũng có 4 bộ lọc: năm, tháng, quận và nhà cung cấp. Tên mỗi biểu đồ có ghi mã câu hỏi, ví dụ "BQ03 · Hình thức thanh toán".

### 10.4.1 Trang 1: Tổng quan

Trang này cho biết tình hình chung, trả lời một phần BQ01, BQ02, BQ03, BQ04, BQ07, BQ10, BQ11 và BQ14.

> [Chèn ảnh trang 1: Tổng quan]

*Hình 5: Trang Tổng quan.*

- **5 chỉ số chính:** số chuyến, số hành khách, doanh thu, doanh thu mỗi chuyến và tỷ lệ chuyến không hợp lệ, kèm đường biểu diễn theo tháng.
- **Bảng theo thời gian:** bấm dấu + để xem từ năm xuống quý, tháng, ngày (drill-down).

### 10.4.2 Trang 2: Doanh thu

Trang này cho biết doanh thu đến từ đâu và vào lúc nào (BQ02, BQ07, BQ11, BQ13).

> [Chèn ảnh trang 2: Doanh thu]

*Hình 6: Trang Doanh thu.*

- **Theo nơi đón:** doanh thu theo quận, nhà cung cấp và 10 vùng cao nhất. Bấm vào một quận thì các biểu đồ bên cạnh chỉ tính quận đó.
- **Theo thời gian:** xem từ tháng xuống ngày, hoặc từ khung giờ xuống từng giờ.

### 10.4.3 Trang 3: Thanh toán và tiền boa

Trang này so sánh hình thức thanh toán, tốc độ và tiền boa (BQ03, BQ08).

> [Chèn ảnh trang 3: Thanh toán & Tiền boa]

*Hình 7: Trang Thanh toán và tiền boa.*

- **Hình thức thanh toán:** tỷ trọng số chuyến theo quận và theo tháng.
- **Biểu giá:** tốc độ trung bình và tỷ lệ tiền boa trung bình. Tiền boa chỉ tính các chuyến trả bằng thẻ.

### 10.4.4 Trang 4: Đón, trả và tuyến

Trang này cho biết khách đi vào lúc nào, ở đâu và theo tuyến nào (BQ04, BQ05, BQ06, BQ12).

> [Chèn ảnh trang 4: Đón – Trả & Tuyến]

*Hình 8: Trang Đón, trả và tuyến.*

- **Thời điểm:** bảng màu theo thứ và khung giờ, xem riêng lượt đón hoặc lượt trả.
- **Nhóm khách:** số chuyến theo số khách và quãng đường.
- **Bản đồ và tuyến:** mỗi chấm là một vùng, chấm càng to thì càng nhiều lượt. Bên cạnh là 10 tuyến đông nhất. Phần này chỉ lọc được theo năm và quận.

### 10.4.5 Trang 5: Biến động và chất lượng

Trang này giải thích vì sao doanh thu thay đổi và vì sao có chuyến không hợp lệ (BQ09, BQ10, BQ11, BQ14).

> [Chèn ảnh trang 5: Biến động & Chất lượng]

*Hình 9: Trang Biến động và chất lượng.*

- **Doanh thu thay đổi:** tách thành phần do số chuyến và phần do số tiền mỗi chuyến, kèm mức thay đổi của từng khoản tiền. Bấm vào một tháng để xem tháng đó.
- **Tăng trưởng:** so với tháng trước (MoM) và so với cùng kỳ năm trước (YoY).
- **Chất lượng dữ liệu:** tỷ lệ chuyến không hợp lệ theo tháng, theo lý do, theo hình thức thanh toán và theo quận.

# 11 Kết quả và kết luận

## 11.1 Đối chiếu số dòng

Cả 24 tháng (01/2024–12/2025) đã được nạp vào kho. Số dòng qua từng bước như sau:

| Bước | Số dòng | Ghi chú |
|---|---|---|
| 24 file nguồn | 89.892.322 | Tổng cộng 1.452,4 MB |
| Bảng gốc `yellow_trip` | 89.892.322 | Bằng file nguồn |
| Dòng trùng hoàn toàn | −5 | Bị loại (TV01) |
| Giờ đón ngoài 2024–2025 | −59 | Bị loại (TV03) |
| Bảng `fact_taxi_trip` | 89.892.258 | 89.892.322 − 5 − 59 |
| Bảng `cube_taxi_trip` | 34.387 | Tổng số chuyến, số khách và doanh thu bằng bảng Fact |

## 11.2 Các chỉ tiêu chính

| Chỉ tiêu | 2024 | 2025 | Cả 24 tháng |
|---|---|---|---|
| Số chuyến ghi nhận | 41.169.681 | 48.722.577 | 89.892.258 |
| Số chuyến hợp lệ | 39.709.885 | 44.176.450 | 83.886.335 |
| Số hành khách | 48.000.397 | 45.664.145 | 93.664.542 |
| Doanh thu (triệu USD) | 1.145,45 | 1.303,89 | 2.449,34 |
| Doanh thu mỗi chuyến (USD) | 28,77 | 28,92 | 28,85 |
| Tiền âm (triệu USD) | −17,02 | −24,81 | −41,83 |
| Tỷ lệ chuyến không hợp lệ | 3,55% | 9,33% | 6,68% |
| Tỷ lệ chuyến giá linh hoạt | 9,94% | 23,83% | 17,47% |
| Tỷ lệ chuyến có số khách | 89,73% | 79,41% | 84,29% |

Năm 2025, số chuyến tăng 18,35% và doanh thu tăng 13,83%. Tuy nhiên, dữ liệu năm 2025 cũng thiếu và lỗi nhiều hơn, nên cần chú ý khi so sánh hai năm.

## 11.3 Trả lời 14 câu hỏi nghiệp vụ

Mỗi mục gồm câu trả lời và câu truy vấn SQL cho ra số liệu chính. Muốn xem chi tiết hơn hoặc gọn hơn thì thêm hoặc bớt cột ở SELECT và GROUP BY. Với ROLLUP và GROUPING SETS, ô trống (NULL) nghĩa là dòng đó đã cộng gộp theo cột ấy. Các cột đếm 0/1 như `revenue_eligible_count` được giải thích ở mục 4.6.

### 11.3.1 BQ01: Số chuyến và số hành khách

- **Số chuyến:** năm 2025 có 48,72 triệu chuyến, tăng 18,35%. Trung bình mỗi ngày có 112.485 chuyến năm 2024 và 133.487 chuyến năm 2025.
- **Số hành khách:** giảm từ 48,00 xuống 45,66 triệu. Điều này không có nghĩa là ít khách hơn, vì tỷ lệ chuyến có ghi số khách giảm từ 89,73% xuống 79,41%.
- **Ngày đặc biệt:** nhiều chuyến nhất là 01/11/2025 (183.035 chuyến), ít nhất là 25/12/2024 (54.764 chuyến).

Câu truy vấn:

```sql
SELECT d.calendar_year, d.year_month, d.full_date,
       SUM(f.recorded_trip_count) AS so_chuyen,
       SUM(f.passenger_count * f.passenger_eligible_count) AS so_khach
FROM dds.fact_taxi_trip f
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
GROUP BY ROLLUP (d.calendar_year, d.year_month, d.full_date)
ORDER BY d.calendar_year, d.year_month, d.full_date;
```

### 11.3.2 BQ02: Doanh thu theo quận và nhà cung cấp

| Nhà cung cấp | Doanh thu (triệu USD) | Tỷ trọng | Mỗi chuyến (USD) |
|---|---|---|---|
| VTS | 1.914,80 | 78,18% | 29,29 |
| CMT | 519,80 | 21,22% | 27,42 |
| Helix | 13,89 | 0,57% | 26,26 |
| Myle | 0,85 | 0,03% | 33,26 |

- Doanh thu của CMT có thể thấp hơn thực tế, vì CMT thường không cộng một số phụ phí vào tổng tiền (mục 3.2).
- Ngày có doanh thu cao nhất là 11/12/2025, đạt 6,05 triệu USD.

Câu truy vấn doanh thu theo nhà cung cấp:

```sql
SELECT v.vendor_label,
       SUM(f.total_amount * f.revenue_eligible_count) AS doanh_thu,
       SUM(f.total_amount * f.revenue_eligible_count)
         / SUM(f.revenue_eligible_count) AS moi_chuyen
FROM dds.fact_taxi_trip f
JOIN dds.dim_vendor v ON f.vendor_key = v.vendor_key
GROUP BY v.vendor_label
ORDER BY doanh_thu DESC;
```

Có thể xem đến từng quận và từng giờ. Ví dụ, lúc 18 giờ ngày 14/05/2025 ở Manhattan, VTS thu 239.948,18 USD và CMT thu 58.752,64 USD:

```sql
SELECT l.borough_name, v.vendor_label, d.full_date, t.hour_number,
       SUM(f.total_amount * f.revenue_eligible_count) AS doanh_thu
FROM dds.fact_taxi_trip f
JOIN dds.dim_location l ON f.pickup_location_key = l.location_key
JOIN dds.dim_vendor v ON f.vendor_key = v.vendor_key
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
JOIN dds.dim_time t ON f.pickup_time_key = t.time_key
WHERE l.borough_name = 'Manhattan'
  AND d.full_date = '2025-05-14' AND t.hour_number = 18
GROUP BY l.borough_name, v.vendor_label, d.full_date, t.hour_number;
```

### 11.3.3 BQ03: Hình thức thanh toán

- **Toàn kỳ:** thẻ 68,42%, giá linh hoạt 17,47%, tiền mặt 11,34%, tranh chấp 2,10%, không thu tiền 0,67%.
- **Theo quận:** giá linh hoạt tăng mạnh ở Brooklyn (45,02% lên 73,53%) và Bronx (38,45% lên 63,18%). Ở Manhattan, tỷ lệ này tăng từ 9,93% lên 22,17%, thẻ vẫn chiếm nhiều nhất (65,84% năm 2025).

Câu truy vấn:

```sql
SELECT l.borough_name, d.calendar_year, p.payment_type_name,
       SUM(f.recorded_trip_count) AS so_chuyen,
       100.0 * SUM(f.recorded_trip_count)
         / SUM(SUM(f.recorded_trip_count))
           OVER (PARTITION BY l.borough_name, d.calendar_year) AS ty_trong
FROM dds.fact_taxi_trip f
JOIN dds.dim_location l ON f.pickup_location_key = l.location_key
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
JOIN dds.dim_payment_type p ON f.payment_type_key = p.payment_type_key
GROUP BY l.borough_name, d.calendar_year, p.payment_type_name;
```

### 11.3.4 BQ04: Thời điểm đông khách

- **Khung giờ:** lượt đón nhiều nhất vào buổi chiều 12:00–16:59 (25,47 triệu) và buổi tối 17:00–20:59 (23,39 triệu).
- **Thứ:** đông nhất là thứ Năm (13,91 triệu lượt đón), ít nhất là thứ Hai (11,06 triệu).
- **Tháng:** tháng 05/2025 nhiều nhất, với 4,59 triệu lượt đón và 4,53 triệu lượt trả.
- **Lượt trả:** đông nhất vào tối thứ Năm (3,86 triệu).

Câu truy vấn lượt đón (với lượt trả, thay các cột pickup bằng cột dropoff):

```sql
SELECT t.time_period, d.day_of_week_name, d.year_month,
       SUM(f.pickup_eligible_count) AS luot_don
FROM dds.fact_taxi_trip f
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
JOIN dds.dim_time t ON f.pickup_time_key = t.time_key
GROUP BY GROUPING SETS (
    (t.time_period), (d.day_of_week_name), (d.year_month))
ORDER BY luot_don DESC;
```

### 11.3.5 BQ05: Nhóm khách, biểu giá và quãng đường

- **Nhóm khách:** đi một mình chiếm 66,6% số chuyến hợp lệ, nhóm 2–4 khách 16,7%, nhóm từ 5 khách 1,0%, còn 15,7% không rõ số khách.
- **Phổ biến nhất:** đi một mình, giá tiêu chuẩn (Standard Rate), dưới 2 dặm, với 31,86 triệu chuyến.
- **Chuyến sân bay JFK:** phần lớn dài từ 10 dặm trở lên. Ở nhóm quãng đường này có 1,50 triệu chuyến một khách và 0,92 triệu chuyến 2–4 khách. Nhóm 2–4 khách bằng khoảng 61% nhóm một khách, trong khi tính chung mọi chuyến chỉ khoảng 25%.

Câu truy vấn:

```sql
SELECT tp.passenger_group, r.rate_code_name, tp.distance_band,
       SUM(f.valid_trip_count) AS so_chuyen
FROM dds.fact_taxi_trip f
JOIN dds.dim_trip_profile tp ON f.trip_profile_key = tp.trip_profile_key
JOIN dds.dim_rate_code r ON f.rate_code_key = r.rate_code_key
GROUP BY tp.passenger_group, r.rate_code_name, tp.distance_band
ORDER BY so_chuyen DESC;
```

### 11.3.6 BQ06: Tuyến phổ biến nhất

- Đông nhất là Upper East Side South → Upper East Side North với 566.134 chuyến (0,67%). Chiều ngược lại đứng thứ hai với 484.977 chuyến (0,58%).
- Cả 10 tuyến đứng đầu đều nằm trong Manhattan.

Câu truy vấn:

```sql
SELECT di.zone_name AS vung_don, den.zone_name AS vung_tra,
       SUM(f.valid_trip_count) AS so_chuyen,
       100.0 * SUM(f.valid_trip_count)
         / SUM(SUM(f.valid_trip_count)) OVER () AS ty_trong
FROM dds.fact_taxi_trip f
JOIN dds.dim_location di ON f.pickup_location_key = di.location_key
JOIN dds.dim_location den ON f.dropoff_location_key = den.location_key
GROUP BY di.location_id, di.zone_name, den.location_id, den.zone_name
ORDER BY so_chuyen DESC
LIMIT 10;
```

### 11.3.7 BQ07: Doanh thu theo quận và vùng

- **Quận:** Manhattan 1.809,93 triệu USD (73,89%), Queens 545,82 triệu USD (22,28%), Brooklyn 65,97 triệu USD (2,69%), Bronx 15,72 triệu USD (0,64%).
- **Vùng:** cao nhất là sân bay JFK (303,59 triệu USD), sân bay LaGuardia (171,56 triệu USD) và Midtown Center (98,53 triệu USD). Hai sân bay chiếm khoảng 87% doanh thu của Queens.

Câu truy vấn:

```sql
SELECT l.borough_name, l.zone_name,
       SUM(f.total_amount * f.revenue_eligible_count) AS doanh_thu
FROM dds.fact_taxi_trip f
JOIN dds.dim_location l ON f.pickup_location_key = l.location_key
GROUP BY ROLLUP (l.borough_name, l.zone_name)
ORDER BY doanh_thu DESC;
```

### 11.3.8 BQ08: Tiền boa và tốc độ theo biểu giá

| Biểu giá | Tốc độ trung bình (dặm/giờ) | Tiền boa trung bình |
|---|---|---|
| Standard Rate | 10,20 | 25,81% |
| JFK | 22,46 | 20,03% |
| Newark | 25,39 | 19,39% |
| Nassau or Westchester | 29,48 | 16,06% |
| Tất cả biểu giá | 10,96 | 24,98% |

- Các biểu giá đi xa chạy nhanh hơn nhưng tỷ lệ tiền boa thấp hơn giá tiêu chuẩn.
- Tiền boa chỉ tính trên chuyến trả bằng thẻ. Mã biểu giá 99 (không rõ) có 1,23 triệu chuyến thẻ nhưng tiền boa gần bằng 0, nên kéo mức trung bình chung xuống.

Câu truy vấn:

```sql
SELECT r.rate_code_name,
       SUM(f.trip_speed_mph * f.speed_eligible_count)
         / SUM(f.speed_eligible_count) AS toc_do_tb,
       SUM(f.tip_percentage * f.tip_eligible_count)
         / NULLIF(SUM(f.tip_eligible_count), 0) AS tien_boa_tb
FROM dds.fact_taxi_trip f
JOIN dds.dim_rate_code r ON f.rate_code_key = r.rate_code_key
GROUP BY ROLLUP (r.rate_code_name);
```

### 11.3.9 BQ09: So sánh tháng 5 và tháng 6

| Tháng 5 so với tháng 6 | 2024 | 2025 |
|---|---|---|
| Doanh thu | +6,44 triệu USD (+6,52%) | +5,52 triệu USD (+4,71%) |
| Phần do số chuyến | +5,36 triệu USD | +6,35 triệu USD |
| Phần do tiền mỗi chuyến | +1,08 triệu USD | −0,83 triệu USD |
| Doanh thu mỗi ngày (tháng 5 / tháng 6) | 3,40 / 3,29 triệu USD | 3,96 / 3,91 triệu USD |

- Cả hai năm, tháng 5 đều cao hơn, chủ yếu do có nhiều chuyến hơn. Tháng 5 dài hơn một ngày, và số chuyến mỗi ngày cũng cao hơn tháng 6.
- Năm 2025, 28,17% mức giảm của tiền mỗi chuyến nằm ở phần lệch, nên chưa thể quy hết cho một khoản tiền cụ thể.

Câu truy vấn (n là số chuyến, r là doanh thu của tháng):

```sql
WITH thang AS (
    SELECT d.calendar_year AS nam, d.month_number AS thang,
           COUNT(*) AS n, SUM(f.total_amount) AS r
    FROM dds.fact_taxi_trip f
    JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
    WHERE d.month_number IN (5, 6) AND f.revenue_eligible_count = 1
    GROUP BY d.calendar_year, d.month_number
)
SELECT t5.nam,
       t5.r - t6.r AS chenh_lech,
       (t5.n - t6.n) * t6.r / t6.n AS do_so_chuyen,
       t5.n * (t5.r / t5.n - t6.r / t6.n) AS do_tien_moi_chuyen,
       t5.r / 31 AS moi_ngay_t5, t6.r / 30 AS moi_ngay_t6
FROM thang t5
JOIN thang t6 ON t5.nam = t6.nam AND t5.thang = 5 AND t6.thang = 6;
```

### 11.3.10 BQ10: Khoản làm doanh thu mỗi chuyến tăng

Tháng 12/2024 so với tháng 11/2024 là ví dụ đúng với câu hỏi: số chuyến tính doanh thu chỉ tăng 0,21% nhưng doanh thu tăng 3,42% (+3,44 triệu USD). Trong đó 3,23 triệu USD đến từ tiền mỗi chuyến. Doanh thu mỗi chuyến tăng từ 28,62 lên 29,54 USD:

| Khoản | Thay đổi mỗi chuyến (USD) |
|---|---|
| Giá cước | +0,6656 |
| Tiền boa | +0,1630 |
| Phụ phí theo giờ (Extra) | +0,0516 |
| Phụ phí ùn tắc | +0,0259 |
| Phí cầu đường | +0,0216 |
| Các khoản khác | −0,0048 |
| Phần lệch | −0,0054 |
| **Tổng** | **+0,9175** |

Giá cước và tiền boa là hai nguyên nhân chính. Phần lệch rất nhỏ, nên cách giải thích này đáng tin.

Câu truy vấn:

```sql
WITH tb AS (
    SELECT d.year_month AS thang, COUNT(*) AS n,
           SUM(f.total_amount) / COUNT(*) AS tong_tien,
           SUM(f.fare_amount) / COUNT(*) AS gia_cuoc,
           SUM(f.tip_amount) / COUNT(*) AS tien_boa,
           SUM(f.extra_amount) / COUNT(*) AS phu_phi_gio,
           SUM(f.congestion_surcharge) / COUNT(*) AS un_tac,
           SUM(f.tolls_amount) / COUNT(*) AS cau_duong,
           SUM(f.amount_residual) / COUNT(*) AS phan_lech
    FROM dds.fact_taxi_trip f
    JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
    WHERE d.year_month IN ('2024-11', '2024-12')
      AND f.revenue_eligible_count = 1
    GROUP BY d.year_month
)
SELECT t12.n - t11.n AS so_chuyen_tang,
       t12.tong_tien - t11.tong_tien AS tong_tien,
       t12.gia_cuoc - t11.gia_cuoc AS gia_cuoc,
       t12.tien_boa - t11.tien_boa AS tien_boa,
       t12.phu_phi_gio - t11.phu_phi_gio AS phu_phi_gio,
       t12.un_tac - t11.un_tac AS un_tac,
       t12.cau_duong - t11.cau_duong AS cau_duong,
       t12.phan_lech - t11.phan_lech AS phan_lech
FROM tb t11
JOIN tb t12 ON t11.thang = '2024-11' AND t12.thang = '2024-12';
```

### 11.3.11 BQ11: Tăng trưởng theo tháng và theo năm

- **So với cùng kỳ (YoY):** cả 12 tháng của năm 2025 đều tăng doanh thu, thấp nhất là tháng 11 (+5,78%), cao nhất là tháng 12 (+27,74%).
- **So với tháng trước (MoM):** giảm mạnh nhất vào tháng 01/2025 (−15,39%), tăng mạnh nhất vào tháng 12/2025 (+24,89%).
- Từ tháng 1 đến tháng 11/2025, doanh thu tăng chậm hơn số chuyến. Một phần vì tỷ lệ chuyến đủ điều kiện tính doanh thu giảm từ 96–97% năm 2024 xuống 89–94%. Tháng 12/2025, tỷ lệ này trở lại 97,64%.
- Từ tháng 01/2025 có thêm phí CBD, trung bình 0,49–0,56 USD mỗi chuyến.

Câu truy vấn (LAG lấy doanh thu của 1 tháng trước và 12 tháng trước):

```sql
WITH thang AS (
    SELECT d.year_month,
           SUM(f.total_amount * f.revenue_eligible_count) AS r
    FROM dds.fact_taxi_trip f
    JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
    GROUP BY d.year_month
)
SELECT year_month, r AS doanh_thu,
       100 * (r / LAG(r, 1) OVER (ORDER BY year_month) - 1) AS mom,
       100 * (r / LAG(r, 12) OVER (ORDER BY year_month) - 1) AS yoy
FROM thang
ORDER BY year_month;
```

### 11.3.12 BQ12: Phân bố trên bản đồ

- **Lượt đón:** 89.643.014 lượt (99,72%) nằm trong 263 vùng có hình. Đông nhất là sân bay JFK (4,05 triệu), Upper East Side South (4,04 triệu) và Midtown Center (4,00 triệu).
- **Lượt trả:** 88.656.699 lượt nằm trên bản đồ.
- **Ngoài bản đồ:** 249.244 lượt đón và 675.745 lượt trả thuộc vùng 264 và 265.

Câu truy vấn lượt đón (`has_geometry` bằng 0 là vùng ngoài bản đồ; với lượt trả, thay các cột pickup bằng cột dropoff):

```sql
SELECT l.has_geometry, l.zone_name,
       SUM(f.pickup_eligible_count) AS luot_don
FROM dds.fact_taxi_trip f
JOIN dds.dim_location l ON f.pickup_location_key = l.location_key
GROUP BY ROLLUP (l.has_geometry, l.zone_name)
ORDER BY luot_don DESC;
```

### 11.3.13 BQ13: Doanh thu theo quận, tháng và giờ

- **Theo giờ:** cao nhất lúc 17 giờ (174,11 triệu USD) và 18 giờ (173,70 triệu USD), thấp nhất lúc 4 giờ sáng (17,64 triệu USD).
- **Theo tháng:** Manhattan luôn chiếm nhiều nhất, từ 69,1% (08/2025) đến 76,8% (02/2025).

Câu truy vấn:

```sql
SELECT t.hour_number, d.year_month, l.borough_name,
       SUM(f.total_amount * f.revenue_eligible_count) AS doanh_thu
FROM dds.fact_taxi_trip f
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
JOIN dds.dim_time t ON f.pickup_time_key = t.time_key
JOIN dds.dim_location l ON f.pickup_location_key = l.location_key
GROUP BY GROUPING SETS (
    (t.hour_number), (d.year_month, l.borough_name))
ORDER BY doanh_thu DESC;
```

### 11.3.14 BQ14: Chuyến không hợp lệ và lý do

Có 6.005.923 chuyến không hợp lệ (6,68%), tăng từ 3,55% năm 2024 lên 9,33% năm 2025:

| Lý do | 2024 | 2025 | Tỷ trọng cả kỳ |
|---|---|---|---|
| Giá cước âm hoặc tổng tiền từ 0 trở xuống | 738.946 | 2.860.395 | 59,93% |
| Quãng đường từ 0 trở xuống | 776.303 | 1.402.957 | 36,29% |
| Thời lượng từ 0 trở xuống hoặc trên 24 giờ | 13.740 | 546.656 | 9,33% |
| Quãng đường trên 100 dặm | 1.613 | 2.870 | 0,07% |

Một chuyến có thể có nhiều lý do, nên tỷ trọng cộng lại lớn hơn 100%. Tỷ lệ năm 2025 tăng chủ yếu do hai nhóm:

- **Chuyến giá linh hoạt:** chiếm 2.047.912 trong 2.860.395 chuyến lỗi tiền của năm 2025. Tính cả kỳ, 20,12% chuyến giá linh hoạt không hợp lệ, so với 3,84% ở các chuyến còn lại.
- **Nhà cung cấp Helix:** cả 536.131 chuyến đều có giờ trả trùng giờ đón, nên thời lượng bằng 0 và không chuyến nào hợp lệ. Gần như toàn bộ số này nằm ở năm 2025.

Ngoài ra, 32.929.089 chuyến có ít nhất một cột đánh dấu lỗi, nhưng 27.656.429 chuyến trong số đó vẫn hợp lệ. Lỗi thường gặp là thiếu số khách, thiếu phụ phí hoặc tổng tiền bị lệch.

Câu truy vấn:

```sql
SELECT d.calendar_year, v.vendor_label,
       COUNT(*) AS so_chuyen,
       COUNT(*) FILTER (WHERE valid_trip_count = 0) AS khong_hop_le,
       COUNT(*) FILTER (WHERE fare_amount < 0
                           OR total_amount <= 0) AS loi_tien,
       COUNT(*) FILTER (WHERE (fare_amount < 0 OR total_amount <= 0)
                          AND is_flex_fare = 1) AS loi_tien_flex,
       COUNT(*) FILTER (WHERE trip_distance <= 0) AS loi_quang_duong,
       COUNT(*) FILTER (WHERE trip_duration_seconds <= 0
                 OR trip_duration_seconds > 86400) AS loi_thoi_luong,
       COUNT(*) FILTER (WHERE trip_distance > 100) AS tren_100_dam
FROM dds.fact_taxi_trip f
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
JOIN dds.dim_vendor v ON f.vendor_key = v.vendor_key
GROUP BY GROUPING SETS ((d.calendar_year), (v.vendor_label), ());
```

## 11.4 Kết luận

### 11.4.1 Kết quả đạt được

- Xây dựng được hệ thống BI hoàn chỉnh, từ file nguồn đến kho dữ liệu, bảng tổng hợp và dashboard Power BI.
- Nạp đủ 24 tháng với 89.892.322 dòng, giải thích được từng dòng bị loại, trong điều kiện DuckDB chỉ dùng 2 GB RAM.
- Pipeline 17 bước chỉ nạp tháng mới, nhận ra file được đăng lại và chạy lại được sau khi lỗi. Lần chạy gần nhất đạt cả 57 kiểm thử.
- Dashboard 5 trang có biểu đồ cho cả 14 câu hỏi.

### 11.4.2 Hạn chế

- Dữ liệu của TLC không có chi phí và lộ trình, cũng không giải thích các khoản tiền âm hay phần lệch.
- Doanh thu theo nhà cung cấp mới xem được đến cấp quận, chưa đến từng vùng.
- Chưa giữ phiên bản cũ của file và chưa theo dõi được từng file khi lỗi (mục 8.6).
- Chưa biết ai xem báo cáo và xem khi nào, vì Power BI chạy trên máy cá nhân.

### 11.4.3 Hướng phát triển

- Tô màu bản đồ theo ranh giới từng vùng, thay cho các chấm tròn.
- Thêm dữ liệu Green Taxi và xe công nghệ (FHV), dùng chung các bảng chiều ngày, giờ và địa điểm.
- Lưu lại các phiên bản cũ của file, theo dõi trạng thái nạp của từng file.
- Đưa dashboard lên Power BI Service để chia sẻ và theo dõi việc sử dụng.
