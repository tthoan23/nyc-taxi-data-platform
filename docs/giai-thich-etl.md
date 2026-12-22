# Giải thích pipeline ETL (Yellow Taxi NYC 2024–2025)

Tài liệu ôn trả lời vấn đáp trước giảng viên cho pipeline `nyc_taxi_etl_pipeline`:
```
init_duckdb → get_lset_cet → taxi_parquet, taxi_zone_csv, taxi_zone_shape → duckdbloader
→ clean_stage → dbt_seed → dim_date → dim_time → dim_trip_profile → dim_location
→ dim_location_geometry → fact_taxi_trip → cube_taxi_trip → export_parquet → ket_thuc_batch
```

---

## Phần 1. Đường đi của một chuyến taxi thật qua từng block

Chuyến mẫu lấy trực tiếp từ `warehouse/taxi_t3.duckdb`: dòng số **442.833** trong file `yellow_tripdata_2024-01.parquet` (đón sáng thứ Bảy 06/01/2024 tại Manhattan, trả bằng thẻ tín dụng).

1. **`init_duckdb`** (`taxi_etl/custom/init_duckdb.py`): Chạy `sql/00_schemas.sql` đảm bảo có đủ 5 schema (`stage`, `dds`, `etl`, `audit`, `olap`), đóng mọi batch `RUNNING` còn sót thành `FAILED`, rồi mở batch mới `batch_id = 'LOAD_20261205_032132'` ở trạng thái `RUNNING` trong `audit.etl_batch`.
2. **`get_lset_cet`** (`taxi_etl/custom/get_lset_cet.py`): Đọc `etl.metadata` thấy `taxi_parquet` đang có `lset = 1990-01-01 00:00:00` và danh sách SHA-256 gần nhất từ `audit.source_manifest` (lúc đầu rỗng `{}`), rồi trả về DataFrame để 3 block sau chạy song song không cần mở DuckDB.
3. **Ba block đọc nguồn chạy song song (không mở DuckDB):**
   - **`taxi_parquet`**: Quét `data/raw/yellow_tripdata_*.parquet`, thấy `2024-01` có `month_end = 2024-01-31 23:59:59 > lset`, tính SHA-256 = `c4d59da7bbc8...`, gán `source_file_id = 202401` (lấy tối đa 2 file/lần: `2024-01` và `2024-02`). Chỉ lập danh sách file, **chưa đọc dữ liệu chuyến đi**.
   - **`taxi_zone_csv`**: Đọc `taxi_zone_lookup.csv` với `keep_default_na=False` (265 dòng), giữ đúng dòng `233 → Manhattan / UN/Turtle Bay South`, `68 → Manhattan / East Chelsea`, và giữ nguyên chuỗi `"N/A"` ở zone `264`, `265`.
   - **`taxi_zone_shape`**: Đọc `taxi_zones.zip` bằng GeoPandas (263 dòng), chuẩn hóa hình hợp lệ và đổi sang EPSG:4326; với `LocationID = 233` ra `centroid_lat = 40.7499`, `centroid_lon = -73.9704`.
