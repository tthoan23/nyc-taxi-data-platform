# NYC Yellow Taxi Data Platform (2024–2025)

Hệ thống kho dữ liệu (Data Warehouse) và phân tích chuyến đi **NYC Yellow Taxi** giai đoạn **01/2024 – 12/2025** (~89,89 triệu bản ghi từ 24 tệp Parquet), được xây dựng theo kiến trúc **DuckDB + dbt + Mage.ai** và đóng gói đồng bộ bằng **Docker**.


## 1. Kiến trúc hệ thống & Cấu trúc thư mục

Dự án áp dụng mô hình xử lý tăng dần (**Incremental ELT**) kết hợp kiểm soát mốc thời gian (`lset` / `cet`) và tối ưu bộ nhớ (`memory\_limit = 3GB`) để vận hành ổn định trên các máy tính cấu hình 8 GB RAM:

```
nyc-taxi-data-platform/  
├── data/  
│   ├── landing/              \# Chứa dữ liệu thô: yellow\_tripdata\_YYYY-MM.parquet, taxi\_zone\_lookup.csv (không đẩy lên Git)  
│   ├── duckdb/               \# Chứa CSDL warehouse.duckdb gồm các schema: stage, dds, etl, control, olap (không đẩy lên Git)  
│   └── export\_parquet/       \# Chứa các bảng OLAP xuất ra Parquet phục vụ Power BI (không đẩy lên Git)  
├── docker/  
│   └── Dockerfile            \# Đóng gói môi trường Python 3.11, DuckDB, dbt-duckdb và Mage.ai  
├── mage\_taxi/                \# Dự án điều phối Mage.ai (USER\_CODE\_PATH)  
│   ├── custom/               \# Các khối khởi tạo warehouse (init\_duckdb) và gọi dbt (run\_dbt\_dds)  
│   ├── data\_loaders/         \# Các khối đọc metadata (get\_lset\_cet) và quét nguồn dữ liệu mới (taxi\_zone\_csv, taxi\_parquet)  
│   ├── data\_exporters/       \# Khối nạp dữ liệu thô vào stage và cập nhật lset/cet (duckdbloader)  
│   ├── transformers/         \# Khối khử trùng 7 cột, lọc dữ liệu lỗi, tạo cột dẫn xuất (clean\_stage)  
│   ├── pipelines/            \# Định nghĩa DAG của pipeline nyc\_taxi\_etl\_pipeline  
│   ├── dbt/                  \# Dự án dbt tích hợp trực tiếp bên trong Mage.ai  
│   │   ├── macros/           \# Macro generate\_schema\_name.sql xuất thẳng vào schema dds, olap, etl  
│   │   ├── seeds/            \# 3 bảng danh mục tĩnh: dim\_vendor, dim\_rate\_code, dim\_payment\_type  
│   │   ├── models/  
│   │   │   ├── staging/      \# Khai báo sources.yml trỏ tới stage.clean\_yellow\_taxi\_trip  
│   │   │   ├── dds/          \# 7 bảng Dimension (dim\_\*) và bảng sự kiện trung tâm fact\_taxi\_trip  
│   │   │   └── olap/         \# Các bảng tổng hợp đa chiều phục vụ phân tích BI  
│   │   ├── tests/            \# Các bài kiểm thử chất lượng dữ liệu tùy chỉnh (Singular tests)  
│   │   ├── dbt\_project.yml   \# Cấu hình vật liệu hóa (materialization) và schema cho từng tầng  
│   │   └── profiles.yml      \# Cấu hình kết nối DuckDB (giới hạn 3GB RAM, spill tạm ra /home/src/tmp)  
│   └── io\_config.yaml        \# Cấu hình kết nối DuckDB cho Mage.ai (profile: duckdb\_warehouse)  
├── docker-compose.yml        \# Cấu hình chạy đồng bộ container mage và dbt-runner  
├── .gitattributes            \# Ép chuẩn xuống dòng LF tránh xung đột giữa Windows và Linux  
└── .gitignore                \# Loại trừ dữ liệu lớn, file .duckdb, .wal và cache
```


## 2. Luồng xử lý dữ liệu (`nyc\_taxi\_etl\_pipeline`)

Toàn bộ luồng ETL/ELT từ nguồn đến tầng Star Schema (`dds`) được tự động hóa trên Mage.ai theo chuỗi DAG:

```
\[init\_duckdb\] ──► \[get\_lset\_cet\] ──┬──► \[taxi\_zone\_csv\] ──┐  
                                   └──► \[taxi\_parquet\]  ──┴──► \[duckdbloader\] ──► \[clean\_stage\] ──► \[run\_dbt\_dds\]
```

1. **`init\_duckdb` (`PY CUSTOM`):** Khởi tạo file `warehouse.duckdb`, các schema (`stage`, `dds`, `etl`, `control`) và bảng `etl.metadata` lưu mốc nạp tăng dần (`source\_name`, `lset`, `cet`).

2. **`get\_lset\_cet` (`PY DATA LOADER`):** Đọc mốc thời gian `lset` gần nhất từ `etl.metadata`.

