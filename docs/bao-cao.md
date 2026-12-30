# **1 Tổng quan đề tài**

## **1.1 Bối cảnh**

Yellow Taxi là một trong những phương tiện vận tải hành khách chính của New York. Cơ quan NYC Taxi and Limousine Commission (TLC) công bố dữ liệu từng chuyến đi, gồm thời gian, điểm đón/trả, số hành khách, quãng đường, giá cước, phụ phí và hình thức thanh toán.

Dữ liệu có hàng chục triệu dòng mỗi năm, cách ghi nhận khác nhau giữa các Vendor và schema thay đổi theo năm (ví dụ phí CBD chỉ xuất hiện từ 2025). Đồ án xây dựng kho dữ liệu đa chiều, quy trình ETL tự động và dashboard để phân tích sản lượng, doanh thu và luồng di chuyển, đồng thời kiểm soát chất lượng dữ liệu.

## **1.2 Đối tượng sử dụng**

Hệ thống giả định phục vụ NYC TLC; đây không phải sản phẩm do TLC đặt hàng.

| **Đối tượng** | **Nhu cầu** |
|----|----|
| Quản lý vận tải | Theo dõi số chuyến, doanh thu, tăng trưởng |
| Chuyên viên phân tích | Giải thích biến động theo MoM, YoY, cơ cấu giá cước |
| Chuyên viên quy hoạch | Xác định khu vực và giờ cao điểm, tuyến phổ biến |
| Chuyên viên chất lượng dữ liệu | Theo dõi dữ liệu thiếu, ngoại lai, sai lệch theo Vendor |

## **1.3 Phạm vi và giới hạn**

**Phạm vi.** Nhóm dùng 24 file Parquet tháng 01/2024–12/2025 (89.892.322 bản ghi), cùng Taxi Zones Lookup và Taxi Zones Boundary. Thiết kế vẫn mở rộng được nhờ Incremental Load theo tháng và Dim Date có thể kéo dài.

**Giới hạn dữ liệu.**

- Không có mã hành khách, tài xế hay phương tiện, nên số hành khách không phải số khách duy nhất.

- VendorID là nhà cung cấp công nghệ, không phải hãng taxi. Dữ liệu không có chi phí nên không tính lợi nhuận.

- Tip tiền mặt không được ghi nhận đầy đủ; tổng tiền không phải doanh thu thuần.

- OD chỉ là cặp vùng đón/trả, không phải lộ trình GPS.

- Cách ghi nhận khoản tiền âm và phụ phí chưa được TLC xác nhận. Giá trị thiếu không được tự điền 0.

## **1.4 Yêu cầu**

| **Nhóm yêu cầu** | **Nội dung** |
|----|----|
| Phân tích | Số chuyến, hành khách, doanh thu, tốc độ, khoảng cách, thanh toán; so sánh MoM, YoY; phân rã biến động doanh thu |
| OLAP | Lọc theo thời gian, địa lý, Vendor, Rate Code, Payment Type; drill-down, roll-up |
| ETL | Full Load, Incremental Load, chạy lại không sinh dòng trùng |
| Chất lượng | Kiểm thử khóa, grain, miền giá trị, đối soát số dòng |
| Truy vết | Metadata file, batch, phiên bản quy tắc, nhật ký kiểm thử |
| Công cụ | Python, DuckDB, GeoPandas, Mage, dbt, Power BI |

# **2 Câu hỏi nghiệp vụ và KPI**

## **2.1 Câu hỏi nghiệp vụ**

Các câu hỏi dưới đây lấy từ yêu cầu cơ bản và nâng cao của đề bài. Mã BQ được dùng xuyên suốt báo cáo để truy vết từ câu hỏi đến thiết kế.

| **Mã** | **Câu hỏi** | **KPI** | **Xem theo** |
|----|----|----|----|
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

Dữ liệu không có chi phí, và total_amount đã gồm thuế, phí cầu đường và tip, nên Revenue là tổng giá trị giao dịch, không phải doanh thu thuần. Nhóm dùng các chỉ tiêu sau:

| **Chỉ tiêu** | **Định nghĩa** |
|----|----|
| Recorded Transaction Amount | Tổng total_amount của mọi dòng trong Fact, giữ dấu âm |
| Revenue | Tổng total_amount trên các dòng Revenue Eligible (mục 4.6) |
| Revenue per Trip | Revenue chia số dòng Revenue Eligible |
| Negative Amount | Tổng total_amount âm, báo cáo riêng; không gọi là hoàn tiền vì TLC chưa xác nhận (TV05) |

Các quy tắc đi kèm:

- Dùng total_amount nguồn, không tự tính lại từ các thành phần. Phần lệch (28.848.843 dòng, 32,09%) được lưu thành cột residual (TV08).

- Payment Type 3 (No Charge) và 4 (Dispute) loại khỏi Revenue, nhưng vẫn nằm trong Recorded Transaction Amount và trong số chuyến theo hình thức thanh toán của BQ03 (TV06).

- Revenue Eligible không xét quãng đường (TV07). Có 2.049.664 dòng có quãng đường ≤ 0 nhưng total_amount \> 0; 1.705.185 dòng trong số đó thỏa các điều kiện doanh thu còn lại, tổng 58,58 triệu USD. Các dòng này được tính vào doanh thu nhưng không tính vào số chuyến hợp lệ, quãng đường và tốc độ.

- So sánh giữa các Vendor cần kèm cảnh báo: VendorID 1 không cộng một số phụ phí vào total_amount (mục 3.2).

## **2.3 Quy tắc thời gian và địa lý**

Số chuyến và doanh thu tính theo thời điểm và vùng đón. Ví dụ: chuyến Queens → Manhattan tính cho Queens. Riêng Drop-off Count dùng thời điểm và vùng trả. Hai góc nhìn này không được cộng chung. Dashboard phải ghi rõ đang lọc theo thời điểm đón hay trả.

# **3 Dữ liệu nguồn và Data Profiling**

## **3.1 Các bảng nguồn**

| **Nguồn** | **Định dạng** | **Quy mô** | **Nội dung** | **Dùng làm** |
|----|----|----|----|----|
| Yellow Taxi 2024 | Parquet (12 file) | 41.169.720 dòng | Mỗi dòng là một chuyến taxi | Fact |
| Yellow Taxi 2025 | Parquet (12 file) | 48.722.602 dòng | Như trên | Fact |
| Taxi Zones Lookup | CSV | 265 dòng | Mã vùng, tên Zone, Borough | Dim Location |
| Taxi Zones Boundary | Shapefile | 263 hình | Ranh giới từng vùng | Bảng hình học, bản đồ |

Tổng cộng 89.892.322 chuyến. Quan hệ giữa các nguồn:

- Chuyến đi nối với Lookup qua PULocationID (vùng đón) và DOLocationID (vùng trả). Không có mã vùng nào nằm ngoài Lookup (0 dòng).