4. **`duckdbloader`** (`taxi_etl/data_exporters/duckdbloader.py`): Cập nhật `cet = 2024-02-29 23:59:59` trong `etl.metadata` (chưa đổi `lset`), ghi `stage.taxi_zone` (265 dòng) và `stage.taxi_zone_shape` (263 dòng). Mở transaction cho `yellow_tripdata_2024-01.parquet`: xóa dòng cũ có `source_file_id = 202401`, rồi đọc thẳng Parquet vào `stage.yellow_trip` (2.964.624 dòng), thêm cột `cbd_congestion_fee = NULL` vì file 2024 chưa có cột này (TV17). Dòng 442.833 lúc này có: `VendorID=2`, `tpep_pickup_datetime=2024-01-06 10:01:50`, `tpep_dropoff_datetime=2024-01-06 10:18:03`, `PULocationID=233`, `DOLocationID=68`, `RatecodeID=1`, `payment_type=1`, `passenger_count=1`, `trip_distance=2.93`, `store_and_fwd_flag='N'`, `fare_amount=17.0`, `mta_tax=0.5`, `tip_amount=5.25`, `improvement_surcharge=1.0`, `congestion_surcharge=2.5`, `Airport_fee=0.0`, `cbd_congestion_fee=NULL`, `total_amount=26.25`. Cuối transaction ghi vào `audit.source_manifest` và `audit.etl_step_log`.
5. **`clean_stage`** (`taxi_etl/transformers/clean_stage.py`): Chỉ lấy các file của batch hiện tại (`202401`, `202402`) đi qua 3 câu SQL để tạo `stage.clean_trip`:
   - *Bước 1 (Khử trùng)*: Sinh `trip_key = md5('202401:442833') = a9f48cd04b6a8a251daf90a7f370d8ad` và `record_hash = 000460a8e3f8ed3c8638411cbb8931f4`. Dòng này không trùng toàn bộ (TV01) và không trùng 7 cột (`is_suspected_duplicate = 0`, TV02).
   - *Bước 2 (Chuẩn hóa)*: Giờ đón nằm trong 2024–2025 (đạt TV03); ép các cột tiền sang `DECIMAL(18,2)`; tính `trip_duration_seconds = 973` giây, `trip_speed_mph = 10.84`, `tip_percentage = 30.88`, `known_component_sum = 26.25`, `amount_residual = 0.00`.
   - *Bước 3 (Quy tắc nghiệp vụ)*: Không vi phạm lỗi nào nên `quality_issue_count = 0`; thỏa mọi tập nên cả 8 cột đếm (`recorded`, `valid`, `revenue`, `passenger`, `speed`, `tip`, `pickup`, `dropoff`) đều bằng `1`; xếp Trip Profile thành `('Solo', 'Medium', 'N')`.
6. **`dbt_seed` và 5 block dbt dimension**:
   - `dbt_seed` nạp `dim_vendor` (5 dòng: mã `2` → `vendor_key = 2`, VTS), `dim_rate_code` (8 dòng: mã `1` → `rate_code_key = 1`, Standard Rate), `dim_payment_type` (8 dòng: mã `1` → `payment_type_key = 2`, Credit Card — vì mã `0` Flex lấy khóa `1`).
   - `dim_date` (733 dòng: `2024-01-06` → `date_key = 20240106`), `dim_time` (1.441 dòng: `10:01` → `time_key = 602`, `10:18` → `time_key = 619`), `dim_trip_profile` (73 dòng: `('Solo','Medium','N')` → `trip_profile_key = 4`), `dim_location` (266 dòng: `233`, `68`), `dim_location_geometry` (263 dòng: centroid và WKT EPSG:4326 cho zone `233`).
