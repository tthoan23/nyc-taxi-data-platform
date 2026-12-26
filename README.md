# Dự án BI Yellow Taxi NYC (2024–2025)

Đồ án môn Business Intelligence xây dựng kho dữ liệu phân tích cho toàn bộ **24 tháng dữ liệu Yellow Taxi NYC (01/2024–12/2025)** theo kiến trúc **Source → Staging → DDS → OLAP → Power BI**, ưu tiên gọn nhẹ, dễ hiểu và đối soát được từng dòng.

- **Công cụ**: DuckDB (`warehouse/taxi_t3.duckdb`), Mage AI (`taxi-mage-t3`), dbt Core (`taxi_dbt`), GeoPandas, Power BI Desktop.
- **Tài nguyên**: Docker giới hạn ~4 GB RAM; DuckDB đặt `memory_limit = 2GB`, `threads = 2`, `temp_directory = /home/src/tmp`.

---

## 1. Luồng Pipeline (`nyc_taxi_etl_pipeline`)

```
init_duckdb → get_lset_cet → [taxi_parquet, taxi_zone_csv, taxi_zone_shape] → duckdbloader
→ clean_stage → dbt_seed → dim_date → dim_time → dim_trip_profile → dim_location
→ dim_location_geometry → fact_taxi_trip → cube_taxi_trip → export_parquet → ket_thuc_batch
```

- **Song song vs nối tiếp**: 3 block đọc nguồn chạy song song vì không mở DuckDB; mọi block ghi DuckDB chạy nối tiếp để tránh đụng khóa ghi.
- **Incremental bằng `LSET` / `CET`**: mỗi lần chạy nạp tối đa **2 file tháng** (mặc định `MAX_FILES_PER_RUN=2`), tự bắt file tháng cũ bị TLC đăng lại hoặc đến muộn qua **SHA-256** (`audit.source_manifest`), xóa theo `source_file_id` rồi chèn lại trong transaction.
- **Checkpoint an toàn**: chỉ `ket_thuc_batch` được chuyển batch sang `SUCCESS` và đẩy `LSET = CET` sau khi toàn bộ **57 `dbt test`** đạt.
- **Lịch tự động**: trigger `monthly_nyc_taxi_etl` (`@monthly`, `skip_if_previous_running: true`).

---

## 2. Năm Schema trong DuckDB

| Schema | Vai trò | Các bảng chính |
|---|---|---|
| `stage` | Dữ liệu thô & sạch của batch hiện tại | `yellow_trip`, `taxi_zone`, `taxi_zone_shape`, `clean_trip` |
| `dds` | Star Schema cho phân tích | `fact_taxi_trip` (59 cột), 7 dimension (`dim_date`, `dim_time`, `dim_location`, `dim_vendor`, `dim_rate_code`, `dim_payment_type`, `dim_trip_profile`), `dim_location_geometry` |
| `olap` | Bảng tổng hợp đa chiều | `cube_taxi_trip` (`ROLLUP` năm/quý/tháng × `CUBE` borough/vendor/payment/rate_code; chỉ lưu tử số & mẫu số) |
| `etl` | Checkpoint nạp tăng dần | `metadata (source_name, lset, cet)` |
| `audit` | Nhật ký kiểm toán & truy vết | `etl_batch`, `etl_step_log`, `source_manifest` (append-only, có `source_file_id`), `test_log`, `duplicate_log` |

---

## 3. Cây thư mục và Tài liệu

```
├── docker/                     # Dockerfile (Mage + DuckDB + dbt + GeoPandas)
├── docker-compose.yml          # Container taxi-mage-t3, cổng 6791
├── data/
│   ├── raw/                    # 24 file Parquet TLC + taxi_zone_lookup.csv + taxi_zones.zip
│   └── export_parquet/         # 15 file Parquet nén ZSTD (~6,9 MB) cho Power BI
├── sql/
│   ├── 00_schemas.sql          # Khởi tạo 5 schema, etl.metadata và 5 bảng audit
│   ├── clean_stage.sql         # 3 bước SQL: khử trùng TV01/TV02, chuẩn hóa TV03, cờ + 8 cột đếm
│   └── cau_hoi_nghiep_vu.sql   # 14 truy vấn BQ01–BQ14 trên schema dds
├── scripts/
│   └── test_clean_stage.py     # Unit test 6 chuyến mẫu A–F chạy qua sql/clean_stage.sql
├── taxi_etl/                   # Project Mage (custom, data_loaders, transformers, data_exporters, pipelines)
├── taxi_dbt/                   # Project dbt (models/dds, models/olap, seeds, tests)
└── docs/
    ├── bao-cao.md              # Báo cáo thiết kế DDS (Chương 1–7, mã TV01–TV18, BQ01–BQ14)
    ├── bao-cao-etl-olap.md     # Báo cáo giai đoạn ETL, kiểm thử, OLAP và kết quả 24 tháng (Chương 8–10)
    ├── quyet-dinh.md           # Phân tích và chốt 3 quyết định LSET/CET (A, B, C)
    ├── gop-y-cai-tien-thiet-ke.md # Đánh giá 3 cấp độ cải tiến ETL & hướng mở rộng production
    ├── tra-loi-nghiep-vu.md    # Trả lời 14 câu BQ01–BQ14 trên kho 24 tháng và đối chiếu số liệu
    ├── giai-thich-etl.md       # Tài liệu ôn vấn đáp (đường đi 1 chuyến thật + hỏi đáp EXTRACT/TRANSFORM/LOAD)
    └── huong-dan-powerbi.md    # Hướng dẫn dựng Dashboard Power BI (15 file Parquet, quan hệ, DAX, bản 7 trang và bản 5 trang)
```

---

## 4. Hướng dẫn chạy