- Lookup nối với Boundary qua LocationID. Shapefile có 263 hình, mỗi LocationID từ 1 đến 263 đúng một hình (23 hình gồm nhiều phần); Zone 264 và 265 không có hình. Không nối theo tên Zone vì tên bị trùng: "Corona" dùng cho LocationID 56 và 57, "Governor's Island/Ellis Island/Liberty Island" dùng cho 103, 104 và 105.

- Cột cbd_congestion_fee chỉ có trong các file năm 2025. Theo từ điển dữ liệu Yellow Taxi của TLC, đây là phí cho mỗi chuyến vào Congestion Relief Zone của MTA, áp dụng từ 05/01/2025. Khi gộp 24 file theo tên cột, các dòng năm 2024 nhận NULL; cờ is_cbd_applicable cho biết chuyến có thuộc thời gian áp dụng phí hay không (TV17).

## **3.2 Phát hiện chính và cách xử lý**

Cột Xử lý ghi mã quy tắc ở bảng truy vết mục 3.3.

| **Nhóm** | **Phát hiện** | **Số dòng** | **Xử lý** |
|----|----|----|----|
| Dữ liệu thiếu | 5 cột trống đồng loạt (passenger_count, RatecodeID, store_and_fwd_flag, congestion_surcharge, Airport_fee), trùng với chuyến Flex Fare | 15.703.126 (17,47%) | Giữ, không điền giá trị thay thế (TV13) |
|  | Số khách bằng 0, trống hoặc lớn hơn 6 | 16.364.972 (18,2%) | Nhóm Unknown (TV12) |
| Mã nguồn | RatecodeID 99 ("Null/unknown" theo từ điển TLC) | 1.271.371 | Thành viên thường của Dim Rate Code (TV14) |
|  | Payment Type 5 (Unknown) | 7 | Thành viên thường của Dim Payment Type (TV14) |
| Tiền | total_amount không bằng tổng các khoản thành phần | 28.848.843 (32,09%) | Giữ số gốc, lưu residual (TV08) |
|  | Cước (fare_amount) âm | 3.579.644 (3,98%) | Gắn cờ, không đổi dấu (TV05) |
| Quãng đường, thời gian | Quãng đường ≤ 0 | 2.179.263 (2,42%) | Không thuộc tập Valid (TV07) |
|  | Quãng đường ≤ 0 nhưng total_amount \> 0 | 2.049.664 | Vẫn tính doanh thu (TV07) |
|  | Quãng đường trên 100 dặm | 4.483 | Nhóm Outlier (TV09) |
|  | Tốc độ trên 80 mph | 26.945 | Loại khỏi KPI tốc độ (TV10) |
|  | Giờ trả trước giờ đón | 3.810 | Không tính thời lượng, tốc độ (TV10) |
|  | Giờ đón ngoài 2024–2025 | 59 | Không vào Fact (TV03) |
| Trùng lặp | Trùng 7 cột (Vendor, giờ đón, giờ trả, vùng đón, vùng trả, fare_amount, total_amount) nhưng khác cột khác | 22 dòng (11 cặp) | Giữ, gắn cờ (TV02) |
|  | Trùng toàn bộ mọi cột | 5 | Giữ một dòng (TV01) |
| Vùng địa lý | Zone 264, 265 không có hình trên bản đồ | 249.244 lượt đón, 694.524 lượt trả | Báo cáo riêng là "ngoài bản đồ" (TV15) |

Ghi chú:

- Tổng hợp các lỗi quãng đường và tiền: 5.468.851 dòng (6,08%). Các nhóm lỗi chồng lấp nhau nên không cộng các dòng trong bảng để ra số dòng lỗi.

- Trước khi loại TV01 có 16 cặp trùng 7 cột: 5 cặp trùng toàn bộ (TV01) và 11 cặp chỉ trùng 7 cột (TV02). Cờ TV02 gắn cho cả hai dòng của mỗi cặp nên có 22 dòng.

- Phần lệch của total_amount có hai nguồn chính. Trong 15.498.060 dòng lệch không phải Flex, phần lớn là VendorID 1 với total_amount nhỏ hơn tổng thành phần đúng bằng phụ phí congestion, CBD hoặc airport đã ghi ở cột riêng (chênh từ −1,75 đến −5,00 USD). Trong 13.350.783 dòng lệch là Flex, congestion_surcharge trống nhưng total_amount vẫn gồm 2,50 USD (chênh +2,50 USD).

- Quãng đường trung bình thô tăng từ 4,98 lên 6,84 dặm, nhưng khi bỏ chuyến trên 100 dặm chỉ tăng từ 3,36 lên 3,40. Mức tăng do vài giá trị cực lớn, không phải khách đi xa hơn.

- Tỷ lệ Flex tăng từ 9,94% (2024) lên 23,83% (2025), nên năm 2025 thiếu số khách và phụ phí nhiều hơn. So sánh hai năm phải kèm độ phủ dữ liệu (TV18).

## **3.3 Ảnh hưởng đến thiết kế**

Staging giữ nguyên toàn bộ dữ liệu gốc. DDS giữ mọi dòng có giờ đón trong 2024–2025 sau khi loại dòng trùng hoàn toàn; dòng lỗi được gắn cờ và mỗi KPI chỉ dùng tập dòng đủ điều kiện (mục 4.6). Cách này thay cho đề xuất cũ là loại 5,47 triệu dòng, để không mất dữ liệu và vẫn đối soát được.

Bảng dưới ghi, với từng phát hiện ở mục 3.2, câu hỏi nghiệp vụ bị ảnh hưởng, quyết định thiết kế được chọn, bước mô hình hóa và mục áp dụng. Các mục sau tham chiếu mã TV thay vì nhắc lại quy tắc.