7. **`fact_taxi_trip`** (`taxi_dbt/models/dds/fact_taxi_trip.sql`): `LEFT JOIN` dòng này trong `stage.clean_trip` với 7 dimension (thiếu thì rơi về khóa `0` Missing), cho ra 1 dòng 59 cột trong `dds.fact_taxi_trip` với đầy đủ 10 khóa ngoại (`pickup_date_key=20240106`, `pickup_time_key=602`, `pickup_location_key=233`, `dropoff_location_key=68`, `vendor_key=2`, `rate_code_key=1`, `payment_type_key=2`, `trip_profile_key=4`, ...), nạp theo chế độ `delete+insert` theo `source_file_id`.
8. **`cube_taxi_trip`** (`taxi_dbt/models/olap/cube_taxi_trip.sql`): Cộng dồn dòng này (cùng 89,89 triệu dòng khác) vào bảng `olap.cube_taxi_trip` (34.387 dòng) theo `ROLLUP (năm, quý, tháng)` × `CUBE (borough, vendor, payment, rate_code)` — ví dụ đóng góp `+1` chuyến và `+26,25 USD` doanh thu vào ô `(Month, 2024, Q1, 1, Manhattan, VTS, Credit Card, Standard Rate)` và các dòng tổng `ALL` tương ứng.
9. **`export_parquet`** (`taxi_etl/data_exporters/export_parquet.py`): Xuất `olap.cube_taxi_trip` (2,2 MB) 8 bảng dimension trong `dds` và 5 bảng tổng hợp nhỏ `pbi_*` (trong đó `pbi_daily` theo ngày × giờ × borough × Vendor cho BQ01, BQ02) ra 14 file Parquet nén ZSTD tại `data/export_parquet/` để Power BI đọc trực tiếp.
10. **`ket_thuc_batch`** (`taxi_etl/custom/ket_thuc_batch.py`): Chạy toàn bộ **57 `dbt test`** (duy nhất khóa, khóa ngoại tồn tại, 8 cột đếm 0/1, đối soát `fact == stage − TV01 − TV03`, và đối soát dòng tổng `olap.cube_taxi_trip == dds.fact_taxi_trip`), ghi 57 dòng `pass` vào `audit.test_log`, chuyển batch sang `SUCCESS` và cuối cùng mới gán `LSET = CET = 2024-02-29 23:59:59`. Vì `cube_taxi_trip` và `export_parquet` đặt trước `ket_thuc_batch`, lỗi ở hai bước này cũng không làm nhích `LSET`.

---

## Phần 2. Hỏi – đáp nhanh theo 3 pha ETL

### EXTRACT

- **Có những nguồn nào và kết nối ra sao?** Có 3 nguồn file cục bộ tải từ NYC TLC đặt trong `data/raw/`: 24 file chuyến đi Parquet (`yellow_tripdata_YYYY-MM.parquet`), 1 file bảng tra vùng CSV (`taxi_zone_lookup.csv`) và 1 file bản đồ Shapefile nén (`taxi_zones.zip`). Block `taxi_parquet` chỉ lập danh sách đường dẫn file để `duckdbloader` dùng `read_parquet()` đọc thẳng vào DuckDB, còn `taxi_zone_csv` dùng `pandas.read_csv` và `taxi_zone_shape` dùng `geopandas.read_file`.
- **Full load, incremental, batch hay streaming?** Pipeline chạy theo **batch incremental** theo từng file tháng đối với dữ liệu chuyến đi (tối đa 2 file/lần chạy ở `taxi_parquet` để vừa giới hạn 2 GB RAM của DuckDB, kèm trigger chạy định kỳ `@monthly` trong `triggers.yaml`), còn hai bảng danh mục nhỏ (`taxi_zone`, `taxi_zone_shape`) nạp thay thế toàn bộ mỗi lần chạy ở `duckdbloader`. Dự án **không làm streaming** vì TLC chỉ công bố dữ liệu theo đợt file từng tháng, không có luồng sự kiện thời gian thực.
- **Làm sao lấy đúng, đủ, đúng thời điểm (không trùng dữ liệu cũ và bắt được file đăng lại)?** Block `get_lset_cet` đọc mốc `LSET` và bảng SHA-256 của lần nạp `SUCCESS` gần nhất, rồi `taxi_parquet` chỉ lấy file có cuối tháng nằm trong `(LSET, CET]` cộng thêm file tháng cũ bị TLC đăng lại (đổi SHA-256). Nếu nạp lại cùng một tháng, `duckdbloader` xóa dòng cũ theo `source_file_id` rồi mới chèn trong một transaction nên không sinh trùng.
- **Làm sao không ảnh hưởng hệ thống nguồn?** Dự án **không kết nối trực tiếp vào hệ thống OLTP vận hành** của TLC mà chỉ đọc các file tĩnh đã công bố sẵn trong `data/raw/`. Ngoài ra `taxi_parquet` không đọc toàn bộ dữ liệu chuyến đi vào pandas mà để `duckdbloader` đọc luồng từ Parquet với giới hạn `2GB` RAM và `2` luồng.
- **Ghi lại thời gian trích xuất, số dòng, trạng thái ở đâu?** Trạng thái và thời gian bắt đầu/kết thúc từng batch nằm ở `audit.etl_batch` (mở ở `init_duckdb`, đóng ở `ket_thuc_batch`); số dòng đọc/nạp, trạng thái và thời gian chạy từng file nằm ở `audit.etl_step_log`; checksum SHA-256 và danh sách cột nguồn nằm ở `audit.source_manifest` (cả hai do `duckdbloader` ghi).