3. **`taxi\_zone\_csv` & `taxi\_parquet` (`PY DATA LOADER`):** Lọc ra các tệp nguồn mới hơn mốc `lset` (tránh nạp lại dữ liệu cũ).

4. **`duckdbloader` (`PY DATA EXPORTER`):** Nạp dữ liệu vào `stage.raw\_taxi\_zone\_lookup` và `stage.raw\_yellow\_taxi\_trip` (xử lý tự động sự khác biệt cột `cbd\_congestion\_fee` giữa năm 2024 và 2025, kèm các cột truy vết `source\_file\_id`, `source\_row\_number`, `ingested\_at`), sau đó cập nhật `lset` và `cet`.

5. **`clean\_stage` (`PY TRANSFORMER`):**

   - Khử trùng bản ghi theo khóa nghiệp vụ 7 cột và lưu các dòng trùng lặp vào `etl.duplicate\_log`.

   - Loại bỏ ~6,08% dòng vi phạm quy tắc hợp lệ (quãng đường $\\le 0$, cước $\< 0$, tổng tiền $\\le 0$, thời gian trả trước thời gian đón hoặc $\> 24$ giờ).

   - Gắn cờ chất lượng (`is\_flex\_fare\_missing\_meta`, `is\_speed\_outlier`, `is\_amount\_mismatch`...) và xuất ra `stage.clean\_yellow\_taxi\_trip`.

6. **`run\_dbt\_dds` (`PY CUSTOM`):** Thực thi `dbt seed` và `dbt run` để xây dựng 7 bảng Dimension (`dim\_vendor`, `dim\_rate\_code`, `dim\_payment\_type`, `dim\_location`, `dim\_date`, `dim\_time`, `dim\_trip\_profile`) cùng bảng sự kiện `dds.fact\_taxi\_trip` (10 khóa ngoại).


## 3. Hướng dẫn cài đặt và vận hành cho thành viên nhóm

### Bước 1: Chuẩn bị môi trường

- **Windows:** Cài đặt Git và Docker Desktop (bật chế độ **Use WSL 2 instead of Hyper-V**, đảm bảo Engine hiển thị màu xanh lá).

- **Linux / macOS:** Cài đặt `git`, `docker`, `docker-compose` và `duckdb` CLI.

### Bước 2: Clone repository và tải dữ liệu nguồn

1. Kéo mã nguồn về máy:

```
git clone https://github.com/tthoan23/nyc-taxi-data-platform.git  
cd nyc-taxi-data-platform
```

2. Tải dữ liệu từ trang **NYC TLC Trip Record Data** và đặt vào thư mục `data/landing/`:

   - **Giai đoạn kiểm thử nhanh:** đặt tệp `yellow\_tripdata\_2024-01.parquet` và `taxi\_zone\_lookup.csv`.

   - **Giai đoạn nạp toàn bộ:** đặt đủ 24 tệp từ `yellow\_tripdata\_2024-01.parquet` đến `yellow\_tripdata\_2025-12.parquet`.

### Bước 3: Khởi chạy Docker và thực thi Pipeline

1. Build image và khởi động Mage.ai:

```
docker compose up -d --build
```

2. Mở trình duyệt truy cập **`http://localhost:6789`**.

3. Vào mục **Pipelines** $\\rightarrow$ chọn **`nyc\_taxi\_etl\_pipeline`** $\\rightarrow$ mở khối đầu tiên **`init\_duckdb`**, bấm biểu tượng **`...`** và chọn **Execute with all downstream blocks** (hoặc chạy qua **Triggers** $\\rightarrow$ **Run@once**).

### Bước 4: Chạy các lệnh dbt độc lập (khi cần kiểm thử)

Có thể chạy trực tiếp các lệnh dbt thông qua service `dbt-runner` mà không cần cài Python trên máy:

```
docker compose run --rm dbt-runner dbt debug  
docker compose run --rm dbt-runner dbt seed  
docker compose run --rm dbt-runner dbt run  
docker compose run --rm dbt-runner dbt test
```


## 4. Lưu ý kỹ thuật khi làm việc nhóm

- **Quy tắc khóa file DuckDB (Single-writer lock):** DuckDB chỉ cho phép một tiến trình ghi tại một thời điểm. Luôn gõ `.quit` để thoát `duckdb` CLI (hoặc dùng cờ `duckdb data/duckdb/warehouse.duckdb -c "..."`) trước khi chạy pipeline trên Mage.ai hoặc chạy `dbt`.

- **Quản lý mã nguồn trên Git:** Không commit dữ liệu trong `data/landing/`, `data/export\_parquet/`, tệp `\*.duckdb` hoặc thư mục `.mage\_data/`. Luôn chạy `git pull` trước khi bắt đầu phiên làm việc mới.

- **Phân quyền tệp trên Linux:** Nếu container Docker tạo tệp mới thuộc quyền `root`, chạy `sudo chown -R $USER: .` trước khi thực hiện `git add` và `git commit`.