| **Mã** | **Phát hiện** | **BQ** | **Quyết định thiết kế** | **Bước** | **Mục** |
|----|----|----|----|----|----|
| TV01 | Trùng toàn bộ mọi cột: 5 dòng | BQ01, BQ06, BQ07 | Giữ dòng có (source_file_id, source_row_number) nhỏ nhất; các dòng còn lại không vào Fact và được ghi vào duplicate_log | Grain | 4.2, 4.4 |
| TV02 | Trùng 7 cột nhưng khác các cột còn lại: 11 cặp, 22 dòng | BQ01, BQ14 | Giữ tất cả, gắn cờ is_suspected_duplicate, vì hai chuyến khác nhau vẫn có thể trùng 7 cột này | Grain, Facts | 4.4, 4.5 |
| TV03 | Giờ đón ngoài 2024–2025: 59 dòng | BQ01, BQ11 | Không thuộc grain nên không vào Fact; vẫn giữ ở Staging để đối soát | Grain | 4.2 |
| TV04 | Lỗi quãng đường hoặc tiền: 5.468.851 dòng (6,08%), các lỗi chồng lấp | Tất cả | Giữ trong Fact và gắn cờ, không xóa; mỗi KPI chỉ dùng tập dòng của nó | Grain, Measures | 4.2, 4.6 |
| TV05 | Fare âm: 3.579.644 dòng; có total_amount âm | BQ02, BQ07, BQ09, BQ10 | Revenue chỉ tính khi 0 \< total_amount ≤ 1.000 USD và 0 ≤ fare_amount ≤ 1.000 USD; tổng tiền âm báo cáo riêng là Negative Amount | Measures | 2.2, 4.6 |
| TV06 | Payment Type 3 (No Charge) và 4 (Dispute) | BQ02, BQ07, BQ09 | Loại khỏi Revenue; giữ trong Recorded Amount và trong số chuyến theo hình thức thanh toán (BQ03) | Measures | 2.2, 4.6 |
| TV07 | Quãng đường ≤ 0: 2.179.263 dòng, trong đó 2.049.664 dòng có total_amount \> 0 | BQ02, BQ06, BQ07 | Không thuộc Valid nhưng vẫn tính Revenue: Revenue Eligible không xét quãng đường, vì tiền đã thu, chỉ thiếu số đo quãng đường | Measures | 2.2, 4.6 |
| TV08 | total_amount lệch tổng thành phần: 28.848.843 dòng (32,09%) | BQ10 | Dùng total_amount gốc; lưu known_component_sum và amount_residual; phân rã doanh thu ghi kèm tỷ trọng residual của từng kỳ | Facts, Measures | 2.2, 6.2, 6.9 |
| TV09 | Quãng đường trên 100 dặm: 4.483 dòng | BQ05 | Valid yêu cầu 0 \< quãng đường ≤ 100 dặm; Trip Profile có nhóm Outlier cho quãng đường trên 100 dặm | Dimensions, Measures | 4.6, 5.7 |
| TV10 | Tốc độ trên 80 mph: 26.945 dòng; giờ trả trước giờ đón: 3.810 dòng | BQ08 | Speed Eligible: thuộc Valid, thời lượng ≥ 60 giây, quãng đường ≥ 0,1 dặm, tốc độ ≤ 80 mph | Measures | 4.6, 6.6 |
| TV11 | Tip tiền mặt không được ghi nhận; có fare âm hoặc bằng 0 | BQ08 | Tip Eligible: payment_type = 1, fare_amount ≥ 3 USD (mức cước khởi điểm), tip_amount ≥ 0 | Measures | 4.6, 6.6 |
| TV12 | Số khách bằng 0, trống hoặc lớn hơn 6: 16.364.972 dòng | BQ01, BQ05 | Passenger Eligible yêu cầu 1–6 khách; nhóm 5+ của đề là Large Group (5–6); trên 6 khách xếp vào Unknown vì vượt sức chở | Dimensions, Measures | 4.6, 5.7 |
| TV13 | 5 cột trống đồng loạt ở chuyến Flex: 15.703.126 dòng | BQ03, BQ05, BQ08 | Không điền giá trị thay thế; NULL nối vào khóa 0 Missing, quy ước chung cho mọi dimension | Dimensions | 4.3, 5.6, 5.8 |
| TV14 | Mã nguồn mang nghĩa unknown: RatecodeID 99, Payment Type 5, LocationID 264 | BQ03, BQ05, BQ08 | Là thành viên thường, có khóa riêng, không dùng khóa 0; Payment Type 0 (Flex) cũng là giá trị hợp lệ | Dimensions | 5.4, 5.6, 5.8 |
| TV15 | Zone 264, 265 không có hình; tên zone bị trùng | BQ12 | has_geometry = 0 và báo cáo riêng là "ngoài bản đồ"; luôn nối theo LocationID, không theo tên | Dimensions | 4.6, 5.4, 5.5 |
| TV16 | Các lỗi chồng lấp, một dòng có thể vi phạm nhiều quy tắc | BQ14 | Mỗi quy tắc là một cờ riêng có định nghĩa; quality_issue_count là số quy tắc bị vi phạm, không phải số dòng lỗi | Facts | 4.5, 6.2 |
| TV17 | cbd_congestion_fee chỉ có từ năm 2025 | BQ10, BQ11 | Dòng trước 05/01/2025 nhận NULL, kèm cờ is_cbd_applicable; known_component_sum tính khoản trống bằng 0; so sánh YoY tiền mỗi chuyến tách riêng khoản CBD | Facts, Measures | 3.1, 6.2, 6.8 |
| TV18 | Tỷ lệ Flex tăng từ 9,94% lên 23,83% | BQ11 | So sánh hai năm phải kèm độ phủ số khách và độ phủ doanh thu | Measures | 6.5, 6.8 |

Ngưỡng và quy tắc trong bảng là phiên bản 1 (rule_version = 1). Khi một quy tắc thay đổi, mã TV giữ nguyên và phiên bản tăng lên; quy tắc bị bỏ được đánh dấu hủy, không dùng lại mã đó cho quy tắc khác.

# **4 Quy trình nghiệp vụ và grain**

## **4.1 Quy trình nghiệp vụ**

Quy trình nghiệp vụ được chọn là Taxi Trip Transaction: mỗi bản ghi mô tả một chuyến đi, từ lúc đón (thời gian, vùng) đến lúc trả, kèm số khách, quãng đường, cước, phụ phí, tip và hình thức thanh toán. Cả 14 câu hỏi ở mục 2.1 đều dựa trên quy trình này. Nguồn không có nhật ký từng sự kiện nên mô hình chỉ có một fact ở cấp chuyến.

## **4.2 Grain của Fact Taxi Trip**

**Grain:** một dòng là một chuyến taxi trong file nguồn có giờ đón từ 01/01/2024 đến 31/12/2025 (TV03), sau khi loại các dòng trùng hoàn toàn (TV01). Đây là transaction fact. Dòng dữ liệu là bản ghi chuyến đi do thiết bị gửi về, nên có thể gồm cả chuyến bị hủy hoặc lỗi; các chuyến này được gắn cờ (mục 4.5), không bị xóa (TV04).

**Lý do chỉ dùng một Fact:** mỗi dòng nguồn đã chứa đủ thời gian, vùng đón/trả, số khách, quãng đường, biểu giá và tiền ở cùng một grain. Nguồn không có dữ liệu riêng cho từng hành khách hay từng lần thanh toán. Nếu tách thành Fact Doanh thu, Fact Hành khách, Fact Chuyến đi thì ba bảng cùng grain, trùng dữ liệu và khó đối soát. Hai sự kiện đón và trả được biểu diễn bằng hai vai trò của Date, Time và Location trong cùng một dòng Fact.

## **4.3 Grain của các dimension**