### TRANSFORM

- **Xử lý dữ liệu thiếu, sai định dạng, trùng hoặc không hợp lệ ra sao?** Block `clean_stage` lọc bỏ dòng ngoài kỳ 2024–2025 (TV03) và bản trùng toàn bộ 20 cột (TV01, ghi phần bị loại vào `audit.duplicate_log`), còn dòng trùng 7 cột (TV02) hoặc có lỗi tiền/quãng đường/thời lượng/số khách đều **giữ lại và gắn 9 cờ lỗi riêng** (TV04, TV16) thay vì xóa mất. Giá trị thiếu (`NULL`) không bị điền bừa mà khi sang `fact_taxi_trip` sẽ nối về khóa `0` (`Missing`, TV13).
- **Chuẩn hóa ngày tháng, mã định danh, đơn vị thế nào?** `clean_stage` giữ giờ địa phương New York như nguồn, tính thời lượng sang giây (`date_diff`), tốc độ sang `mph` (`3600 × d / D` khi `60 ≤ D ≤ 86.400` và `d ≥ 0,1`), tip % trên cước, và ép toàn bộ cột tiền sang `DECIMAL(18,2)`. Mã định danh chuyến `trip_key` sinh bằng `md5(source_file_id || ':' || source_row_number)`, còn `taxi_zone_shape` chuyển hình học từ hệ feet `EPSG:2263` sang kinh/vĩ độ `EPSG:4326`.
- **Thống nhất kiểu dữ liệu giữa các nguồn ra sao?** File 2024 có 19 cột (thiếu `cbd_congestion_fee`), còn file 2025 có 20 cột; `duckdbloader` kiểm tra schema từng file và chèn `CAST(NULL AS DOUBLE)` cho file 2024 để cả 24 tháng vào chung `stage.yellow_trip` (TV17). Với CSV zone, `taxi_zone_csv` tắt `keep_default_na` để chuỗi `"N/A"` không bị pandas đổi nhầm thành `NULL` (báo cáo 5.4).
- **Tích hợp nhiều nguồn ở đâu?** Dữ liệu chuyến đi (`stage.clean_trip`), danh mục vùng (`dim_location` từ CSV), hình học bản đồ (`dim_location_geometry` từ Shapefile) và 3 bảng mã chuẩn hóa (`dim_vendor`, `dim_rate_code`, `dim_payment_type` từ seed) được tích hợp vào Star Schema ở `fact_taxi_trip` bằng `LEFT JOIN` theo mã nghiệp vụ (`LocationID`, `VendorID`, `RatecodeID`, `payment_type`).
- **Quy tắc nghiệp vụ (KPI, phân nhóm, doanh thu) đặt ở đâu?** Toàn bộ quy tắc tập dòng (8 cột đếm 0/1: `recorded`, `valid`, `revenue`, `passenger`, `speed`, `tip`, `pickup`, `dropoff`), tổng thành phần + phần lệch (`known_component_sum`, `amount_residual`, TV08), và 3 nhóm Trip Profile (`passenger_group`, `distance_band`, `store_and_fwd_group`) được tính tập trung tại bước 3 của `clean_stage`. Tầng truy vấn `sql/cau_hoi_nghiep_vu.sql` chỉ việc nhân measure với cột đếm 0/1 tương ứng rồi cộng/chia.
- **Kiểm tra chất lượng sau biến đổi làm ở đâu?** Block `ket_thuc_batch` chạy **57 `dbt test`** (duy nhất khóa chính, khóa ngoại tồn tại, 8 cột đếm chỉ nhận `0/1`, đối soát `fact_reconciliation.sql` và `olap_cube_reconciliation.sql`) rồi lưu toàn bộ kết quả vào `audit.test_log`.