> **Chỉ xem dashboard?** Không cần Docker hay dữ liệu thô. Giải nén `powerbi/nyc_taxi_5_trang.zip` (kèm sẵn 15 file dữ liệu 24 tháng) vào `C:\nyc-taxi`, mở `nyc_taxi_5_trang.pbip` bằng Power BI Desktop rồi bấm **Refresh**. Để thư mục khác thì sửa tham số `DataFolder`.

Các lệnh dưới đây chạy tại thư mục gốc của repo, cần có Docker Desktop.

### Bước 1. Tải dữ liệu vào `data/raw/`

Dữ liệu không nằm trong Git vì nặng khoảng 1,5 GB. Tải từ [trang TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) và giữ nguyên tên file:

| File | Link |
|---|---|
| 24 file `yellow_tripdata_YYYY-MM.parquet` (2024-01 đến 2025-12) | `https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_YYYY-MM.parquet` |
| `taxi_zone_lookup.csv` | <https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv> |
| `taxi_zones.zip` (không giải nén) | <https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip> |

Muốn chạy thử thì chỉ cần 2 file tháng 01 và 02/2024 cùng hai file vùng.

### Bước 2. Build image

```bash
docker compose build
```

### Bước 3. Tạo lại symlink (chỉ cần trên Windows)

`taxi_etl/dbt/taxi_dbt` là symlink trỏ tới `taxi_dbt/`. Git trên Windows thường biến nó thành file text, khiến các block dbt không tìm thấy project. Chạy lệnh này trước khi khởi động:

```bash
docker compose run --rm mage ln -sfn ../../taxi_dbt taxi_etl/dbt/taxi_dbt
```

Sau đó Git trên Windows sẽ báo file này thay đổi, và `git add .` hoặc `git diff` có thể lỗi `cannot hash`. Đừng commit file này; khi cần commit thì `git add` từng file, hoặc chạy `git checkout -- taxi_etl/dbt/taxi_dbt` để trả về như cũ.

### Bước 4. Khởi động và mở Mage

```bash
docker compose up -d
```

Mở **`http://127.0.0.1:6791`** *(dùng `127.0.0.1` thay vì `localhost` để frontend Mage v0.9.81 gọi đúng API cổng 6791; tài khoản mặc định `admin@admin.com` / `admin`)*.

Kiểm tra nhanh quy tắc làm sạch bằng 6 chuyến mẫu, phải ra `ALL 6 SAMPLE TRIPS (A-F) PASSED!`:

```bash
docker exec taxi-mage-t3 python3 /home/src/scripts/test_clean_stage.py
```

### Bước 5. Chạy pipeline

Trên giao diện, mở trigger `monthly_nyc_taxi_etl` và bấm **Run@once**, hoặc dùng lệnh:

```bash
docker exec taxi-mage-t3 mage run taxi_etl nyc_taxi_etl_pipeline
```

- Mỗi lần chạy nạp **2 tháng cũ nhất chưa có** trong kho, nên cần **12 lần** cho đủ 24 tháng.
- Trigger hằng tháng đang bật nên có thể tự chạy khi khởi động. **Không chạy hai lần cùng lúc**, vì DuckDB chỉ cho một tiến trình ghi.
- Nếu lỗi, `LSET` giữ nguyên; sửa lỗi rồi chạy lại, dữ liệu không bị trùng.

### Bước 6. Kiểm tra kết quả

```bash
docker exec taxi-mage-t3 python3 -c "import duckdb; c=duckdb.connect('/home/src/warehouse/taxi_t3.duckdb', read_only=True); print(c.sql('select batch_id, status from audit.etl_batch order by batch_seq')); print(c.sql('select source_file_id, count(*) as so_dong from dds.fact_taxi_trip group by 1 order by 1'))"
```

Sau lần chạy đầu, batch phải là `SUCCESS`, tháng `202401` có **2.964.609** dòng và `202402` có **3.007.523** dòng.

### Bước 7. Đưa dữ liệu vừa nạp lên Power BI

Pipeline xuất 15 file vào `data/export_parquet/`. Chép chúng vào thư mục `DataFolder` của Power BI rồi bấm **Refresh**. Chỉ nên làm khi đã nạp đủ 24 tháng, vì các file này chỉ chứa những tháng đã nạp. Chi tiết: [docs/huong-dan-powerbi.md](docs/huong-dan-powerbi.md).

---

## 5. Kết quả kiểm chứng trên kho 24 tháng

| Hạng mục | Kết quả thực tế |
|---|---|
| Đối soát số dòng (`Parquet → Stage → Fact`) | `89.892.322 − 5 (TV01) − 59 (TV03) = 89.892.258` dòng (khớp 100%) |
| 7 Dimension + Hình học | `733` (`dim_date`) · `1.441` (`dim_time`) · `266` (`dim_location`) · `5` (`dim_vendor`) · `8` (`dim_rate_code`) · `8` (`dim_payment_type`) · `73` (`dim_trip_profile`) · `263` (`dim_location_geometry`) |
| Doanh thu 24 tháng (Revenue Eligible) | **2.449.337.778,14 USD** (2024: 1,145 tỷ · 2025: 1,304 tỷ · TB **28,8545 USD/chuyến**) |
| Tầng OLAP (`olap.cube_taxi_trip`) | **34.387** dòng (`2,2 MB`), dòng tổng khớp 100% `dds.fact_taxi_trip` |
| Kiểm thử tự động (`dbt test`) | **57/57 PASS** (khóa chính, khóa ngoại, 8 cột đếm 0/1, `fact_reconciliation`, `olap_cube_reconciliation`) |
| Xuất Parquet cho Power BI | **15 file** trong `data/export_parquet/` (~6,9 MB), phủ đủ BQ01–BQ14 |