| **Dimension** | **Mỗi dòng là** | **Số dòng dự kiến** |
|----|----|----|
| Dim Date | Một ngày | 733: 731 ngày của 2024–2025, ngày 01/01/2026 và khóa 0 |
| Dim Time | Một phút trong ngày | 1.441: 1.440 phút và khóa 0 |
| Dim Location | Một Taxi Zone | 266: 265 zone và khóa 0 |
| Dim Vendor | Một mã Vendor | 5: 4 mã và khóa 0 |
| Dim Rate Code | Một mã biểu giá | 8: mã 1–6, mã 99 và khóa 0 |
| Dim Payment Type | Một hình thức thanh toán | 8: mã 0–6 và khóa 0 |
| Dim Trip Profile | Một tổ hợp nhóm khách, nhóm quãng đường, cờ lưu-gửi | 73: 72 tổ hợp (4 × 6 × 3) và khóa 0 |

Khóa 0 là thành viên Missing, dùng chung cho mọi dimension khi giá trị nguồn là NULL hoặc không tra được (TV13). Dim Date có thêm ngày 01/01/2026 vì chuyến đón cuối ngày 31/12/2025 có thể trả sau nửa đêm.

## **4.4 Định danh và khử trùng**

Nguồn không có mã chuyến. Nhóm dùng các cột sau để định danh và truy vết:

| **Cột** | **Vai trò** |
|----|----|
| trip_key | Khóa thay thế (surrogate key) của Fact, do kho dữ liệu sinh |
| source_file_id | Mã file nguồn trong manifest |
| source_row_number | Số thứ tự dòng trong file; cùng với source_file_id định vị chính xác dòng nguồn |
| record_hash | Hash nội dung dòng, dùng để phát hiện trùng |
| source_batch_id | Đợt nạp dữ liệu |

Quy tắc xử lý trùng:

- Trùng toàn bộ nội dung (5 dòng): giữ dòng có source_file_id, source_row_number nhỏ nhất; các dòng còn lại không vào Fact và được ghi vào bảng duplicate_log (TV01).

- Trùng 7 cột (VendorID, giờ đón, giờ trả, vùng đón, vùng trả, fare_amount, total_amount) nhưng khác các cột khác (11 cặp, 22 dòng): giữ tất cả, gắn cờ is_suspected_duplicate, vì hai chuyến khác nhau vẫn có thể trùng 7 cột này (TV02).

## **4.5 Cờ chất lượng**

Mỗi quy tắc kiểm tra là một cờ riêng trong Fact (TV16). Cờ loại Mô tả ghi đặc điểm của chuyến; cờ loại Lỗi ghi một vi phạm. quality_issue_count chỉ đếm các cờ loại Lỗi đang bằng 1, nên là số quy tắc mà dòng vi phạm, không phải số dòng lỗi. Cờ nhận NULL khi không đủ dữ liệu để đánh giá.

| **Cờ** | **Loại** | **Bằng 1 khi** | **NULL khi** | **Mã** |
|----|----|----|----|----|
| is_flex_fare | Mô tả | payment_type = 0 | Không | TV13 |
| is_cbd_applicable | Mô tả | Giờ đón từ 05/01/2025 | Không | TV17 |
| is_pickup_mappable | Mô tả | Vùng đón có hình trên bản đồ (LocationID 1–263) | Thiếu mã vùng | TV15 |
| is_dropoff_mappable | Mô tả | Vùng trả có hình trên bản đồ | Thiếu mã vùng | TV15 |
| is_negative_fare | Lỗi | fare_amount \< 0 | fare_amount trống | TV05 |
| is_negative_total | Lỗi | total_amount \< 0 | total_amount trống | TV05 |
| is_invalid_duration | Lỗi | Thời lượng ≤ 0 hoặc \> 86.400 giây | Thiếu giờ đón hoặc giờ trả | TV10 |
| is_distance_outlier | Lỗi | trip_distance \> 100 dặm | trip_distance trống | TV09 |
| is_speed_outlier | Lỗi | Tốc độ \> 80 mph | Không tính được tốc độ | TV10 |
| is_passenger_unknown | Lỗi | passenger_count trống, bằng 0 hoặc lớn hơn 6 | Không | TV12 |
| is_total_inconsistent | Lỗi | Chênh lệch giữa total_amount và known_component_sum lớn hơn 0,01 USD | Có khoản thành phần trống | TV08 |
| is_fee_component_missing | Lỗi | Có ít nhất một khoản phụ phí trống (không xét CBD khi is_cbd_applicable = 0) | Không | TV13 |
| is_suspected_duplicate | Lỗi | Trùng 7 cột với dòng khác nhưng không trùng toàn bộ | Không | TV02 |

## **4.6 Các tập dòng dùng để tính KPI**

Không phải dòng nào cũng dùng được cho mọi KPI. Ví dụ tính tốc độ cần quãng đường và thời gian hợp lệ, còn đếm số chuyến thì không. Vì vậy mỗi KPI dùng một tập dòng riêng, đánh dấu bằng cột đếm 0/1 trong Fact (mục 6.2). Bảng dưới là nơi duy nhất ghi ngưỡng của các tập; các mục khác chỉ tham chiếu.

Recorded (mọi dòng trong Fact)

├── Valid: thời gian, quãng đường, tiền đều hợp lý

│ ├── Passenger Eligible: số hành khách

│ ├── Speed Eligible: tốc độ

│ └── Tip Eligible: tip %

├── Revenue Eligible: doanh thu (không phụ thuộc Valid)

└── Pickup / Drop-off Eligible: lượt đón, lượt trả

└── Spatial Eligible: bản đồ

| **Tập** | **Dùng cho KPI** | **Điều kiện** | **Mã** |
|----|----|----|----|
| Recorded | Số chuyến ghi nhận, tổng tiền ghi nhận | Mọi dòng trong Fact | TV04 |
| Valid | Số chuyến hợp lệ, quãng đường, thời lượng, tuyến | 0 \< thời lượng ≤ 86.400 giây; 0 \< quãng đường ≤ 100 dặm; fare_amount ≥ 0; total_amount \> 0 | TV04, TV09 |
| Revenue Eligible | Doanh thu, doanh thu mỗi chuyến | 0 \< total_amount ≤ 1.000 USD; 0 ≤ fare_amount ≤ 1.000 USD; payment_type khác 3 và 4; không xét quãng đường | TV05, TV06, TV07 |
| Passenger Eligible | Số hành khách | Valid; passenger_count từ 1 đến 6 | TV12 |
| Speed Eligible | Tốc độ trung bình | Valid; thời lượng ≥ 60 giây; quãng đường ≥ 0,1 dặm; tốc độ ≤ 80 mph | TV10 |
| Tip Eligible | Tip trung bình (%) | Valid; payment_type = 1; fare_amount ≥ 3 USD; tip_amount ≥ 0 | TV11 |
| Pickup Eligible | Số lượt đón | Recorded | TV04 |
| Drop-off Eligible | Số lượt trả | Recorded; giờ trả sau giờ đón | TV10 |
| Spatial Eligible | Bản đồ | Pickup (hoặc Drop-off) Eligible và vùng tương ứng có hình | TV15 |