### LOAD

- **Nạp vào hệ thống đích nào?** Nạp vào kho dữ liệu phân tích **DuckDB** lưu tại `warehouse/taxi_t3.duckdb` (schema `stage`, `dds`, `olap`), sau đó `export_parquet` xuất `olap.cube_taxi_trip`, 8 bảng dimension và 5 bảng tổng hợp nhỏ ra `data/export_parquet/` cho Power BI.
- **Insert, update hay upsert cho từng bảng?**
  - `stage.yellow_trip` (`duckdbloader`) và `dds.fact_taxi_trip` (`fact_taxi_trip`): **xóa theo `source_file_id` rồi chèn (`delete+insert`)** để nạp tăng dần và nạp lại không trùng.
  - `stage.taxi_zone`, `stage.taxi_zone_shape`, `stage.clean_trip`, `dim_date`, `dim_time`, `dim_trip_profile`, 3 bảng seed và `olap.cube_taxi_trip`: **ghi đè toàn bộ (`CREATE OR REPLACE TABLE` / `dbt seed`)** vì bảng nhỏ (tổng 3 dim tĩnh chỉ 2.247 dòng, cube 34.387 dòng) hoặc chỉ giữ dữ liệu của batch hiện tại.
  - `dim_location` và `dim_location_geometry`: **upsert SCD Type 1** (`incremental` theo `unique_key='location_key'`), tên/hình đổi thì ghi đè còn khóa giữ nguyên. Dự án **không làm SCD Type 2** vì dữ liệu TLC không có lịch sử thay đổi thuộc tính vùng hay nhà cung cấp.
- **Đảm bảo toàn vẹn dữ liệu thế nào?** `fact_taxi_trip` dùng `LEFT JOIN` kèm `COALESCE(..., 0)` để không có khóa ngoại nào bị `NULL` hay trỏ ra ngoài dimension, rồi `ket_thuc_batch` xác nhận lại bằng 57 `dbt test` (khóa duy nhất, `relationships`, `accepted_values`, `fact_reconciliation`, `olap_cube_reconciliation`) trước khi chấp nhận batch.
- **Vì sao nạp dimension trước, fact sau?** Vì `fact_taxi_trip` phải tra 10 khóa ngoại từ 7 bảng dimension; nếu chạy fact trước thì thiếu bảng hoặc thiếu thành viên dimension mới để tra khóa, đồng thời mọi block có ghi DuckDB phải chạy nối tiếp nhau (`dbt_seed → dim_* → fact_taxi_trip`) vì DuckDB chỉ cho một tiến trình ghi tại một thời điểm.
- **Rollback và checkpoint nằm ở đâu?**
  - *Rollback*: `duckdbloader` bọc từng file trong `BEGIN TRANSACTION ... COMMIT` và gọi `ROLLBACK` nếu lỗi; `fact_taxi_trip` dùng `delete+insert` trong transaction của dbt nên nếu lỗi bảng fact vẫn giữ nguyên trạng thái trước đó.
  - *Checkpoint*: Mốc `LSET` trong `etl.metadata` chỉ được `ket_thuc_batch` cập nhật `LSET = CET` sau khi toàn bộ 57 `dbt test` đạt; nếu hỏng ở bất kỳ block nào trước đó, `LSET` đứng yên, lần chạy sau `init_duckdb` chuyển batch cũ sang `FAILED` và tự nạp lại đúng các file của đợt bị lỗi mà không trùng dòng.
