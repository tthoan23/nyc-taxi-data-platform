ĐẠI HỌC QUỐC GIA THÀNH PHỐ HỒ CHÍ MINH

TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN

KHOA CÔNG NGHỆ THÔNG TIN

**BÁO CÁO ĐỒ ÁN THỰC HÀNH**

**Chủ đề: Xây dựng hệ thống BI phân tích hoạt động vận tải và doanh thu Yellow Taxi tại thành phố New York giai đoạn 2024–2025**

**Môn học: HỆ THỐNG THÔNG TIN PHỤC VỤ TRÍ TUỆ KINH DOANH**

| Mã nhóm | MSSV | Họ và tên |
| :---- | :---- | :---- |
| NHÓM 9 | 23127038 | Lê Võ Phú Danh |
|  | 23127046 | Tôn Thất Hoàn |
|  | 22127356 | Trần Nguyễn Lộc Quý |
|  | 23127495 | Nguyễn Minh Tiến |

Ngày 29 tháng 11 năm 2026

Mục lục

[**1 Tổng quan đề tài	3**](#1-tổng-quan-đề-tài)

[1.1 Bối cảnh	3](#1.1-bối-cảnh)

[1.2 Đối tượng sử dụng	3](#1.2-đối-tượng-sử-dụng)

[1.3 Phạm vi và giới hạn	3](#1.3-phạm-vi-và-giới-hạn)

[1.4 Yêu cầu	4](#1.4-yêu-cầu)

[**2 Câu hỏi nghiệp vụ và KPI	5**](#2-câu-hỏi-nghiệp-vụ-và-kpi)

[2.1 Câu hỏi nghiệp vụ	5](#2.1-câu-hỏi-nghiệp-vụ)

[2.2 Định nghĩa doanh thu	6](#2.2-định-nghĩa-doanh-thu)

[2.3 Quy tắc thời gian và địa lý	6](#2.3-quy-tắc-thời-gian-và-địa-lý)

[**3 Dữ liệu nguồn và Data Profiling	7**](#3-dữ-liệu-nguồn-và-data-profiling)

[3.1 Các bảng nguồn	7](#3.1-các-bảng-nguồn)

[3.2 Phát hiện chính và cách xử lý	7](#3.2-phát-hiện-chính-và-cách-xử-lý)

[3.3 Ảnh hưởng đến thiết kế	9](#3.3-ảnh-hưởng-đến-thiết-kế)

[**4 Quy trình nghiệp vụ và grain	11**](#4-quy-trình-nghiệp-vụ-và-grain)

[4.1 Quy trình nghiệp vụ	11](#4.1-quy-trình-nghiệp-vụ)

[4.2 Grain của Fact Taxi Trip	11](#4.2-grain-của-fact-taxi-trip)

[4.3 Grain của các dimension	11](#4.3-grain-của-các-dimension)

[4.4 Định danh và khử trùng	12](#4.4-định-danh-và-khử-trùng)

[4.5 Cờ chất lượng	12](#4.5-cờ-chất-lượng)

[4.6 Các tập dòng dùng để tính KPI	13](#4.6-các-tập-dòng-dùng-để-tính-kpi)

[**5 Dimensions và hierarchies	15**](#5-dimensions-và-hierarchies)

[5.1 Danh sách dimension và hierarchy	15](#5.1-danh-sách-dimension-và-hierarchy)

[5.2 Dim Date	16](#5.2-dim-date)

[5.3 Dim Time	16](#5.3-dim-time)

[5.4 Dim Location	16](#5.4-dim-location)

[5.5 Bảng hình học dim\_location\_geometry	17](#5.5-bảng-hình-học-dim_location_geometry)

[5.6 Dim Vendor, Rate Code, Payment Type	17](#5.6-dim-vendor,-rate-code,-payment-type)

[5.7 Dim Trip Profile	18](#5.7-dim-trip-profile)

[5.8 Cấp khóa thay thế ổn định	19](#5.8-cấp-khóa-thay-thế-ổn-định)

[**6 Thiết kế kho dữ liệu	21**](#6-thiết-kế-kho-dữ-liệu)

[6.1 Lược đồ Star Schema	21](#6.1-lược-đồ-star-schema)

[6.2 Fact Taxi Trip	22](#6.2-fact-taxi-trip)

[6.3 Phân loại measure	23](#6.3-phân-loại-measure)

[6.4 Truy vết yêu cầu: câu hỏi → dimension → thao tác OLAP	23](#6.4-truy-vết-yêu-cầu:-câu-hỏi-→-dimension-→-thao-tác-olap)

[6.5 Công thức KPI	24](#6.5-công-thức-kpi)

[6.6 Quy tắc thời lượng, tốc độ, tip	25](#6.6-quy-tắc-thời-lượng,-tốc-độ,-tip)

[6.7 Tuyến đường phổ biến	26](#6.7-tuyến-đường-phổ-biến)

[6.8 So sánh MoM và YoY	26](#6.8-so-sánh-mom-và-yoy)

[6.9 Phân rã biến động doanh thu	26](#6.9-phân-rã-biến-động-doanh-thu)

[**7 Kiến trúc kho dữ liệu	28**](#7-kiến-trúc-kho-dữ-liệu)

# **1 Tổng quan đề tài** {#1-tổng-quan-đề-tài}

## **1.1 Bối cảnh** {#1.1-bối-cảnh}

Yellow Taxi là một trong những phương tiện vận tải hành khách chính của New York. Cơ quan NYC Taxi and Limousine Commission (TLC) công bố dữ liệu từng chuyến đi, gồm thời gian, điểm đón/trả, số hành khách, quãng đường, giá cước, phụ phí và hình thức thanh toán.

Dữ liệu có hàng chục triệu dòng mỗi năm, cách ghi nhận khác nhau giữa các Vendor và schema thay đổi theo năm (ví dụ phí CBD chỉ xuất hiện từ 2025). Đồ án xây dựng kho dữ liệu đa chiều, quy trình ETL tự động và dashboard để phân tích sản lượng, doanh thu và luồng di chuyển, đồng thời kiểm soát chất lượng dữ liệu.

## **1.2 Đối tượng sử dụng** {#1.2-đối-tượng-sử-dụng}

Hệ thống giả định phục vụ NYC TLC; đây không phải sản phẩm do TLC đặt hàng.

| Đối tượng | Nhu cầu |
| :---- | :---- |
| Quản lý vận tải | Theo dõi số chuyến, doanh thu, tăng trưởng |
| Chuyên viên phân tích | Giải thích biến động theo MoM, YoY, cơ cấu giá cước |
| Chuyên viên quy hoạch | Xác định khu vực và giờ cao điểm, tuyến phổ biến |
| Chuyên viên chất lượng dữ liệu | Theo dõi dữ liệu thiếu, ngoại lai, sai lệch theo Vendor |

## **1.3 Phạm vi và giới hạn** {#1.3-phạm-vi-và-giới-hạn}

**Phạm vi.** Nhóm dùng 24 file Parquet tháng 01/2024–12/2025 (89.892.322 bản ghi), cùng Taxi Zones Lookup và Taxi Zones Boundary. Thiết kế vẫn mở rộng được nhờ Incremental Load theo tháng và Dim Date có thể kéo dài.

**Giới hạn dữ liệu.**

* Không có mã hành khách, tài xế hay phương tiện, nên số hành khách không phải số khách duy nhất.  
* VendorID là nhà cung cấp công nghệ, không phải hãng taxi. Dữ liệu không có chi phí nên không tính lợi nhuận.  
* Tip tiền mặt không được ghi nhận đầy đủ; tổng tiền không phải doanh thu thuần.  
* OD chỉ là cặp vùng đón/trả, không phải lộ trình GPS.  
* Cách ghi nhận khoản tiền âm và phụ phí chưa được TLC xác nhận. Giá trị thiếu không được tự điền 0\.

## **1.4 Yêu cầu** {#1.4-yêu-cầu}

| Nhóm yêu cầu | Nội dung |
| :---- | :---- |
| Phân tích | Số chuyến, hành khách, doanh thu, tốc độ, khoảng cách, thanh toán; so sánh MoM, YoY; phân rã biến động doanh thu |
| OLAP | Lọc theo thời gian, địa lý, Vendor, Rate Code, Payment Type; drill-down, roll-up |
| ETL | Full Load, Incremental Load, chạy lại không sinh dòng trùng |
| Chất lượng | Kiểm thử khóa, grain, miền giá trị, đối soát số dòng |
| Truy vết | Metadata file, batch, phiên bản quy tắc, nhật ký kiểm thử |
| Công cụ | Python, DuckDB, GeoPandas, Mage, dbt, Power BI |

# **2 Câu hỏi nghiệp vụ và KPI** {#2-câu-hỏi-nghiệp-vụ-và-kpi}

## **2.1 Câu hỏi nghiệp vụ** {#2.1-câu-hỏi-nghiệp-vụ}

Các câu hỏi dưới đây lấy từ yêu cầu cơ bản và nâng cao của đề bài. Mã BQ được dùng xuyên suốt báo cáo để truy vết từ câu hỏi đến thiết kế.

| Mã | Câu hỏi | KPI | Xem theo |
| :---- | :---- | :---- | :---- |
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

## **2.2 Định nghĩa doanh thu** {#2.2-định-nghĩa-doanh-thu}

Dữ liệu không có chi phí, và total\_amount đã gồm thuế, phí cầu đường và tip, nên Revenue là tổng giá trị giao dịch, không phải doanh thu thuần. Nhóm dùng các chỉ tiêu sau:

| Chỉ tiêu | Định nghĩa |
| :---- | :---- |
| Recorded Transaction Amount | Tổng total\_amount của mọi dòng trong Fact, giữ dấu âm |
| Revenue | Tổng total\_amount trên các dòng Revenue Eligible (mục 4.6) |
| Revenue per Trip | Revenue chia số dòng Revenue Eligible |
| Negative Amount | Tổng total\_amount âm, báo cáo riêng; không gọi là hoàn tiền vì TLC chưa xác nhận (TV05) |

Các quy tắc đi kèm:

* Dùng total\_amount nguồn, không tự tính lại từ các thành phần. Phần lệch được lưu thành cột amount\_residual (TV08): amount\_residual khác 0 ở 28.849.324 dòng (32,09%), trong đó lệch quá 0,01 USD ở 28.848.620 dòng. Các dòng lệch đúng 0,01 USD (704 dòng) coi là sai số làm tròn.  
* Payment Type 3 (No Charge) và 4 (Dispute) loại khỏi Revenue, nhưng vẫn nằm trong Recorded Transaction Amount và trong số chuyến theo hình thức thanh toán của BQ03 (TV06).  
* Revenue Eligible không xét quãng đường (TV07). Có 2.049.664 dòng có quãng đường ≤ 0 nhưng total\_amount \> 0; 1.705.185 dòng trong số đó thỏa các điều kiện doanh thu còn lại, tổng 58,58 triệu USD. Các số này đo trên dữ liệu thô; trong Fact là 2.049.661 và 1.705.182 dòng (tổng vẫn 58,58 triệu USD) vì 64 dòng bị loại ở TV03 và TV01 (mục 4.4). Các dòng này được tính vào doanh thu nhưng không tính vào số chuyến hợp lệ, quãng đường và tốc độ.  
* So sánh giữa các Vendor cần kèm cảnh báo: VendorID 1 không cộng một số phụ phí vào total\_amount (mục 3.2).

## **2.3 Quy tắc thời gian và địa lý** {#2.3-quy-tắc-thời-gian-và-địa-lý}

Số chuyến và doanh thu tính theo thời điểm và vùng đón. Ví dụ: chuyến Queens → Manhattan tính cho Queens. Riêng Drop-off Count dùng thời điểm và vùng trả. Hai góc nhìn này không được cộng chung. Dashboard phải ghi rõ đang lọc theo thời điểm đón hay trả.

# **3 Dữ liệu nguồn và Data Profiling** {#3-dữ-liệu-nguồn-và-data-profiling}

## **3.1 Các bảng nguồn** {#3.1-các-bảng-nguồn}

| Nguồn | Định dạng | Quy mô | Nội dung | Dùng làm |
| :---- | :---- | :---- | :---- | :---- |
| Yellow Taxi 2024 | Parquet (12 file) | 41.169.720 dòng | Mỗi dòng là một chuyến taxi | Fact |
| Yellow Taxi 2025 | Parquet (12 file) | 48.722.602 dòng | Như trên | Fact |
| Taxi Zones Lookup | CSV | 265 dòng | Mã vùng, tên Zone, Borough | Dim Location |
| Taxi Zones Boundary | Shapefile | 263 hình | Ranh giới từng vùng | Bảng hình học, bản đồ |

Tổng cộng 89.892.322 chuyến. Quan hệ giữa các nguồn:

* Chuyến đi nối với Lookup qua PULocationID (vùng đón) và DOLocationID (vùng trả). Không có mã vùng nào nằm ngoài Lookup (0 dòng).  
* Lookup nối với Boundary qua LocationID. Shapefile có 263 hình, mỗi LocationID từ 1 đến 263 đúng một hình (23 hình gồm nhiều phần); Zone 264 và 265 không có hình. Không nối theo tên Zone vì tên bị trùng: "Corona" dùng cho LocationID 56 và 57, "Governor's Island/Ellis Island/Liberty Island" dùng cho 103, 104 và 105\.  
* Cột cbd\_congestion\_fee chỉ có trong các file năm 2025\. Theo từ điển dữ liệu Yellow Taxi của TLC, đây là phí cho mỗi chuyến vào Congestion Relief Zone của MTA, áp dụng từ 05/01/2025. Khi gộp 24 file theo tên cột, các dòng năm 2024 nhận NULL; cờ is\_cbd\_applicable cho biết chuyến có thuộc thời gian áp dụng phí hay không (TV17).

## **3.2 Phát hiện chính và cách xử lý** {#3.2-phát-hiện-chính-và-cách-xử-lý}

Cột Xử lý ghi mã quy tắc ở bảng truy vết mục 3.3.

| Nhóm | Phát hiện | Số dòng | Xử lý |
| :---- | :---- | :---- | :---- |
| Dữ liệu thiếu | 5 cột trống đồng loạt (passenger\_count, RatecodeID, store\_and\_fwd\_flag, congestion\_surcharge, Airport\_fee), trùng với chuyến Flex Fare | 15.703.126 (17,47%) | Giữ, không điền giá trị thay thế (TV13) |
|  | Số khách bằng 0, trống hoặc lớn hơn 6 | 16.364.972 (18,2%) | Nhóm Unknown (TV12) |
| Mã nguồn | RatecodeID 99 ("Null/unknown" theo từ điển TLC) | 1.271.371 | Thành viên thường của Dim Rate Code (TV14) |
|  | Payment Type 5 (Unknown) | 7 | Thành viên thường của Dim Payment Type (TV14) |
| Tiền | total\_amount không bằng tổng các khoản thành phần (amount\_residual khác 0, khoản trống tính 0) | 28.849.324 (32,09%); lệch quá 0,01 USD: 28.848.620; lệch đúng 0,01 USD (sai số làm tròn): 704 | Giữ số gốc, lưu residual (TV08) |
|  | Cước (fare\_amount) âm | 3.579.644 (3,98%) | Gắn cờ, không đổi dấu (TV05) |
| Quãng đường, thời gian | Quãng đường ≤ 0 | 2.179.263 (2,42%) | Không thuộc tập Valid (TV07) |
|  | Quãng đường ≤ 0 nhưng total\_amount \> 0 | 2.049.664 | Vẫn tính doanh thu (TV07) |
|  | Quãng đường trên 100 dặm | 4.483 | Nhóm Outlier (TV09) |
|  | Tốc độ trên 80 mph | 26.945 | Loại khỏi KPI tốc độ (TV10) |
|  | Giờ trả trước giờ đón | 3.810 | Không tính thời lượng, tốc độ (TV10) |
|  | Giờ đón ngoài 2024–2025 | 59 | Không vào Fact (TV03) |
| Trùng lặp | Trùng khóa 7 cột (Vendor, giờ đón, giờ trả, vùng đón, vùng trả, fare\_amount, total\_amount) | 16 nhóm (32 dòng); sau khi loại TV01 còn 11 nhóm (22 dòng) | Giữ, gắn cờ (TV02) |
|  | Trùng toàn bộ 20 cột nguồn (cùng record\_hash) | 5 nhóm (10 dòng), cùng file; loại 5 dòng | Giữ một dòng (TV01) |
| Vùng địa lý | Zone 264, 265 không có hình trên bản đồ | 249.244 lượt đón, 694.524 lượt trả | Báo cáo riêng là "ngoài bản đồ" (TV15) |

Ghi chú:

* Tổng hợp các lỗi quãng đường và tiền: 5.468.851 dòng (6,08%). Các nhóm lỗi chồng lấp nhau nên không cộng các dòng trong bảng để ra số dòng lỗi.  
* Phần lệch của total\_amount có hai nguồn chính. Trong 15.498.166 dòng lệch không phải Flex, phần lớn là VendorID 1 với total\_amount nhỏ hơn tổng thành phần đúng bằng phụ phí congestion, CBD hoặc airport đã ghi ở cột riêng (chênh từ −1,75 đến −5,00 USD). Trong 13.351.158 dòng lệch là Flex, congestion\_surcharge trống nhưng total\_amount vẫn gồm 2,50 USD (chênh \+2,50 USD).  
* Quãng đường trung bình thô tăng từ 4,98 lên 6,84 dặm, nhưng khi bỏ chuyến trên 100 dặm chỉ tăng từ 3,36 lên 3,40. Mức tăng do vài giá trị cực lớn, không phải khách đi xa hơn.  
* Tỷ lệ Flex tăng từ 9,94% (2024) lên 23,83% (2025), nên năm 2025 thiếu số khách và phụ phí nhiều hơn. So sánh hai năm phải kèm độ phủ dữ liệu (TV18).

## **3.3 Ảnh hưởng đến thiết kế** {#3.3-ảnh-hưởng-đến-thiết-kế}

Staging giữ nguyên toàn bộ dữ liệu gốc. DDS giữ mọi dòng có giờ đón trong 2024–2025 sau khi loại dòng trùng hoàn toàn; dòng lỗi được gắn cờ và mỗi KPI chỉ dùng tập dòng đủ điều kiện (mục 4.6). Cách này thay cho đề xuất cũ là loại 5,47 triệu dòng, để không mất dữ liệu và vẫn đối soát được.

Bảng dưới ghi, với từng phát hiện ở mục 3.2, câu hỏi nghiệp vụ bị ảnh hưởng, quyết định thiết kế được chọn, bước mô hình hóa và mục áp dụng. Các mục sau tham chiếu mã TV thay vì nhắc lại quy tắc.

| Mã | Phát hiện | BQ | Quyết định thiết kế | Bước | Mục |
| :---- | :---- | :---- | :---- | :---- | :---- |
| TV01 | Trùng toàn bộ 20 cột nguồn: 5 nhóm, 10 dòng, loại 5 dòng | BQ01, BQ06, BQ07 | Giữ dòng có (source\_file\_id, source\_row\_number) nhỏ nhất; các dòng còn lại không vào Fact và được ghi vào duplicate\_log | Grain | 4.2, 4.4 |
| TV02 | Sau khi loại TV01, các dòng còn lại cùng khóa 7 cột với ít nhất một dòng khác: 11 nhóm, 22 dòng | BQ01, BQ14 | Giữ tất cả, gắn cờ is\_suspected\_duplicate cho mọi dòng của nhóm, vì hai chuyến khác nhau vẫn có thể trùng 7 cột này | Grain, Facts | 4.4, 4.5 |
| TV03 | Giờ đón ngoài 2024–2025: 59 dòng | BQ01, BQ11 | Không thuộc grain nên không vào Fact; vẫn giữ ở Staging để đối soát | Grain | 4.2 |
| TV04 | Lỗi quãng đường hoặc tiền: 5.468.851 dòng (6,08%), các lỗi chồng lấp | Tất cả | Giữ trong Fact và gắn cờ, không xóa; mỗi KPI chỉ dùng tập dòng của nó | Grain, Measures | 4.2, 4.6 |
| TV05 | Fare âm: 3.579.644 dòng; có total\_amount âm | BQ02, BQ07, BQ09, BQ10 | Revenue chỉ tính khi 0 \< total\_amount ≤ 1.000 USD và 0 ≤ fare\_amount ≤ 1.000 USD; tổng tiền âm báo cáo riêng là Negative Amount | Measures | 2.2, 4.6 |
| TV06 | Payment Type 3 (No Charge) và 4 (Dispute) | BQ02, BQ07, BQ09 | Loại khỏi Revenue; giữ trong Recorded Amount và trong số chuyến theo hình thức thanh toán (BQ03) | Measures | 2.2, 4.6 |
| TV07 | Quãng đường ≤ 0: 2.179.263 dòng, trong đó 2.049.664 dòng có total\_amount \> 0 | BQ02, BQ06, BQ07 | Không thuộc Valid nhưng vẫn tính Revenue: Revenue Eligible không xét quãng đường, vì tiền đã thu, chỉ thiếu số đo quãng đường | Measures | 2.2, 4.6 |
| TV08 | total\_amount lệch tổng thành phần: 28.849.324 dòng có amount\_residual khác 0 (32,09%); 28.848.620 dòng lệch quá 0,01 USD | BQ10 | Dùng total\_amount gốc; lưu known\_component\_sum và amount\_residual; phân rã doanh thu ghi kèm tỷ trọng residual của từng kỳ | Facts, Measures | 2.2, 6.2, 6.9 |
| TV09 | Quãng đường trên 100 dặm: 4.483 dòng | BQ05 | Valid yêu cầu 0 \< quãng đường ≤ 100 dặm; Trip Profile có nhóm Outlier cho quãng đường trên 100 dặm | Dimensions, Measures | 4.6, 5.7 |
| TV10 | Tốc độ trên 80 mph: 26.945 dòng; giờ trả trước giờ đón: 3.810 dòng | BQ08 | Speed Eligible: thuộc Valid, thời lượng ≥ 60 giây, quãng đường ≥ 0,1 dặm, tốc độ ≤ 80 mph | Measures | 4.6, 6.6 |
| TV11 | Tip tiền mặt không được ghi nhận; có fare âm hoặc bằng 0 | BQ08 | Tip Eligible: payment\_type \= 1, fare\_amount ≥ 3 USD (mức cước khởi điểm), tip\_amount ≥ 0 | Measures | 4.6, 6.6 |
| TV12 | Số khách bằng 0, trống hoặc lớn hơn 6: 16.364.972 dòng | BQ01, BQ05 | Passenger Eligible yêu cầu 1–6 khách; nhóm 5+ của đề là Large Group (5–6); trên 6 khách xếp vào Unknown vì vượt sức chở | Dimensions, Measures | 4.6, 5.7 |
| TV13 | 5 cột trống đồng loạt ở chuyến Flex: 15.703.126 dòng | BQ03, BQ05, BQ08 | Không điền giá trị thay thế; NULL nối vào khóa 0 Missing, quy ước chung cho mọi dimension | Dimensions | 4.3, 5.6, 5.8 |
| TV14 | Mã nguồn mang nghĩa unknown: RatecodeID 99, Payment Type 5, LocationID 264 | BQ03, BQ05, BQ08 | Là thành viên thường, có khóa riêng, không dùng khóa 0; Payment Type 0 (Flex) cũng là giá trị hợp lệ | Dimensions | 5.4, 5.6, 5.8 |
| TV15 | Zone 264, 265 không có hình; tên zone bị trùng | BQ12 | has\_geometry \= 0 và báo cáo riêng là "ngoài bản đồ"; luôn nối theo LocationID, không theo tên | Dimensions | 4.6, 5.4, 5.5 |
| TV16 | Các lỗi chồng lấp, một dòng có thể vi phạm nhiều quy tắc | BQ14 | Mỗi quy tắc là một cờ riêng có định nghĩa; quality\_issue\_count là số quy tắc bị vi phạm, không phải số dòng lỗi | Facts | 4.5, 6.2 |
| TV17 | cbd\_congestion\_fee chỉ có từ năm 2025 | BQ10, BQ11 | Dòng trước 05/01/2025 nhận NULL, kèm cờ is\_cbd\_applicable; known\_component\_sum tính khoản trống bằng 0; so sánh YoY tiền mỗi chuyến tách riêng khoản CBD | Facts, Measures | 3.1, 6.2, 6.8 |
| TV18 | Tỷ lệ Flex tăng từ 9,94% lên 23,83% | BQ11 | So sánh hai năm phải kèm độ phủ số khách và độ phủ doanh thu | Measures | 6.5, 6.8 |

Ngưỡng và quy tắc trong bảng là phiên bản 1 (rule\_version \= 1). Khi một quy tắc thay đổi, mã TV giữ nguyên và phiên bản tăng lên; quy tắc bị bỏ được đánh dấu hủy, không dùng lại mã đó cho quy tắc khác.

# **4 Quy trình nghiệp vụ và grain** {#4-quy-trình-nghiệp-vụ-và-grain}

## **4.1 Quy trình nghiệp vụ** {#4.1-quy-trình-nghiệp-vụ}

Quy trình nghiệp vụ được chọn là Taxi Trip Transaction: mỗi bản ghi mô tả một chuyến đi, từ lúc đón (thời gian, vùng) đến lúc trả, kèm số khách, quãng đường, cước, phụ phí, tip và hình thức thanh toán. Cả 14 câu hỏi ở mục 2.1 đều dựa trên quy trình này. Nguồn không có nhật ký từng sự kiện nên mô hình chỉ có một fact ở cấp chuyến.

## **4.2 Grain của Fact Taxi Trip** {#4.2-grain-của-fact-taxi-trip}

**Grain:** một dòng là một chuyến taxi trong file nguồn có giờ đón từ 01/01/2024 đến 31/12/2025 (TV03), sau khi loại các dòng trùng hoàn toàn (TV01). Đây là transaction fact. Dòng dữ liệu là bản ghi chuyến đi do thiết bị gửi về, nên có thể gồm cả chuyến bị hủy hoặc lỗi; các chuyến này được gắn cờ (mục 4.5), không bị xóa (TV04).

**Lý do chỉ dùng một Fact:** mỗi dòng nguồn đã chứa đủ thời gian, vùng đón/trả, số khách, quãng đường, biểu giá và tiền ở cùng một grain. Nguồn không có dữ liệu riêng cho từng hành khách hay từng lần thanh toán. Nếu tách thành Fact Doanh thu, Fact Hành khách, Fact Chuyến đi thì ba bảng cùng grain, trùng dữ liệu và khó đối soát. Hai sự kiện đón và trả được biểu diễn bằng hai vai trò của Date, Time và Location trong cùng một dòng Fact.

## **4.3 Grain của các dimension** {#4.3-grain-của-các-dimension}

| Dimension | Mỗi dòng là | Số dòng dự kiến |
| :---- | :---- | :---- |
| Dim Date | Một ngày | 733: 731 ngày của 2024–2025, ngày 01/01/2026 và khóa 0 |
| Dim Time | Một phút trong ngày | 1.441: 1.440 phút và khóa 0 |
| Dim Location | Một Taxi Zone | 266: 265 zone và khóa 0 |
| Dim Vendor | Một mã Vendor | 5: 4 mã và khóa 0 |
| Dim Rate Code | Một mã biểu giá | 8: mã 1–6, mã 99 và khóa 0 |
| Dim Payment Type | Một hình thức thanh toán | 8: mã 0–6 và khóa 0 |
| Dim Trip Profile | Một tổ hợp nhóm khách, nhóm quãng đường, cờ lưu-gửi | 73: 72 tổ hợp (4 × 6 × 3\) và khóa 0 |

Khóa 0 là thành viên Missing, dùng chung cho mọi dimension khi giá trị nguồn là NULL hoặc không tra được (TV13). Dim Date có thêm ngày 01/01/2026 vì chuyến đón cuối ngày 31/12/2025 có thể trả sau nửa đêm.

## **4.4 Định danh và khử trùng** {#4.4-định-danh-và-khử-trùng}

Nguồn không có mã chuyến. Nhóm dùng các cột sau để định danh và truy vết:

| Cột | Vai trò |
| :---- | :---- |
| trip\_key | Khóa thay thế (surrogate key) của Fact, do kho dữ liệu sinh |
| source\_file\_id | Mã file nguồn trong manifest |
| source\_row\_number | Số thứ tự dòng trong file; cùng với source\_file\_id định vị chính xác dòng nguồn |
| record\_hash | Hash nội dung dòng, dùng để phát hiện trùng |
| source\_batch\_id | Đợt nạp dữ liệu |

Quy tắc xử lý trùng:

* Trùng toàn bộ nội dung (5 nhóm, 10 dòng, cùng file): giữ dòng có source\_file\_id, source\_row\_number nhỏ nhất; các dòng còn lại không vào Fact và được ghi vào bảng duplicate\_log (TV01).  
* Trùng 7 cột (VendorID, giờ đón, giờ trả, vùng đón, vùng trả, fare\_amount, total\_amount) sau khi đã loại TV01 (11 nhóm, 22 dòng): giữ tất cả và gắn cờ is\_suspected\_duplicate cho mọi dòng của nhóm, vì hai chuyến khác nhau vẫn có thể trùng 7 cột này (TV02). Trước khi loại TV01 có 16 nhóm (32 dòng) trùng 7 cột, trong đó 5 nhóm là trùng toàn bộ.

## **4.5 Cờ chất lượng** {#4.5-cờ-chất-lượng}

Mỗi quy tắc kiểm tra là một cờ riêng trong Fact (TV16). Cờ loại Mô tả ghi đặc điểm của chuyến; cờ loại Lỗi ghi một vi phạm. quality\_issue\_count chỉ đếm các cờ loại Lỗi đang bằng 1, nên là số quy tắc mà dòng vi phạm, không phải số dòng lỗi. Cờ nhận NULL khi không đủ dữ liệu để đánh giá.

| Cờ | Loại | Bằng 1 khi | NULL khi | Mã |
| :---- | :---- | :---- | :---- | :---- |
| is\_flex\_fare | Mô tả | payment\_type \= 0 | Không | TV13 |
| is\_cbd\_applicable | Mô tả | Giờ đón từ 05/01/2025 | Không | TV17 |
| is\_pickup\_mappable | Mô tả | Vùng đón có hình trên bản đồ (LocationID 1–263) | Thiếu mã vùng | TV15 |
| is\_dropoff\_mappable | Mô tả | Vùng trả có hình trên bản đồ | Thiếu mã vùng | TV15 |
| is\_negative\_fare | Lỗi | fare\_amount \< 0 | fare\_amount trống | TV05 |
| is\_negative\_total | Lỗi | total\_amount \< 0 | total\_amount trống | TV05 |
| is\_invalid\_duration | Lỗi | Thời lượng ≤ 0 hoặc \> 86.400 giây | Thiếu giờ đón hoặc giờ trả | TV10 |
| is\_distance\_outlier | Lỗi | trip\_distance \> 100 dặm | trip\_distance trống | TV09 |
| is\_speed\_outlier | Lỗi | Tốc độ \> 80 mph | Không tính được tốc độ | TV10 |
| is\_passenger\_unknown | Lỗi | passenger\_count trống, bằng 0 hoặc lớn hơn 6 | Không | TV12 |
| is\_total\_inconsistent | Lỗi | Chênh lệch giữa total\_amount và known\_component\_sum lớn hơn 0,01 USD | Có khoản thành phần trống (khoản trống là NULL; CBD không xét khi is\_cbd\_applicable \= 0) | TV08 |
| is\_fee\_component\_missing | Lỗi | Có ít nhất một khoản phụ phí trống (không xét CBD khi is\_cbd\_applicable \= 0\) | Không | TV13 |
| is\_suspected\_duplicate | Lỗi | Sau khi loại TV01, cùng khóa 7 cột với ít nhất một dòng khác (mọi dòng của nhóm đều có cờ) | Không | TV02 |

Lưu ý về is\_total\_inconsistent và amount\_residual (TV08, đo trên 24 file, tiền DECIMAL(18,2), khoản trống tính 0):

* amount\_residual khác 0: 28.849.324 dòng, gồm 15.498.166 dòng không Flex và 13.351.158 dòng Flex.
* Lệch quá 0,01 USD: 28.848.620 dòng, gồm 15.497.906 dòng không Flex và 13.350.714 dòng Flex. Các dòng lệch đúng 0,01 USD (704 dòng: 260 không Flex, 444 Flex) coi là sai số làm tròn, không phải lỗi.
* is\_total\_inconsistent \= 1 ở 15.497.906 dòng, đúng bằng phần không Flex của 28.848.620 (dòng đủ khoản thành phần).
* Dòng Flex (15.703.126, đều thiếu ít nhất một khoản phụ phí): is\_total\_inconsistent \= NULL và is\_fee\_component\_missing \= 1, kể cả 13.350.714 dòng Flex lệch quá 0,01 USD.
* 7 dòng không Flex có khoản thành phần trống (5 dòng trong kỳ): cờ NULL, residual bằng 0.

## **4.6 Các tập dòng dùng để tính KPI** {#4.6-các-tập-dòng-dùng-để-tính-kpi}

Không phải dòng nào cũng dùng được cho mọi KPI. Ví dụ tính tốc độ cần quãng đường và thời gian hợp lệ, còn đếm số chuyến thì không. Vì vậy mỗi KPI dùng một tập dòng riêng, đánh dấu bằng cột đếm 0/1 trong Fact (mục 6.2). Bảng dưới là nơi duy nhất ghi ngưỡng của các tập; các mục khác chỉ tham chiếu.

Recorded (mọi dòng trong Fact)  
├── Valid: thời gian, quãng đường, tiền đều hợp lý  
│   ├── Passenger Eligible: số hành khách  
│   ├── Speed Eligible: tốc độ  
│   └── Tip Eligible: tip %  
├── Revenue Eligible: doanh thu (không phụ thuộc Valid)  
└── Pickup / Drop-off Eligible: lượt đón, lượt trả  
    └── Spatial Eligible: bản đồ

| Tập | Dùng cho KPI | Điều kiện | Mã |
| :---- | :---- | :---- | :---- |
| Recorded | Số chuyến ghi nhận, tổng tiền ghi nhận | Mọi dòng trong Fact | TV04 |
| Valid | Số chuyến hợp lệ, quãng đường, thời lượng, tuyến | 0 \< thời lượng ≤ 86.400 giây; 0 \< quãng đường ≤ 100 dặm; fare\_amount ≥ 0; total\_amount \> 0 | TV04, TV09 |
| Revenue Eligible | Doanh thu, doanh thu mỗi chuyến | 0 \< total\_amount ≤ 1.000 USD; 0 ≤ fare\_amount ≤ 1.000 USD; payment\_type khác 3 và 4; không xét quãng đường | TV05, TV06, TV07 |
| Passenger Eligible | Số hành khách | Valid; passenger\_count từ 1 đến 6 | TV12 |
| Speed Eligible | Tốc độ trung bình | Valid; thời lượng ≥ 60 giây; quãng đường ≥ 0,1 dặm; tốc độ ≤ 80 mph | TV10 |
| Tip Eligible | Tip trung bình (%) | Valid; payment\_type \= 1; fare\_amount ≥ 3 USD; tip\_amount ≥ 0 | TV11 |
| Pickup Eligible | Số lượt đón | Recorded | TV04 |
| Drop-off Eligible | Số lượt trả | Recorded; giờ trả sau giờ đón | TV10 |
| Spatial Eligible | Bản đồ | Pickup (hoặc Drop-off) Eligible và vùng tương ứng có hình | TV15 |

Các lưu ý:

* Số tiền trên 500 USD được cảnh báo nhưng vẫn tính; chỉ loại khỏi doanh thu khi vượt 1.000 USD.  
* Ngưỡng fare\_amount ≥ 3 USD của Tip Eligible bằng mức cước khởi điểm của Yellow Taxi; chuyến có cước thấp hơn cho tip % lớn bất thường.  
* Bản đồ dùng cùng tập với số lượt đón, trả. Zone 264 và 265 được báo cáo riêng là "ngoài bản đồ".  
* Số dòng của từng tập, đo trên Fact sau lần chạy 24 tháng ngày 02/12/2026 (rule\_version = 1), phân theo năm của giờ đón. Đối chiếu đầy đủ ở docs/nghiem-thu-24-thang.md.

| Tập (cột đếm) | 2024 | 2025 | Tổng |
| :---- | ----: | ----: | ----: |
| Recorded (recorded\_trip\_count) | 41.169.681 | 48.722.577 | 89.892.258 |
| Valid (valid\_trip\_count) | 39.709.885 | 44.176.450 | 83.886.335 |
| Revenue Eligible (revenue\_eligible\_count) | 39.807.085 | 45.078.789 | 84.885.874 |
| Passenger Eligible (passenger\_eligible\_count) | 35.630.232 | 35.079.233 | 70.709.465 |
| Speed Eligible (speed\_eligible\_count) | 39.524.156 | 43.837.907 | 83.362.063 |
| Tip Eligible (tip\_eligible\_count) | 30.186.249 | 30.337.849 | 60.524.098 |
| Pickup Eligible (pickup\_eligible\_count) | 41.169.681 | 48.722.577 | 89.892.258 |
| Drop-off Eligible (dropoff\_eligible\_count) | 41.156.171 | 48.176.273 | 89.332.444 |
| Spatial, lượt đón (Pickup Eligible và vùng đón có hình) | 41.023.480 | 48.619.534 | 89.643.014 |
| Spatial, lượt trả (Drop-off Eligible và vùng trả có hình) | 40.796.228 | 47.860.471 | 88.656.699 |

# **5 Dimensions và hierarchies** {#5-dimensions-và-hierarchies}

Mô hình có 7 dimension. Date, Time và Location đóng hai vai trò (đón và trả) trong Fact.

## **5.1 Danh sách dimension và hierarchy** {#5.1-danh-sách-dimension-và-hierarchy}

| Dimension | Mỗi dòng là | Surrogate Key | Business Key | SCD |
| :---- | :---- | :---- | :---- | :---- |
| Dim Date | Một ngày | date\_key | full\_date | Type 0 |
| Dim Time | Một phút trong ngày | time\_key | minute\_of\_day | Type 0 |
| Dim Location | Một Taxi Zone | location\_key | location\_id | Type 1 |
| Dim Vendor | Một mã Vendor | vendor\_key | vendor\_id | Type 1 |
| Dim Rate Code | Một mã biểu giá | rate\_code\_key | rate\_code\_id | Type 1 |
| Dim Payment Type | Một hình thức thanh toán | payment\_type\_key | payment\_type\_id | Type 1 |
| Dim Trip Profile | Một tổ hợp nhóm khách, quãng đường, cờ lưu-gửi | trip\_profile\_key | Tổ hợp 3 thuộc tính | Type 0 |

Type 0 là không đổi. Type 1 là ghi đè khi mô tả thay đổi. Nguồn không có lịch sử thuộc tính nên không dùng Type 2\.

| Dimension | Hierarchy | Thuộc tính độc lập |
| :---- | :---- | :---- |
| Date | Năm → Quý → Tháng → Ngày | Thứ trong tuần, is\_weekend, is\_holiday |
| Time | Khung giờ → Giờ → Phút | Không có |
| Location | Nhóm vùng (location\_group) → Borough → Zone | service\_zone, is\_airport, has\_geometry |
| Rate Code | Nhóm biểu giá → Mã biểu giá | Không có |
| Payment Type | Nhóm thanh toán → Hình thức thanh toán | Không có |
| Vendor, Trip Profile | Không có thứ bậc | Các thuộc tính dùng để lọc và so sánh |

Ví dụ drill-down: 2025 → Q2 → 2025-05 → 2025-05-14; roll-up là đi ngược lại. Nhãn year\_month và year\_quarter được dùng để không gộp nhầm tháng 5/2024 với tháng 5/2025.

## **5.2 Dim Date** {#5.2-dim-date}

Thuộc tính: date\_key (dạng YYYYMMDD), full\_date, day\_of\_month, day\_of\_week\_number (ISO 1–7), day\_of\_week\_name, month\_number, month\_name, quarter\_number, calendar\_year, year\_month, year\_quarter, is\_weekend, is\_holiday, holiday\_name.

Phạm vi: 731 ngày (01/01/2024–31/12/2025), cộng ngày 01/01/2026 cho chuyến đón cuối năm trả sau nửa đêm, cộng khóa 0 (Missing) cho ngày thiếu hoặc nằm ngoài phạm vi. is\_holiday và holiday\_name theo lịch nghỉ lễ liên bang Mỹ (11 ngày mỗi năm). Ngày tính theo giờ địa phương New York như nguồn; nguồn không có múi giờ nên không quy đổi UTC.

## **5.3 Dim Time** {#5.3-dim-time}

Thuộc tính: time\_key (bằng phút trong ngày cộng 1; khóa 0 là Missing), minute\_of\_day (0–1439), full\_time, hour\_number, minute\_number, time\_period. Cộng 1 vào khóa để phút 00:00 không trùng với khóa 0\.

| Khung giờ | Thời gian |
| :---- | :---- |
| Early Morning | 00:00–05:59 |
| Morning | 06:00–11:59 |
| Afternoon | 12:00–16:59 |
| Evening | 17:00–20:59 |
| Night | 21:00–23:59 |

Fact giữ thêm timestamp gốc đến giây. Giờ cao điểm xem bằng biểu đồ nhiệt giờ × thứ, không lưu thành cờ trong dimension.

## **5.4 Dim Location** {#5.4-dim-location}

Thuộc tính: location\_key, location\_id, zone\_name, borough\_name, service\_zone, location\_group, is\_airport, has\_geometry, dw\_updated\_at.

| LocationID | Borough nguồn | location\_group | Ghi chú |
| :---- | :---- | :---- | :---- |
| Thuộc 5 borough | Manhattan, Brooklyn, Queens, Bronx, Staten Island | NYC | 132 (JFK) và 138 (LaGuardia) có is\_airport \= 1 |
| 1 | EWR | EWR | Newark Airport, is\_airport \= 1, không thuộc 5 borough |
| 264 | Unknown | Unknown | Mã unknown của nguồn, không có hình (TV14, TV15) |
| 265 | N/A | Outside NYC | Ngoài NYC, không có hình (TV15) |
| NULL hoặc không có trong Lookup | Không có | Missing | Khóa 0 (TV13) |

Báo cáo "5 borough" lọc location\_group \= NYC. Các nhóm còn lại gộp thành dòng "Khác" để tổng vẫn khớp tổng số chuyến. Nối bảng theo LocationID, không theo tên zone (mục 3.1). Khi đọc CSV, giữ nguyên chuỗi "N/A" của nguồn, không chuyển thành NULL.

## **5.5 Bảng hình học dim\_location\_geometry** {#5.5-bảng-hình-học-dim_location_geometry}

Thuộc tính: location\_key (khóa chính, đồng thời là khóa ngoại đến Dim Location), geometry, geometry\_type, centroid\_lat, centroid\_lon.

Hình được lưu một lần cho mỗi zone (263 dòng), không lặp trong gần 90 triệu dòng Fact. Đây là bảng hỗ trợ có quan hệ 1:0..1 với Dim Location, không phải Fact. Zone 264, 265 và khóa 0 không có dòng tương ứng, nên has\_geometry \= 0 (TV15).

Hệ tọa độ nguồn là NAD83 / New York Long Island (feet), tức EPSG:2263; GeoPandas kiểm tra hình hợp lệ rồi chuyển sang EPSG:4326 khi xuất bản đồ. Bảng được xuất thành TopoJSON cho Shape Map của Power BI; tọa độ centroid dùng để vẽ chấm tròn bằng visual bản đồ thường nếu Shape Map không đủ.

## **5.6 Dim Vendor, Rate Code, Payment Type** {#5.6-dim-vendor,-rate-code,-payment-type}

Vendor: 1 \= Creative Mobile Technologies (CMT); 2 \= Curb Mobility (VTS trong đề bài); 6 \= Myle Technologies; 7 \= Helix. Vendor là nhà cung cấp thiết bị, không phải hãng taxi. Báo cáo theo đề bài lọc mã 1 và 2; mã 6 và 7 được giữ lại và báo cáo riêng.

| Mã Rate Code | Tên | Nhóm biểu giá |
| :---- | :---- | :---- |
| 1 | Standard Rate | Standard |
| 2 | JFK | Airport |
| 3 | Newark | Airport |
| 4 | Nassau or Westchester | Regional |
| 5 | Negotiated Fare | Negotiated |
| 6 | Group Ride | Group Ride |
| 99 | Null/Unknown (theo nguồn) | Unknown |
| NULL | Missing (khóa 0\) | Missing |

| Mã Payment Type | Tên | Nhóm thanh toán |
| :---- | :---- | :---- |
| 0 | Flex Fare | Flex |
| 1 | Credit Card | Card / Cash |
| 2 | Cash | Card / Cash |
| 3 | No Charge | Other |
| 4 | Dispute | Other |
| 5 | Unknown (theo nguồn) | Unknown |
| 6 | Voided Trip | Other |
| NULL | Missing (khóa 0\) | Missing |

* Rate Code NULL (15.703.126 dòng, đều là chuyến Flex) nối vào khóa 0 Missing, không gán Standard (TV13).  
* RatecodeID 99 và Payment Type 5 là mã unknown do nguồn ghi, được giữ là thành viên thường để phân biệt với dữ liệu thiếu (TV14).  
* Mã Payment 0 (Flex Fare) là giá trị hợp lệ của nguồn, không phải Missing. Không suy ra Flex là thẻ hay tiền mặt.

## **5.7 Dim Trip Profile** {#5.7-dim-trip-profile}

Dimension gom ba thuộc tính nhỏ thành một bảng (junk dimension) để Fact không phải thêm ba cột khóa. Có 4 × 6 × 3 \= 72 tổ hợp, mỗi tổ hợp một khóa cố định. Các thuộc tính không có thứ bậc, chỉ dùng để lọc và so sánh.

| Thuộc tính | Giá trị | Điều kiện | Thứ tự (cột \*\_order) |
| :---- | :---- | :---- | :---- |
| Passenger Group | Solo | 1 khách | passenger\_order \= 1 |
|  | Small Group | 2–4 khách | 2 |
|  | Large Group | 5–6 khách | 3 |
|  | Unknown | NULL, 0 hoặc trên 6 | 4 |
| Distance Band | Short | 0 \< d \< 2 dặm | distance\_order \= 1 |
|  | Medium | 2 ≤ d \< 5 | 2 |
|  | Long | 5 ≤ d \< 10 | 3 |
|  | Very Long | 10 ≤ d ≤ 100 | 4 |
|  | Outlier | d \> 100 | 5 |
|  | Invalid | d ≤ 0 hoặc thiếu | 6 |
| Store and Forward | Y | Theo nguồn | saf\_order \= 1 |
|  | N | Theo nguồn | 2 |
|  | Unknown | NULL hoặc giá trị khác | 3 |

* Fact vẫn giữ passenger\_count và trip\_distance gốc.  
* Nhóm "5+" của đề bài được thể hiện là Large Group (5–6 khách); khách trên 6 (430 dòng) nằm ở Unknown vì vượt sức chở (TV12).  
* Ranh giới các nhóm quãng đường dùng cùng ngưỡng 100 dặm với tập Valid (TV09). Ngưỡng phân nhóm thuộc rule\_version (mục 3.3).

## **5.8 Cấp khóa thay thế ổn định** {#5.8-cấp-khóa-thay-thế-ổn-định}

Quy ước chung cho mọi dimension: khóa 0 là thành viên Missing cho giá trị nguồn NULL hoặc không tra được (TV13). Mã nguồn mang nghĩa unknown (RatecodeID 99, Payment Type 5, LocationID 264\) là thành viên thường, có khóa riêng (TV14).

Dimension mã cố định (Vendor, Rate Code, Payment Type, Location) được nạp từ file seed với khóa ghi cứng, không sinh bằng ROW\_NUMBER mỗi lần chạy. Ví dụ Payment Type:

| payment\_type\_key | payment\_type\_id | payment\_type\_name |
| :---- | :---- | :---- |
| 0 | NULL | Missing |
| 1 | 0 | Flex Fare |
| 2 | 1 | Credit Card |
| 3 | 2 | Cash |
| 4 | 3 | No Charge |
| 5 | 4 | Dispute |
| 6 | 5 | Unknown (theo nguồn) |
| 7 | 6 | Voided Trip |

* Rate Code: khóa 1–6 cho mã 1–6, khóa 7 cho mã 99, khóa 0 cho NULL.  
* Vendor: khóa 1, 2, 3, 4 lần lượt cho mã 1, 2, 6, 7; khóa 0 cho NULL hoặc mã lạ.  
* Location: khóa bằng LocationID (1–265); khóa 0 cho NULL hoặc mã không có trong Lookup.  
* Date dùng khóa dạng YYYYMMDD, Time dùng phút trong ngày cộng 1, Trip Profile sinh một lần đủ 72 tổ hợp theo công thức dưới đây.
* Trip Profile: trip\_profile\_key \= (passenger\_order − 1) × 18 \+ (distance\_order − 1) × 3 \+ saf\_order, nhận giá trị 1–72; khóa 0 là Missing. Thứ tự của ba cột \*\_order ghi ở mục 5.7; các cột này cũng dùng làm cột sắp xếp trong Power BI.

Mã nguồn 0 (Flex) có khóa 1, không đụng khóa Missing. Khi tên mô tả đổi (Type 1), sửa tên trong seed và giữ nguyên khóa. Nhờ vậy khóa không đổi giữa các lần chạy lại.

# **6 Thiết kế kho dữ liệu** {#6-thiết-kế-kho-dữ-liệu}

## **6.1 Lược đồ Star Schema** {#6.1-lược-đồ-star-schema}

Mô hình có một Fact (fact\_taxi\_trip), bảy dimension và một bảng hình học hỗ trợ. Date, Time và Location đóng hai vai trò (đón, trả). Borough và Service Zone nằm ngay trong Dim Location, không tách bảng, nên mô hình là star schema.

![][image1]

Hình 1: Star Schema của DDS Yellow Taxi. Mỗi dimension nối 1:N tới Fact theo từng vai trò.

Bảng hình học nối 1:0..1 với Dim Location, chỉ phục vụ xử lý bản đồ (xuất TopoJSON cho Power BI), không tham gia truy vấn KPI.

## **6.2 Fact Taxi Trip** {#6.2-fact-taxi-trip}

| Nhóm | Cột |
| :---- | :---- |
| Khóa | trip\_key (surrogate key); pickup\_date\_key, dropoff\_date\_key; pickup\_time\_key, dropoff\_time\_key; pickup\_location\_key, dropoff\_location\_key; vendor\_key; rate\_code\_key; payment\_type\_key; trip\_profile\_key |
| Thời điểm gốc | pickup\_ts, dropoff\_ts |
| Truy vết | source\_file\_id, source\_row\_number, record\_hash, source\_batch\_id, rule\_version, dw\_created\_at, dw\_updated\_at |
| Vận tải | trip\_distance, passenger\_count, trip\_duration\_seconds, trip\_speed\_mph |
| Tiền | fare\_amount, extra\_amount, mta\_tax, tip\_amount, tolls\_amount, improvement\_surcharge, congestion\_surcharge, airport\_fee, cbd\_congestion\_fee, total\_amount, known\_component\_sum, amount\_residual, tip\_percentage |
| Cột đếm (0/1) | recorded\_trip\_count (luôn bằng 1), valid\_trip\_count, revenue\_eligible\_count, passenger\_eligible\_count, speed\_eligible\_count, tip\_eligible\_count, pickup\_eligible\_count, dropoff\_eligible\_count |
| Cờ chất lượng | is\_flex\_fare, is\_cbd\_applicable, is\_pickup\_mappable, is\_dropoff\_mappable, is\_negative\_fare, is\_negative\_total, is\_invalid\_duration, is\_distance\_outlier, is\_speed\_outlier, is\_passenger\_unknown, is\_total\_inconsistent, is\_fee\_component\_missing, is\_suspected\_duplicate, quality\_issue\_count (định nghĩa ở mục 4.5) |

* Fact có cả timestamp lẫn date\_key, time\_key: timestamp để tính thời lượng chính xác đến giây và truy vết; khóa dùng để nhóm và lọc theo Dim Date, Dim Time.  
* Mỗi cột đếm nhận 1 nếu dòng thuộc tập tương ứng ở mục 4.6, nên SUM ra ngay số chuyến. Spatial Eligible không có cột riêng: dùng pickup\_eligible\_count trên các dòng có is\_pickup\_mappable \= 1, tương tự cho lượt trả.  
* known\_component\_sum là tổng các khoản thành phần, khoản trống tính bằng 0; amount\_residual \= total\_amount − known\_component\_sum (TV08). cbd\_congestion\_fee để NULL với chuyến trước 05/01/2025 (TV17).  
* Cờ chất lượng có thể NULL nếu không đánh giá được. Các lỗi chồng lấp nhau nên quality\_issue\_count là số quy tắc vi phạm, không phải số dòng lỗi (TV16).

## **6.3 Phân loại measure** {#6.3-phân-loại-measure}

| Loại | Measure | Cách dùng |
| :---- | :---- | :---- |
| Additive | Số chuyến, số khách, quãng đường, thời lượng, mọi khoản tiền, known\_component\_sum, amount\_residual | SUM được theo mọi chiều, trên tập dòng đủ điều kiện |
| Non-additive | trip\_speed\_mph, tip\_percentage | Không cộng; lấy trung bình theo từng chuyến hoặc tính từ tổng tử số ÷ tổng mẫu số |

Mô hình không có measure semi-additive vì không ghi số dư hay trạng thái cuối kỳ. Tiền dùng DECIMAL(18,2); dữ liệu gốc vẫn nằm ở Staging.

## **6.4 Truy vết yêu cầu: câu hỏi → dimension → thao tác OLAP** {#6.4-truy-vết-yêu-cầu:-câu-hỏi-→-dimension-→-thao-tác-olap}

Bảng dưới nối từng câu hỏi ở mục 2.1 với dimension và thao tác OLAP. Đường drill-down và roll-up dùng các hierarchy ở mục 5.1.

| BQ | Dimension dùng | Thao tác OLAP |
| :---- | :---- | :---- |
| BQ01 | Date | Roll-up, drill-down Năm → Quý → Tháng → Ngày |
| BQ02 | Location, Vendor, Date, Time | Dice Borough × Vendor × thời gian; slice Vendor 1 và 2; drill-down Borough → Zone và Khung giờ → Giờ |
| BQ03 | Payment Type, Location, Date | Pivot hình thức thanh toán × tháng theo Borough; roll-up Hình thức thanh toán → Nhóm thanh toán |
| BQ04 | Time, Date | Pivot Giờ × Thứ (heatmap); drill-down Khung giờ → Giờ; roll-up Ngày → Tháng |
| BQ05 | Trip Profile, Rate Code | Dice nhóm khách × biểu giá × nhóm quãng đường |
| BQ06 | Location (đón, trả) | Dice theo cặp zone, lấy Top N; drill-down Borough → Zone |
| BQ07 | Location | Roll-up Zone → Borough → Nhóm vùng |
| BQ08 | Rate Code | Slice theo mã biểu giá; roll-up lên Nhóm biểu giá |
| BQ09 | Date, Vendor, Location, Rate Code | Slice tháng 5 và tháng 6; drill-down theo Vendor, Zone, mã biểu giá |
| BQ10 | Date, Rate Code, các khoản tiền | So sánh hai kỳ; drill-down theo thành phần tiền và mã biểu giá |
| BQ11 | Date | So sánh với kỳ trước và cùng kỳ năm trước ở cấp Tháng và Năm |
| BQ12 | Location (đón, trả) | Slice vai trò đón hoặc trả; drill-down Borough → Zone |
| BQ13 | Location, Date, Time | Pivot Borough × Tháng; drill-down Khung giờ → Giờ |
| BQ14 | Vendor, Date, cờ chất lượng | Slice theo Vendor, tháng; đếm theo từng cờ |

## **6.5 Công thức KPI** {#6.5-công-thức-kpi}

Mỗi KPI nhân measure với cột đếm 0/1 của tập tương ứng (mục 4.6), nên dòng ngoài tập không làm thay đổi kết quả.

| KPI | Công thức trên Fact | Tập dòng |
| :---- | :---- | :---- |
| Số chuyến ghi nhận | SUM(recorded\_trip\_count) | Recorded |
| Số chuyến hợp lệ | SUM(valid\_trip\_count) | Valid |
| Số hành khách | SUM(passenger\_count × passenger\_eligible\_count) | Passenger Eligible |
| Độ phủ số khách | SUM(passenger\_eligible\_count) ÷ SUM(valid\_trip\_count) | Valid |
| Doanh thu | SUM(total\_amount × revenue\_eligible\_count) | Revenue Eligible |
| Doanh thu mỗi chuyến | Doanh thu ÷ SUM(revenue\_eligible\_count) | Revenue Eligible |
| Tổng tiền ghi nhận | SUM(total\_amount), gồm số âm | Recorded |
| Quãng đường trung bình | SUM(trip\_distance × valid\_trip\_count) ÷ SUM(valid\_trip\_count) | Valid |
| Thời lượng trung bình (phút) | SUM(trip\_duration\_seconds × valid\_trip\_count) ÷ SUM(valid\_trip\_count) ÷ 60 | Valid |
| Tốc độ trung bình | SUM(trip\_speed\_mph × speed\_eligible\_count) ÷ SUM(speed\_eligible\_count) | Speed Eligible |
| Tip trung bình (%) | SUM(tip\_percentage × tip\_eligible\_count) ÷ SUM(tip\_eligible\_count); chỉ số phụ: 100 × SUM(tip\_amount × tip\_eligible\_count) ÷ SUM(fare\_amount × tip\_eligible\_count) | Tip Eligible |
| Tỷ trọng thanh toán | Số chuyến của một hình thức ÷ tổng chuyến, bỏ lọc Payment Type | Recorded |
| Số lượt đón / trả | SUM(pickup\_eligible\_count) / SUM(dropoff\_eligible\_count) | Pickup / Drop-off Eligible |
| Top N tuyến | Sắp xếp SUM(valid\_trip\_count) theo cặp (zone đón, zone trả) giảm dần, hòa thì theo mã zone | Valid |
| Tỷ trọng tuyến | Số chuyến của cặp ÷ tổng chuyến cùng phạm vi | Valid |
| Tỷ lệ không hợp lệ | (Ghi nhận − Hợp lệ) ÷ Ghi nhận | Recorded |
| Độ phủ doanh thu | SUM(revenue\_eligible\_count) ÷ SUM(recorded\_trip\_count) | Recorded |

Quy tắc chung: mẫu số bằng 0 trả về NULL. Tỷ lệ của một nhóm luôn tính bằng tổng tử số ÷ tổng mẫu số trên đúng tập dòng, không lấy trung bình của các tỷ lệ đã tổng hợp. Ví dụ doanh thu mỗi chuyến cả năm bằng tổng doanh thu ÷ tổng chuyến, không phải trung bình của 12 tỷ lệ tháng. Tốc độ trung bình và tip trung bình (%) là trung bình theo từng chuyến: mỗi chuyến có một giá trị, rồi lấy trung bình trên tập dòng đủ điều kiện, nên không vi phạm quy tắc trên. Median và percentile phải tính trên dữ liệu chi tiết.  
Ví dụ SQL, dùng để đối soát với DAX sau khi dựng dashboard:

\-- Doanh thu mỗi chuyến theo tháng  
SELECT d.year\_month,  
       SUM(f.total\_amount \* f.revenue\_eligible\_count)  
         / NULLIF(SUM(f.revenue\_eligible\_count), 0\) AS revenue\_per\_trip  
FROM fact\_taxi\_trip f  
JOIN dim\_date d ON f.pickup\_date\_key \= d.date\_key  
GROUP BY d.year\_month;

\-- Tốc độ trung bình theo Rate Code  
SELECT r.rate\_code\_name,  
       SUM(f.trip\_speed\_mph \* f.speed\_eligible\_count)  
         / NULLIF(SUM(f.speed\_eligible\_count), 0\) AS avg\_speed\_mph  
FROM fact\_taxi\_trip f  
JOIN dim\_rate\_code r ON f.rate\_code\_key \= r.rate\_code\_key  
GROUP BY r.rate\_code\_name;  
Trong Power BI, tỷ lệ viết bằng DIVIDE(SUM(...), SUM(...)).

## **6.6 Quy tắc thời lượng, tốc độ, tip** {#6.6-quy-tắc-thời-lượng,-tốc-độ,-tip}

Ngưỡng của các quy tắc dưới đây nằm ở bảng mục 4.6; mục này giải thích cách tính.

* Thời lượng: D \= giờ trả − giờ đón, tính bằng giây. Chỉ dùng khi 0 \< D ≤ 86.400 (TV10).  
* Tốc độ: v \= 3.600 × quãng đường ÷ D (mph). Chỉ tính khi D ≥ 60 giây và quãng đường ≥ 0,1 dặm, vì chuyến quá ngắn cho tốc độ không ổn định; chuyến có v \> 80 mph bị loại khỏi KPI tốc độ (TV10).  
* Tip %: p \= 100 × tip\_amount ÷ fare\_amount. Chỉ tính cho chuyến trả thẻ (payment\_type \= 1), fare\_amount ≥ 3 USD và tip\_amount ≥ 0, vì tip tiền mặt không được ghi nhận (TV11).

Nguồn không có múi giờ nên mỗi năm có hai khung chuyển giờ mùa hè có thể làm thời lượng sai. Số chuyến bị ảnh hưởng rất ít, và chuyến có thời lượng âm bị loại bởi quy tắc thời lượng.

## **6.7 Tuyến đường phổ biến** {#6.7-tuyến-đường-phổ-biến}

Tuyến là cặp có hướng (zone đón, zone trả), không phải đường đi GPS, nên không tạo Dim Route riêng mà dùng hai vai trò của Dim Location. Cặp có cùng zone đón và trả (chuyến nội zone) được tính như một tuyến. Zone 264 và 265 được báo cáo riêng.

## **6.8 So sánh MoM và YoY** {#6.8-so-sánh-mom-và-yoy}

MoM \= (Km − Km−1) ÷ Km−1 × 100%;   YoY \= (Km − Km−12) ÷ Km−12 × 100%

Trong đó Km là giá trị KPI của tháng m. Dữ liệu bắt đầu từ 01/2024 nên MoM không có cho 01/2024 và YoY chỉ có từ 01/2025 (12 tháng). Kỳ trước không có hoặc bằng 0 thì trả N/A.

Số ngày mỗi tháng khác nhau (tháng 2/2024 có 29 ngày, tháng 2/2025 có 28 ngày). Dashboard hiển thị thêm doanh thu và số chuyến trung bình mỗi ngày.

Phí CBD áp dụng từ 05/01/2025 theo từ điển dữ liệu Yellow Taxi của TLC, nên so sánh YoY của tiền mỗi chuyến phải tách riêng khoản này (TV17). Tỷ lệ Flex năm 2025 cao hơn năm 2024, nên so sánh YoY về số khách và phụ phí phải hiển thị kèm độ phủ số khách và độ phủ doanh thu của từng kỳ (TV18).

## **6.9 Phân rã biến động doanh thu** {#6.9-phân-rã-biến-động-doanh-thu}

Gọi Ni là số chuyến đủ điều kiện doanh thu và Ai là doanh thu mỗi chuyến của kỳ i. Doanh thu Ri \= Ni × Ai.

**Bước 1: thay đổi do số chuyến hay do tiền mỗi chuyến?**

ΔR \= R1 − R0 \= Evolume \+ Eamount

* Evolume \= (N1 − N0) × A0: phần do thay đổi số chuyến.  
* Eamount \= N1 × (A1 − A0): phần do thay đổi tiền mỗi chuyến.

Khi số chuyến gần như không đổi (BQ10), gần như toàn bộ ΔR nằm ở Eamount.

**Bước 2: vì sao tiền mỗi chuyến thay đổi?** Có hai cách, đều cộng ra đúng ΔA:

* Theo thành phần: A bằng tổng các khoản trung bình mỗi chuyến (cước, extra, thuế MTA, tip, phí cầu đường, phụ phí, phí CBD và residual). Do đó ΔA bằng tổng thay đổi của từng khoản. Mọi khoản chia cho cùng số chuyến đủ điều kiện và được báo cáo kèm độ phủ.  
* Theo cơ cấu Rate Code: gọi wk,j là tỷ trọng chuyến của mã j trong kỳ k và ak,j là doanh thu mỗi chuyến của mã đó, khi đó Ak \= Σj wk,j × ak,j và:

ΔA \= Σj (w1,j − w0,j) × a0,j \+ Σj w1,j × (a1,j − a0,j)

Số hạng đầu là hiệu ứng cơ cấu (mix), ví dụ có nhiều chuyến sân bay hơn. Số hạng sau là hiệu ứng giá, tức mỗi loại chuyến đắt hơn.

Residual là phần total\_amount không giải thích được bằng các khoản đã biết. Vì 32,09% số dòng có phần lệch này (mục 3.2), mỗi kết quả phân rã phải ghi kèm tỷ trọng của residual trong ΔA của kỳ đó (TV08); residual càng lớn thì phần giải thích theo thành phần càng yếu. Kết quả phân rã chỉ cho biết khoản nào đóng góp vào thay đổi, chưa chứng minh nguyên nhân.

# **7 Kiến trúc kho dữ liệu** {#7-kiến-trúc-kho-dữ-liệu}

Kho dữ liệu theo kiến trúc ba tầng Source → Staging → DDS như đề bài yêu cầu; dashboard đọc từ DDS.

| Tầng | Nội dung | Vai trò trong thiết kế |
| :---- | :---- | :---- |
| Source | 24 file Parquet chuyến đi (01/2024–12/2025), Taxi Zones Lookup (CSV), Taxi Zones Boundary (Shapefile) | Dữ liệu gốc của TLC, không sửa |
| Staging | Bản sao nguyên dạng của từng file nguồn, thêm cột truy vết (file, số thứ tự dòng, đợt nạp, thời điểm nạp) | Giữ toàn bộ dữ liệu gốc để đối soát (mục 3.3); nơi khử trùng và tính cờ chất lượng |
| DDS | fact\_taxi\_trip, 7 dimension và bảng hình học (chương 4–6) | Star schema phục vụ OLAP và dashboard |
| Trình bày | Power BI: semantic model, DAX, dashboard | Trả lời các câu hỏi BQ01–BQ14 |

Công cụ dự kiến: DuckDB làm kho dữ liệu, Mage điều phối pipeline, dbt biến đổi từ Staging sang DDS, GeoPandas xử lý shapefile và Power BI làm dashboard (mục 1.4). Thiết kế chi tiết của pipeline ETL (Full Load và Incremental Load theo từng file tháng, metadata và nhật ký kiểm toán), bộ kiểm thử dữ liệu và giao diện dashboard được trình bày trong báo cáo giai đoạn ETL và dashboard.  

## **7.1 Bảng tổng hợp cho Power BI** {#7.1-bảng-tổng-hợp}

Fact có gần 90 triệu dòng nên dashboard đọc các bảng tổng hợp dựng sẵn từ Fact. Mỗi bảng chỉ lưu tổng của các cột đếm 0/1 (mục 4.6) và tổng tử số, mẫu số của KPI (measure nhân cột đếm, mục 6.5); không lưu tỷ lệ hay trung bình, để tỷ lệ luôn tính bằng tổng tử số ÷ tổng mẫu số trên đúng tập dòng. Ngày, tháng và giờ theo vai đón hoặc trả như ghi ở cột Grain.

| Bảng | Grain | Câu hỏi phục vụ (dự kiến) |
| :---- | :---- | :---- |
| agg\_pickup\_daily | Ngày đón × zone đón × Vendor × Payment Type × Rate Code | BQ01, BQ02, BQ03, BQ07, BQ08, BQ09, BQ10, BQ11, BQ13 |
| agg\_pickup\_hourly | Ngày đón × giờ đón × zone đón × Vendor | BQ02 (theo giờ), BQ04, BQ13 |
| agg\_dropoff\_hourly | Ngày trả × giờ trả × zone trả | BQ04 (lượt trả), BQ12 |
| agg\_od\_monthly | Tháng × zone đón × zone trả | BQ06 |
| agg\_profile\_monthly | Tháng × Rate Code × Trip Profile | BQ05, BQ08 |
| agg\_quality\_monthly | Tháng × Vendor, đếm từng cờ chất lượng | BQ14 |

Danh sách cột cụ thể của từng bảng được chốt khi dựng bảng, theo các KPI ở mục 6.5 (A21).

Sáu bảng nằm trong schema `olap` và **không có dòng tổng**, để Power BI không cộng trùng. Khóa đặt trùng tên với dimension để nối thẳng: `date_key`, `time_key`, `location_key`, `vendor_key`, `payment_type_key`, `rate_code_key`, `trip_profile_key`. Bảng theo giờ dùng `time_key` của phút đầu giờ (giờ × 60 + 1); bảng theo tháng dùng `date_key` của ngày 1 trong tháng. Mỗi bảng chỉ có một vai trò ngày, giờ, zone; riêng `agg_od_monthly` có `pickup_location_key` và `dropoff_location_key`. Measure chỉ là tổng tử số và mẫu số (A21).

Ngoài sáu bảng trên, schema `olap` có hai cube minh họa phép toán OLAP (Topic 3), **có dòng tổng nhãn `ALL`**, không nối vào mô hình Power BI:

| Cube | Cách tạo | Dòng |
| :---- | :---- | ----: |
| cube\_revenue | GROUP BY ROLLUP(năm, quý, tháng, ngày), CUBE(borough đón, Vendor) | 24.319 |
| cube\_zone | GROUP BY ROLLUP(nhóm vùng, borough, zone), ROLLUP(năm, quý, tháng) | 9.561 |

Cột `date_level` và `geo_level` (CASE GROUPING) cho biết mức gộp, nhãn `ALL` thay cho chiều đã gộp, `grouping_id` là mặt nạ GROUPING. Cả hai dựng từ `agg_pickup_daily` (tổng của tổng nên bằng Fact). Các phép roll-up, drill-down, slice, dice, pivot trên cube ở `sql/olap_demo.sql`, kết quả ở `docs/olap-demo-ket-qua.md`.

Dữ liệu xuất cho Power BI ở dạng parquet (A22). **Fact không được xuất**: gần 90 triệu dòng, khoảng 6,4 GB trong DuckDB, máy 7,6 GB RAM không nạp nổi vào Power BI; mọi câu hỏi BQ01–BQ14 đã có bảng `agg_*` tương ứng, còn chi tiết từng chuyến chỉ truy vấn trong DuckDB.

# **Phụ lục A. Quy ước bổ sung (rule_version \= 1)** {#phụ-lục-a}

Các điểm báo cáo chưa nói rõ, được chốt khi triển khai. Đổi một quy ước thì tăng rule\_version (mục 3.3).

| Mã | Nội dung | Quy ước |
| :---- | :---- | :---- |
| A1 | Khoản thành phần dùng cho known\_component\_sum và để xét "trống" | 9 khoản: fare\_amount, extra, mta\_tax, tip\_amount, tolls\_amount, improvement\_surcharge, congestion\_surcharge, airport\_fee, cbd\_congestion\_fee. Trống là NULL; riêng CBD không xét khi is\_cbd\_applicable \= 0 (tính 0). Tiền đổi sang DECIMAL(18,2) trước khi cộng |
| A3 | Cảnh báo total\_amount trên 500 USD (mục 4.6) | Không có cờ riêng; cảnh báo bằng truy vấn kiểm tra. Fact giữ đúng 13 cờ |
| A5 | cbd\_congestion\_fee trước 05/01/2025 | Giữ giá trị nguồn. NULL chỉ ở các dòng năm 2024 vì file không có cột |
| A6 | source\_file\_id | Số YYYYMM của file (202401 … 202512); file Lookup \= 0 |
| A7 | record\_hash | md5\_number (128 bit) của 20 cột nguồn đã ép kiểu, theo thứ tự cột của staging, nối bằng "\|", NULL ghi thành "\~". Staging lưu kiểu UHUGEINT; nếu Fact giữ cột này thì đổi sang chuỗi hex |
| A8 | trip\_key | BIGINT tất định: source\_file\_id × 10^8 \+ source\_row\_number (mỗi file ít hơn 10^8 dòng) |
| A9 | TV01 và TV02 khi nạp theo tháng | TV01 giữ dòng có (source\_file\_id, source\_row\_number) nhỏ nhất trên toàn bộ staging. TV02 tính lại cho các khóa 7 cột bị tháng mới chạm tới |
| A10 | Revenue Eligible và payment\_type | Chỉ loại mã 3 và 4 (đúng mục 4.6); mã 6 (Voided) có 0 dòng trong dữ liệu |
| A11 | Drop-off Eligible "giờ trả sau giờ đón" | dropoff\_ts \> pickup\_ts (lớn hơn hẳn) |
| A12 | Lưu hình học | Cột WKT (varchar, EPSG:4326) trong dim\_location\_geometry; TopoJSON xuất ra data/export\_parquet |
| A13 | Cột thứ tự sắp xếp | dim\_time.time\_period\_order (1–5 theo mục 5.3); dim\_trip\_profile.passenger\_order, distance\_order, saf\_order (mục 5.7) |
| A14 | Danh sách bảng tổng hợp agg\_\* cho Power BI | Đã chốt 6 bảng, ghi ở mục 7.1 |
| A15 | tip\_percentage | 100 × tip\_amount ÷ fare\_amount chỉ khi dòng thuộc Tip Eligible, ngược lại NULL |
| A16 | is\_fee\_component\_missing: "khoản phụ phí" gồm những khoản nào | congestion\_surcharge, airport\_fee và cbd\_congestion\_fee (CBD chỉ xét khi is\_cbd\_applicable \= 1). Khác với is\_total\_inconsistent, vốn xét đủ 9 khoản thành phần (A1) |
| A17 | trip\_speed\_mph | Tính cho mọi dòng có thời lượng \> 0 và có quãng đường; dòng chưa đủ điều kiện Speed Eligible vẫn giữ giá trị và bị loại khỏi KPI bằng speed\_eligible\_count. Không tính được thì NULL |
| A18 | Khóa dimension khi không tra được | Giá trị NULL hoặc mã không có trong dimension nhận khóa 0 (Missing). Ngày ngoài 2024-01-01 … 2026-01-01 nhận date\_key \= 0 |
| A19 | Nạp Fact | Incremental theo source\_file\_id: xóa các dòng của file rồi chèn lại, theo thứ tự pickup\_ts. Tập file do block điều phối chọn theo batch đã nạp, không theo mốc thời gian. is\_suspected\_duplicate được đối soát lại sau mỗi lần nạp, kể cả với dòng ở file khác. dw\_created\_at \= dw\_updated\_at \= thời điểm chạy |
| A20 | record\_hash trong Fact | Chuỗi hex 32 ký tự của md5\_number (không trùng với md5 hex thông thường) |
| A21 | Cột của 6 bảng agg\_\* (mục 7.1) | Schema olap, khóa theo Grain mục 7.1 (tên khóa trùng dimension, xem mục 7.1). Số đếm là BIGINT, tiền là DECIMAL(18,2), tử số dạng số thực là DOUBLE; mọi measure là tổng, không lưu tỷ lệ. Mỗi bảng chỉ giữ measure mà câu hỏi nó phục vụ cần. **agg\_pickup\_daily** (BQ01–03, 07–11, 13): recorded, valid, revenue\_eligible, pickup\_eligible, pickup\_mappable, passenger\_eligible, speed\_eligible, tip\_eligible \_count; revenue\_amount, recorded\_amount, negative\_amount, passenger\_sum, distance\_sum và duration\_sum (tập Valid, giây), speed\_sum, tip\_pct\_sum, tip\_amount\_sum, fare\_sum\_tip; và 10 cột revenue\_fare\_amount, \_extra\_amount, \_mta\_tax, \_tip\_amount, \_tolls\_amount, \_improvement\_surcharge, \_congestion\_surcharge, \_airport\_fee, \_cbd\_congestion\_fee, \_residual là thành phần tiền trên tập Revenue Eligible (BQ10). **agg\_pickup\_hourly** (BQ02, 04, 13): recorded, pickup\_eligible, pickup\_mappable, revenue\_eligible \_count, revenue\_amount, recorded\_amount. **agg\_dropoff\_hourly** (BQ04, 12): recorded\_trip\_count, dropoff\_eligible\_count, dropoff\_mappable\_count. **agg\_od\_monthly** (BQ06): recorded\_trip\_count, valid\_trip\_count. **agg\_profile\_monthly** (BQ05, 08): recorded, valid, passenger\_eligible, speed\_eligible, tip\_eligible \_count, speed\_sum, tip\_pct\_sum, tip\_amount\_sum, fare\_sum\_tip. **agg\_quality\_monthly** (BQ14): recorded\_trip\_count, valid\_trip\_count, số dòng true của từng trong 13 cờ, ba cột \*\_evaluated\_count làm mẫu số cho cờ có thể NULL, trips\_with\_issue\_count, quality\_issue\_total. Mappable là Spatial Eligible (mục 4.6): Pickup hoặc Drop-off Eligible và vùng tương ứng có hình. cube\_\* dùng đúng bộ measure của agg\_pickup\_daily. Bảng dựng lại hoàn toàn từ Fact sau mỗi lần nạp |
| A22 | Xuất cho Power BI | Block export\_parquet (Data Exporter) ghi parquet nén zstd vào data/export\_parquet: 7 dimension, dim\_location\_geometry chỉ gồm location\_key, geometry\_type, centroid\_lat, centroid\_lon (cột WKT không xuất; bản đồ dùng taxi\_zones.topojson ghi cùng thư mục, A12), 6 bảng agg\_\* và 2 cube\_\*. Không xuất fact\_taxi\_trip (lý do ở mục 7.1) |

[image1]: <data:image/png;base64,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>