Các lưu ý:

- Số tiền trên 500 USD được cảnh báo nhưng vẫn tính; chỉ loại khỏi doanh thu khi vượt 1.000 USD.

- Ngưỡng fare_amount ≥ 3 USD của Tip Eligible bằng mức cước khởi điểm của Yellow Taxi; chuyến có cước thấp hơn cho tip % lớn bất thường.

- Bản đồ dùng cùng tập với số lượt đón, trả. Zone 264 và 265 được báo cáo riêng là "ngoài bản đồ".

- Số dòng của từng tập sẽ được công bố sau khi chạy ETL.

# **5 Dimensions và hierarchies**

Mô hình có 7 dimension. Date, Time và Location đóng hai vai trò (đón và trả) trong Fact.

## **5.1 Danh sách dimension và hierarchy**

| **Dimension** | **Mỗi dòng là** | **Surrogate Key** | **Business Key** | **SCD** |
|----|----|----|----|----|
| Dim Date | Một ngày | date_key | full_date | Type 0 |
| Dim Time | Một phút trong ngày | time_key | minute_of_day | Type 0 |
| Dim Location | Một Taxi Zone | location_key | location_id | Type 1 |
| Dim Vendor | Một mã Vendor | vendor_key | vendor_id | Type 1 |
| Dim Rate Code | Một mã biểu giá | rate_code_key | rate_code_id | Type 1 |
| Dim Payment Type | Một hình thức thanh toán | payment_type_key | payment_type_id | Type 1 |
| Dim Trip Profile | Một tổ hợp nhóm khách, quãng đường, cờ lưu-gửi | trip_profile_key | Tổ hợp 3 thuộc tính | Type 0 |

Type 0 là không đổi. Type 1 là ghi đè khi mô tả thay đổi. Nguồn không có lịch sử thuộc tính nên không dùng Type 2.

| **Dimension** | **Hierarchy** | **Thuộc tính độc lập** |
|----|----|----|
| Date | Năm → Quý → Tháng → Ngày | Thứ trong tuần, is_weekend, is_holiday |
| Time | Khung giờ → Giờ → Phút | Không có |
| Location | Nhóm vùng (location_group) → Borough → Zone | service_zone, is_airport, has_geometry |
| Rate Code | Nhóm biểu giá → Mã biểu giá | Không có |
| Payment Type | Nhóm thanh toán → Hình thức thanh toán | Không có |
| Vendor, Trip Profile | Không có thứ bậc | Các thuộc tính dùng để lọc và so sánh |

Ví dụ drill-down: 2025 → Q2 → 2025-05 → 2025-05-14; roll-up là đi ngược lại. Nhãn year_month và year_quarter được dùng để không gộp nhầm tháng 5/2024 với tháng 5/2025.

## **5.2 Dim Date**

Thuộc tính: date_key (dạng YYYYMMDD), full_date, day_of_month, day_of_week_number (ISO 1–7), day_of_week_name, month_number, month_name, quarter_number, calendar_year, year_month, year_quarter, is_weekend, is_holiday, holiday_name.

Phạm vi: 731 ngày (01/01/2024–31/12/2025), cộng ngày 01/01/2026 cho chuyến đón cuối năm trả sau nửa đêm, cộng khóa 0 (Missing) cho ngày thiếu hoặc nằm ngoài phạm vi. is_holiday và holiday_name theo lịch nghỉ lễ liên bang Mỹ (11 ngày mỗi năm). Ngày tính theo giờ địa phương New York như nguồn; nguồn không có múi giờ nên không quy đổi UTC.

## **5.3 Dim Time**

Thuộc tính: time_key (bằng phút trong ngày cộng 1; khóa 0 là Missing), minute_of_day (0–1439), full_time, hour_number, minute_number, time_period. Cộng 1 vào khóa để phút 00:00 không trùng với khóa 0.

| **Khung giờ** | **Thời gian** |
|---------------|---------------|
| Early Morning | 00:00–05:59   |
| Morning       | 06:00–11:59   |
| Afternoon     | 12:00–16:59   |
| Evening       | 17:00–20:59   |
| Night         | 21:00–23:59   |

Fact giữ thêm timestamp gốc đến giây. Giờ cao điểm xem bằng biểu đồ nhiệt giờ × thứ, không lưu thành cờ trong dimension.

## **5.4 Dim Location**

Thuộc tính: location_key, location_id, zone_name, borough_name, service_zone, location_group, is_airport, has_geometry, dw_updated_at.

| **LocationID** | **Borough nguồn** | **location_group** | **Ghi chú** |
|----|----|----|----|
| Thuộc 5 borough | Manhattan, Brooklyn, Queens, Bronx, Staten Island | NYC | 132 (JFK) và 138 (LaGuardia) có is_airport = 1 |
| 1 | EWR | EWR | Newark Airport, is_airport = 1, không thuộc 5 borough |
| 264 | Unknown | Unknown | Mã unknown của nguồn, không có hình (TV14, TV15) |
| 265 | N/A | Outside NYC | Ngoài NYC, không có hình (TV15) |
| NULL hoặc không có trong Lookup | Không có | Missing | Khóa 0 (TV13) |

Báo cáo "5 borough" lọc location_group = NYC. Các nhóm còn lại gộp thành dòng "Khác" để tổng vẫn khớp tổng số chuyến. Nối bảng theo LocationID, không theo tên zone (mục 3.1). Khi đọc CSV, giữ nguyên chuỗi "N/A" của nguồn, không chuyển thành NULL.

## **5.5 Bảng hình học dim_location_geometry**

Thuộc tính: location_key (khóa chính, đồng thời là khóa ngoại đến Dim Location), geometry, geometry_type, centroid_lat, centroid_lon.

Hình được lưu một lần cho mỗi zone (263 dòng), không lặp trong gần 90 triệu dòng Fact. Đây là bảng hỗ trợ có quan hệ 1:0..1 với Dim Location, không phải Fact. Zone 264, 265 và khóa 0 không có dòng tương ứng, nên has_geometry = 0 (TV15).

Hệ tọa độ nguồn là NAD83 / New York Long Island (feet), tức EPSG:2263; GeoPandas kiểm tra hình hợp lệ rồi chuyển sang EPSG:4326 khi xuất bản đồ. Bảng được xuất thành TopoJSON cho Shape Map của Power BI; tọa độ centroid dùng để vẽ chấm tròn bằng visual bản đồ thường nếu Shape Map không đủ.

## **5.6 Dim Vendor, Rate Code, Payment Type**

Vendor: 1 = Creative Mobile Technologies (CMT); 2 = Curb Mobility (VTS trong đề bài); 6 = Myle Technologies; 7 = Helix. Vendor là nhà cung cấp thiết bị, không phải hãng taxi. Báo cáo theo đề bài lọc mã 1 và 2; mã 6 và 7 được giữ lại và báo cáo riêng.

| **Mã Rate Code** | **Tên**                   | **Nhóm biểu giá** |
|------------------|---------------------------|-------------------|
| 1                | Standard Rate             | Standard          |
| 2                | JFK                       | Airport           |
| 3                | Newark                    | Airport           |
| 4                | Nassau or Westchester     | Regional          |
| 5                | Negotiated Fare           | Negotiated        |
| 6                | Group Ride                | Group Ride        |
| 99               | Null/Unknown (theo nguồn) | Unknown           |
| NULL             | Missing (khóa 0)          | Missing           |

| **Mã Payment Type** | **Tên**              | **Nhóm thanh toán** |
|---------------------|----------------------|---------------------|
| 0                   | Flex Fare            | Flex                |
| 1                   | Credit Card          | Card / Cash         |
| 2                   | Cash                 | Card / Cash         |
| 3                   | No Charge            | Other               |
| 4                   | Dispute              | Other               |
| 5                   | Unknown (theo nguồn) | Unknown             |
| 6                   | Voided Trip          | Other               |
| NULL                | Missing (khóa 0)     | Missing             |

- Rate Code NULL (15.703.126 dòng, đều là chuyến Flex) nối vào khóa 0 Missing, không gán Standard (TV13).

- RatecodeID 99 và Payment Type 5 là mã unknown do nguồn ghi, được giữ là thành viên thường để phân biệt với dữ liệu thiếu (TV14).

- Mã Payment 0 (Flex Fare) là giá trị hợp lệ của nguồn, không phải Missing. Không suy ra Flex là thẻ hay tiền mặt.

## **5.7 Dim Trip Profile**

Dimension gom ba thuộc tính nhỏ thành một bảng (junk dimension) để Fact không phải thêm ba cột khóa. Có 4 × 6 × 3 = 72 tổ hợp, mỗi tổ hợp một khóa cố định. Các thuộc tính không có thứ bậc, chỉ dùng để lọc và so sánh.

| **Thuộc tính**    | **Giá trị**     | **Điều kiện**       |
|-------------------|-----------------|---------------------|
| Passenger Group   | Solo            | 1 khách             |
|                   | Small Group     | 2–4 khách           |
|                   | Large Group     | 5–6 khách           |
|                   | Unknown         | NULL, 0 hoặc trên 6 |
| Distance Band     | Short           | 0 \< d \< 2 dặm     |
|                   | Medium          | 2 ≤ d \< 5          |
|                   | Long            | 5 ≤ d \< 10         |
|                   | Very Long       | 10 ≤ d ≤ 100        |
|                   | Outlier         | d \> 100            |
|                   | Invalid         | d ≤ 0 hoặc thiếu    |
| Store and Forward | Y / N / Unknown | Theo nguồn          |

- Fact vẫn giữ passenger_count và trip_distance gốc.

- Nhóm "5+" của đề bài được thể hiện là Large Group (5–6 khách); khách trên 6 (430 dòng) nằm ở Unknown vì vượt sức chở (TV12).

- Ranh giới các nhóm quãng đường dùng cùng ngưỡng 100 dặm với tập Valid (TV09). Ngưỡng phân nhóm thuộc rule_version (mục 3.3).

## **5.8 Cấp khóa thay thế ổn định**

Quy ước chung cho mọi dimension: khóa 0 là thành viên Missing cho giá trị nguồn NULL hoặc không tra được (TV13). Mã nguồn mang nghĩa unknown (RatecodeID 99, Payment Type 5, LocationID 264) là thành viên thường, có khóa riêng (TV14).

Dimension mã cố định (Vendor, Rate Code, Payment Type, Location) được nạp từ file seed với khóa ghi cứng, không sinh bằng ROW_NUMBER mỗi lần chạy. Ví dụ Payment Type:

| **payment_type_key** | **payment_type_id** | **payment_type_name** |
|----------------------|---------------------|-----------------------|
| 0                    | NULL                | Missing               |
| 1                    | 0                   | Flex Fare             |
| 2                    | 1                   | Credit Card           |
| 3                    | 2                   | Cash                  |
| 4                    | 3                   | No Charge             |
| 5                    | 4                   | Dispute               |
| 6                    | 5                   | Unknown (theo nguồn)  |
| 7                    | 6                   | Voided Trip           |

- Rate Code: khóa 1–6 cho mã 1–6, khóa 7 cho mã 99, khóa 0 cho NULL.

- Vendor: khóa 1, 2, 3, 4 lần lượt cho mã 1, 2, 6, 7; khóa 0 cho NULL hoặc mã lạ.

- Location: khóa bằng LocationID (1–265); khóa 0 cho NULL hoặc mã không có trong Lookup.

- Date dùng khóa dạng YYYYMMDD, Time dùng phút trong ngày cộng 1, Trip Profile sinh một lần đủ 72 tổ hợp.

Mã nguồn 0 (Flex) có khóa 1, không đụng khóa Missing. Khi tên mô tả đổi (Type 1), sửa tên trong seed và giữ nguyên khóa. Nhờ vậy khóa không đổi giữa các lần chạy lại.

# **6 Thiết kế kho dữ liệu**

## **6.1 Lược đồ Star Schema**

Mô hình có một Fact (fact_taxi_trip), bảy dimension và một bảng hình học hỗ trợ. Date, Time và Location đóng hai vai trò (đón, trả). Borough và Service Zone nằm ngay trong Dim Location, không tách bảng, nên mô hình là star schema.



Hình 1: Star Schema của DDS Yellow Taxi. Mỗi dimension nối 1:N tới Fact theo từng vai trò.

Bảng hình học nối 1:0..1 với Dim Location, chỉ phục vụ xử lý bản đồ (xuất TopoJSON cho Power BI), không tham gia truy vấn KPI.

## **6.2 Fact Taxi Trip**

| **Nhóm** | **Cột** |
|----|----|
| Khóa | trip_key (surrogate key); pickup_date_key, dropoff_date_key; pickup_time_key, dropoff_time_key; pickup_location_key, dropoff_location_key; vendor_key; rate_code_key; payment_type_key; trip_profile_key |
| Thời điểm gốc | pickup_ts, dropoff_ts |
| Truy vết | source_file_id, source_row_number, record_hash, source_batch_id, rule_version, dw_created_at, dw_updated_at |
| Vận tải | trip_distance, passenger_count, trip_duration_seconds, trip_speed_mph |
| Tiền | fare_amount, extra_amount, mta_tax, tip_amount, tolls_amount, improvement_surcharge, congestion_surcharge, airport_fee, cbd_congestion_fee, total_amount, known_component_sum, amount_residual, tip_percentage |
| Cột đếm (0/1) | recorded_trip_count (luôn bằng 1), valid_trip_count, revenue_eligible_count, passenger_eligible_count, speed_eligible_count, tip_eligible_count, pickup_eligible_count, dropoff_eligible_count |
| Cờ chất lượng | is_flex_fare, is_cbd_applicable, is_pickup_mappable, is_dropoff_mappable, is_negative_fare, is_negative_total, is_invalid_duration, is_distance_outlier, is_speed_outlier, is_passenger_unknown, is_total_inconsistent, is_fee_component_missing, is_suspected_duplicate, quality_issue_count (định nghĩa ở mục 4.5) |

- Fact có cả timestamp lẫn date_key, time_key: timestamp để tính thời lượng chính xác đến giây và truy vết; khóa dùng để nhóm và lọc theo Dim Date, Dim Time.

- Mỗi cột đếm nhận 1 nếu dòng thuộc tập tương ứng ở mục 4.6, nên SUM ra ngay số chuyến. Spatial Eligible không có cột riêng: dùng pickup_eligible_count trên các dòng có is_pickup_mappable = 1, tương tự cho lượt trả.

- known_component_sum là tổng các khoản thành phần, khoản trống tính bằng 0; amount_residual = total_amount − known_component_sum (TV08). cbd_congestion_fee để NULL với chuyến trước 05/01/2025 (TV17).

- Cờ chất lượng có thể NULL nếu không đánh giá được. Các lỗi chồng lấp nhau nên quality_issue_count là số quy tắc vi phạm, không phải số dòng lỗi (TV16).

## **6.3 Phân loại measure**

| **Loại** | **Measure** | **Cách dùng** |
|----|----|----|
| Additive | Số chuyến, số khách, quãng đường, thời lượng, mọi khoản tiền, known_component_sum, amount_residual | SUM được theo mọi chiều, trên tập dòng đủ điều kiện |
| Non-additive | trip_speed_mph, tip_percentage | Không cộng; lấy trung bình theo từng chuyến hoặc tính từ tổng tử số ÷ tổng mẫu số |

Mô hình không có measure semi-additive vì không ghi số dư hay trạng thái cuối kỳ. Tiền dùng DECIMAL(18,2); dữ liệu gốc vẫn nằm ở Staging.

## **6.4 Truy vết yêu cầu: câu hỏi → dimension → thao tác OLAP**

Bảng dưới nối từng câu hỏi ở mục 2.1 với dimension và thao tác OLAP. Đường drill-down và roll-up dùng các hierarchy ở mục 5.1.

| **BQ** | **Dimension dùng** | **Thao tác OLAP** |
|----|----|----|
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

## **6.5 Công thức KPI**

Mỗi KPI nhân measure với cột đếm 0/1 của tập tương ứng (mục 4.6), nên dòng ngoài tập không làm thay đổi kết quả.

| **KPI** | **Công thức trên Fact** | **Tập dòng** |
|----|----|----|
| Số chuyến ghi nhận | SUM(recorded_trip_count) | Recorded |
| Số chuyến hợp lệ | SUM(valid_trip_count) | Valid |
| Số hành khách | SUM(passenger_count × passenger_eligible_count) | Passenger Eligible |
| Độ phủ số khách | SUM(passenger_eligible_count) ÷ SUM(valid_trip_count) | Valid |
| Doanh thu | SUM(total_amount × revenue_eligible_count) | Revenue Eligible |
| Doanh thu mỗi chuyến | Doanh thu ÷ SUM(revenue_eligible_count) | Revenue Eligible |
| Tổng tiền ghi nhận | SUM(total_amount), gồm số âm | Recorded |
| Quãng đường trung bình | SUM(trip_distance × valid_trip_count) ÷ SUM(valid_trip_count) | Valid |
| Thời lượng trung bình (phút) | SUM(trip_duration_seconds × valid_trip_count) ÷ SUM(valid_trip_count) ÷ 60 | Valid |
| Tốc độ trung bình | SUM(trip_speed_mph × speed_eligible_count) ÷ SUM(speed_eligible_count) | Speed Eligible |
| Tip trung bình (%) | SUM(tip_percentage × tip_eligible_count) ÷ SUM(tip_eligible_count); chỉ số phụ: 100 × SUM(tip_amount × tip_eligible_count) ÷ SUM(fare_amount × tip_eligible_count) | Tip Eligible |
| Tỷ trọng thanh toán | Số chuyến của một hình thức ÷ tổng chuyến, bỏ lọc Payment Type | Recorded |
| Số lượt đón / trả | SUM(pickup_eligible_count) / SUM(dropoff_eligible_count) | Pickup / Drop-off Eligible |
| Top N tuyến | Sắp xếp SUM(valid_trip_count) theo cặp (zone đón, zone trả) giảm dần, hòa thì theo mã zone | Valid |
| Tỷ trọng tuyến | Số chuyến của cặp ÷ tổng chuyến cùng phạm vi | Valid |
| Tỷ lệ không hợp lệ | (Ghi nhận − Hợp lệ) ÷ Ghi nhận | Recorded |
| Độ phủ doanh thu | SUM(revenue_eligible_count) ÷ SUM(recorded_trip_count) | Recorded |

Quy tắc chung: mẫu số bằng 0 trả về NULL. Tỷ lệ của một nhóm luôn tính bằng tổng tử số ÷ tổng mẫu số trên đúng tập dòng, không lấy trung bình của các tỷ lệ đã tổng hợp. Ví dụ doanh thu mỗi chuyến cả năm bằng tổng doanh thu ÷ tổng chuyến, không phải trung bình của 12 tỷ lệ tháng. Tốc độ trung bình và tip trung bình (%) là trung bình theo từng chuyến: mỗi chuyến có một giá trị, rồi lấy trung bình trên tập dòng đủ điều kiện, nên không vi phạm quy tắc trên. Median và percentile phải tính trên dữ liệu chi tiết.

Ví dụ SQL, dùng để đối soát với DAX sau khi dựng dashboard:

-- Doanh thu mỗi chuyến theo tháng

SELECT d.year_month,

SUM(f.total_amount \* f.revenue_eligible_count)

/ NULLIF(SUM(f.revenue_eligible_count), 0) AS revenue_per_trip

FROM fact_taxi_trip f

JOIN dim_date d ON f.pickup_date_key = d.date_key

GROUP BY d.year_month;

-- Tốc độ trung bình theo Rate Code

SELECT r.rate_code_name,

SUM(f.trip_speed_mph \* f.speed_eligible_count)

/ NULLIF(SUM(f.speed_eligible_count), 0) AS avg_speed_mph

FROM fact_taxi_trip f

JOIN dim_rate_code r ON f.rate_code_key = r.rate_code_key

GROUP BY r.rate_code_name;

Trong Power BI, tỷ lệ viết bằng DIVIDE(SUM(...), SUM(...)).

## **6.6 Quy tắc thời lượng, tốc độ, tip**

Ngưỡng của các quy tắc dưới đây nằm ở bảng mục 4.6; mục này giải thích cách tính.

- Thời lượng: D = giờ trả − giờ đón, tính bằng giây. Chỉ dùng khi 0 \< D ≤ 86.400 (TV10).

- Tốc độ: v = 3.600 × quãng đường ÷ D (mph). Chỉ tính khi D ≥ 60 giây và quãng đường ≥ 0,1 dặm, vì chuyến quá ngắn cho tốc độ không ổn định; chuyến có v \> 80 mph bị loại khỏi KPI tốc độ (TV10).

- Tip %: p = 100 × tip_amount ÷ fare_amount. Chỉ tính cho chuyến trả thẻ (payment_type = 1), fare_amount ≥ 3 USD và tip_amount ≥ 0, vì tip tiền mặt không được ghi nhận (TV11).

Nguồn không có múi giờ nên mỗi năm có hai khung chuyển giờ mùa hè có thể làm thời lượng sai. Số chuyến bị ảnh hưởng rất ít, và chuyến có thời lượng âm bị loại bởi quy tắc thời lượng.

## **6.7 Tuyến đường phổ biến**

Tuyến là cặp có hướng (zone đón, zone trả), không phải đường đi GPS, nên không tạo Dim Route riêng mà dùng hai vai trò của Dim Location. Cặp có cùng zone đón và trả (chuyến nội zone) được tính như một tuyến. Zone 264 và 265 được báo cáo riêng.

## **6.8 So sánh MoM và YoY**

MoM = (K<sub>m</sub> − K<sub>m−1</sub>) ÷ K<sub>m−1</sub> × 100%; YoY = (K<sub>m</sub> − K<sub>m−12</sub>) ÷ K<sub>m−12</sub> × 100%

Trong đó K<sub>m</sub> là giá trị KPI của tháng m. Dữ liệu bắt đầu từ 01/2024 nên MoM không có cho 01/2024 và YoY chỉ có từ 01/2025 (12 tháng). Kỳ trước không có hoặc bằng 0 thì trả N/A.

Số ngày mỗi tháng khác nhau (tháng 2/2024 có 29 ngày, tháng 2/2025 có 28 ngày). Dashboard hiển thị thêm doanh thu và số chuyến trung bình mỗi ngày.

Phí CBD áp dụng từ 05/01/2025 theo từ điển dữ liệu Yellow Taxi của TLC, nên so sánh YoY của tiền mỗi chuyến phải tách riêng khoản này (TV17). Tỷ lệ Flex năm 2025 cao hơn năm 2024, nên so sánh YoY về số khách và phụ phí phải hiển thị kèm độ phủ số khách và độ phủ doanh thu của từng kỳ (TV18).

## **6.9 Phân rã biến động doanh thu**

Gọi N<sub>i</sub> là số chuyến đủ điều kiện doanh thu và A<sub>i</sub> là doanh thu mỗi chuyến của kỳ i. Doanh thu R<sub>i</sub> = N<sub>i</sub> × A<sub>i</sub>.

**Bước 1: thay đổi do số chuyến hay do tiền mỗi chuyến?**

ΔR = R<sub>1</sub> − R<sub>0</sub> = E<sub>volume</sub> + E<sub>amount</sub>

- E<sub>volume</sub> = (N<sub>1</sub> − N<sub>0</sub>) × A<sub>0</sub>: phần do thay đổi số chuyến.

- E<sub>amount</sub> = N<sub>1</sub> × (A<sub>1</sub> − A<sub>0</sub>): phần do thay đổi tiền mỗi chuyến.

Khi số chuyến gần như không đổi (BQ10), gần như toàn bộ ΔR nằm ở E<sub>amount</sub>.

**Bước 2: vì sao tiền mỗi chuyến thay đổi?** Có hai cách, đều cộng ra đúng ΔA:

- Theo thành phần: A bằng tổng các khoản trung bình mỗi chuyến (cước, extra, thuế MTA, tip, phí cầu đường, phụ phí, phí CBD và residual). Do đó ΔA bằng tổng thay đổi của từng khoản. Mọi khoản chia cho cùng số chuyến đủ điều kiện và được báo cáo kèm độ phủ.

- Theo cơ cấu Rate Code: gọi w<sub>k,j</sub> là tỷ trọng chuyến của mã j trong kỳ k và a<sub>k,j</sub> là doanh thu mỗi chuyến của mã đó, khi đó A<sub>k</sub> = Σ<sub>j</sub> w<sub>k,j</sub> × a<sub>k,j</sub> và:

ΔA = Σ<sub>j</sub> (w<sub>1,j</sub> − w<sub>0,j</sub>) × a<sub>0,j</sub> + Σ<sub>j</sub> w<sub>1,j</sub> × (a<sub>1,j</sub> − a<sub>0,j</sub>)

Số hạng đầu là hiệu ứng cơ cấu (mix), ví dụ có nhiều chuyến sân bay hơn. Số hạng sau là hiệu ứng giá, tức mỗi loại chuyến đắt hơn.

Residual là phần total_amount không giải thích được bằng các khoản đã biết. Vì 32,09% số dòng có phần lệch này (mục 3.2), mỗi kết quả phân rã phải ghi kèm tỷ trọng của residual trong ΔA của kỳ đó (TV08); residual càng lớn thì phần giải thích theo thành phần càng yếu. Kết quả phân rã chỉ cho biết khoản nào đóng góp vào thay đổi, chưa chứng minh nguyên nhân.

# **7 Kiến trúc kho dữ liệu**

Kho dữ liệu theo kiến trúc ba tầng Source → Staging → DDS như đề bài yêu cầu; dashboard đọc từ DDS.

| **Tầng** | **Nội dung** | **Vai trò trong thiết kế** |
|----|----|----|
| Source | 24 file Parquet chuyến đi (01/2024–12/2025), Taxi Zones Lookup (CSV), Taxi Zones Boundary (Shapefile) | Dữ liệu gốc của TLC, không sửa |
| Staging | Bản sao nguyên dạng của từng file nguồn, thêm cột truy vết (file, số thứ tự dòng, đợt nạp, thời điểm nạp) | Giữ toàn bộ dữ liệu gốc để đối soát (mục 3.3); nơi khử trùng và tính cờ chất lượng |
| DDS | fact_taxi_trip, 7 dimension và bảng hình học (chương 4–6) | Star schema phục vụ OLAP và dashboard |
| Trình bày | Power BI: semantic model, DAX, dashboard | Trả lời các câu hỏi BQ01–BQ14 |

Công cụ dự kiến: DuckDB làm kho dữ liệu, Mage điều phối pipeline, dbt biến đổi từ Staging sang DDS, GeoPandas xử lý shapefile và Power BI làm dashboard (mục 1.4). Thiết kế chi tiết của pipeline ETL (Full Load và Incremental Load theo từng file tháng, metadata và nhật ký kiểm toán), bộ kiểm thử dữ liệu và giao diện dashboard được trình bày trong báo cáo giai đoạn ETL và dashboard.
