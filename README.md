# Nền tảng dữ liệu NYC Yellow Taxi (2024–2025)

Dự án xây dựng hệ thống kho dữ liệu và phân tích các chuyến đi bằng taxi vàng tại thành phố New York trong giai đoạn **01/2024 – 12/2025**, với quy mô khoảng **89,89 triệu bản ghi**.

Hệ thống sử dụng kiến trúc **DuckDB + dbt + Mage.ai**, được đóng gói và quản lý môi trường bằng **Docker**.

## 1. Giới thiệu dự án

Dự án hướng đến việc xây dựng một nền tảng dữ liệu hoàn chỉnh, từ thu thập dữ liệu nguồn, xử lý ETL, xây dựng kho dữ liệu đa chiều đến cung cấp dữ liệu phân tích cho Power BI.

### Công nghệ sử dụng

| Công nghệ | Vai trò |
|---|---|
| NYC TLC Yellow Taxi Dataset | Cung cấp dữ liệu chuyến đi nguồn |
| DuckDB | Lưu trữ và xử lý dữ liệu trong kho dữ liệu |
| dbt | Chuyển đổi dữ liệu, xây dựng mô hình và kiểm thử dữ liệu |
| Mage.ai | Điều phối và thực thi các quy trình ETL |
| Docker | Đóng gói và quản lý môi trường thực thi |
| Power BI | Trực quan hóa dữ liệu và xây dựng báo cáo phân tích |

## 2. Cấu trúc thư mục dự án

```text
nyc-taxi-data-platform/
├── data/
│   ├── landing/          # Chứa dữ liệu nguồn Parquet, CSV, Shapefile
│   ├── duckdb/           # Chứa cơ sở dữ liệu kho dữ liệu DuckDB
│   └── export_parquet/   # Chứa các bảng OLAP xuất ra Parquet cho Power BI
│
├── dbt_taxi/             # Dự án dbt
│   ├── models/
│   │   ├── staging/
│   │   ├── dds/
│   │   └── olap/
│   ├── seeds/
│   ├── macros/
│   └── tests/
│
├── docker/                # Dockerfile và cấu hình môi trường
├── mage_taxi/             # Mã nguồn các quy trình ETL trên Mage.ai
├── docker-compose.yml      # Cấu hình các dịch vụ Mage.ai và dbt-runner
├── .gitattributes          # Chuẩn hóa ký tự xuống dòng LF
└── .gitignore              # Loại trừ dữ liệu lớn, file cơ sở dữ liệu và bộ nhớ đệm
```

> **Lưu ý:** Các tập dữ liệu nguồn và file cơ sở dữ liệu được tạo ra trong quá trình xử lý chỉ lưu trên máy cá nhân, không được đẩy lên GitHub.

## 3. Hướng dẫn cài đặt

### Bước 1: Chuẩn bị môi trường

Cài đặt các công cụ cần thiết tùy theo hệ điều hành.

**Windows**

- Cài đặt Git.
- Cài đặt Docker Desktop.
- Bật chế độ sử dụng WSL 2 làm nền tảng Docker.
- Đảm bảo Docker Desktop đang hoạt động trước khi thực hiện các lệnh Docker.

**Linux / macOS**

Cài đặt các công cụ:

- Git
- Docker
- Docker Compose
- DuckDB CLI (không bắt buộc, dùng để kiểm tra trực tiếp cơ sở dữ liệu)

### Bước 2: Tải mã nguồn dự án

Mở terminal tại thư mục muốn lưu dự án và thực hiện:

```bash
git clone https://github.com/tthoan23/nyc-taxi-data-platform.git

cd nyc-taxi-data-platform
```

### Bước 3: Tải dữ liệu nguồn

Tải dữ liệu từ trang chính thức của NYC Taxi & Limousine Commission:

https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

Đặt các file dữ liệu đã tải vào thư mục:

```text
data/landing/
```

**Đối với giai đoạn phát triển và kiểm thử:**

Tải các file:

- `yellow_tripdata_2024-01.parquet`
- `taxi_zone_lookup.csv`

**Đối với quá trình xử lý toàn bộ dữ liệu:**

Tải đủ 24 file Parquet dữ liệu Yellow Taxi theo tháng, từ tháng 01/2024 đến tháng 12/2025.

Tên file dự kiến:

```text
yellow_tripdata_2024-01.parquet
...
yellow_tripdata_2024-12.parquet

yellow_tripdata_2025-01.parquet
...
yellow_tripdata_2025-12.parquet
```

Đảm bảo các file dữ liệu được đặt trực tiếp trong `data/landing/`, trừ khi quy trình ETL được cấu hình sử dụng đường dẫn khác.

## 4. Hướng dẫn chạy hệ thống

### Bước 1: Khởi động Docker

Tại thư mục gốc của dự án, chạy:

```bash
docker compose up -d --build
```

Lệnh này sẽ xây dựng các Docker image cần thiết và khởi động các dịch vụ được cấu hình trong dự án.

Kiểm tra trạng thái các container:

```bash
docker compose ps
```

### Bước 2: Chạy quy trình nạp dữ liệu bằng Mage.ai

Mở trình duyệt và truy cập:

http://localhost:6789

Thông tin đăng nhập mặc định:

| Trường | Giá trị |
|---|---|
| Tên đăng nhập | `admin@admin.com` |
| Mật khẩu | `admin` |

Chọn quy trình:

```text
ingest_nyc_taxi_stage
```

Sau đó bấm chạy quy trình để nạp dữ liệu từ `data/landing/` vào schema `stage` trong cơ sở dữ liệu DuckDB.

Đường dẫn cơ sở dữ liệu dự kiến:

```text
data/duckdb/warehouse.duckdb
```

> Thông tin đăng nhập mặc định chỉ nên sử dụng trong môi trường phát triển trên máy cá nhân. Không công khai giao diện Mage.ai với thông tin đăng nhập mặc định.

### Bước 3: Thực thi các lệnh dbt

Dự án sử dụng dịch vụ Docker `dbt-runner` để thực thi các lệnh dbt.

Thành viên không cần cài đặt Python hoặc dbt trực tiếp trên máy cá nhân.

**Kiểm tra cấu hình dbt**

```bash
docker compose run --rm dbt-runner dbt debug
```

**Nạp dữ liệu seed**

```bash
docker compose run --rm dbt-runner dbt seed
```

**Xây dựng các mô hình dữ liệu**

```bash
docker compose run --rm dbt-runner dbt run
```

**Kiểm thử chất lượng dữ liệu**

```bash
docker compose run --rm dbt-runner dbt test
```

### Quy trình xử lý dữ liệu tổng quát

```text
Dữ liệu nguồn
      ↓
Landing
      ↓
Mage.ai - Nạp dữ liệu
      ↓
Schema Stage
      ↓
dbt - Chuyển đổi dữ liệu
      ↓
Kho dữ liệu đa chiều
      ↓
Các mô hình OLAP
      ↓
Xuất dữ liệu Parquet
      ↓
Power BI
```

## 5. Quy tắc làm việc nhóm

### 5.1. Quy trình sử dụng Git

Trước khi bắt đầu phiên làm việc mới, hãy đồng bộ mã nguồn từ GitHub:

```bash
git pull
```

Sau khi hoàn thành thay đổi, kiểm tra trạng thái repository:

```bash
git status
```

Thêm các file cần đưa vào commit:

```bash
git add <file-hoac-thu-muc>
```

Tạo commit:

```bash
git commit -m "describe your changes"
```

Đẩy thay đổi lên GitHub:

```bash
git push
```

### 5.2. Các file không được đẩy lên GitHub

Tuyệt đối không commit các file và thư mục sau:

- Dữ liệu nguồn trong `data/landing/`
- Các file cơ sở dữ liệu DuckDB (`*.duckdb`)
- Dữ liệu runtime của Mage.ai (`.mage_data/`)
- File tạm, nhật ký và bộ nhớ đệm
- Các file dữ liệu lớn được tạo ra trong quá trình xử lý và có thể tái tạo

Các file này cần được loại trừ thông qua `.gitignore`.

### 5.3. Tránh lỗi khóa cơ sở dữ liệu DuckDB

DuckDB hỗ trợ nhiều thao tác đọc đồng thời, nhưng cần quản lý cẩn thận các thao tác ghi dữ liệu.

Không chạy nhiều tiến trình ghi vào cùng một cơ sở dữ liệu DuckDB tại cùng một thời điểm.

Trước khi chạy Mage.ai hoặc `dbt run`:

1. Đóng các phiên DuckDB CLI đang truy cập kho dữ liệu.
2. Nếu đang sử dụng DuckDB CLI, thoát bằng lệnh:

   ```sql
   .quit
   ```

3. Đảm bảo không còn tiến trình nào đang ghi vào cơ sở dữ liệu.
4. Sau đó mới chạy quy trình ETL hoặc lệnh dbt.

Việc này giúp hạn chế lỗi khóa cơ sở dữ liệu và tránh gián đoạn quá trình chuyển đổi dữ liệu.

### 5.4. Xử lý lỗi quyền truy cập trên Linux

Nếu Docker tạo file thuộc quyền sở hữu của `root`, bạn có thể gặp lỗi quyền truy cập khi sử dụng Git.

Tại thư mục gốc của dự án, chạy:

```bash
sudo chown -R "$USER": .
```

Sau đó kiểm tra lại:

```bash
git status
```

Chỉ sử dụng lệnh này khi cần thiết và đảm bảo bạn đang đứng đúng thư mục dự án.

## 6. Các lệnh thường dùng

| Lệnh | Chức năng |
|---|---|
| `docker compose up -d --build` | Xây dựng image và khởi động dịch vụ |
| `docker compose ps` | Kiểm tra trạng thái container |
| `docker compose logs -f` | Theo dõi nhật ký dịch vụ |
| `docker compose down` | Dừng và xóa các container |
| `docker compose run --rm dbt-runner dbt debug` | Kiểm tra cấu hình dbt |
| `docker compose run --rm dbt-runner dbt seed` | Nạp dữ liệu seed |
| `docker compose run --rm dbt-runner dbt run` | Xây dựng các mô hình dbt |
| `docker compose run --rm dbt-runner dbt test` | Kiểm thử các mô hình dữ liệu |

## 7. Xử lý sự cố thường gặp

### Docker không khởi động được container

Đảm bảo Docker Desktop hoặc Docker Engine đang hoạt động.

```bash
docker compose ps
```

### Mage.ai không đọc được dữ liệu nguồn

Kiểm tra các file dữ liệu có tồn tại trong thư mục:

```text
data/landing/
```

Đồng thời kiểm tra cấu hình ánh xạ thư mục trong `docker-compose.yml`.

### DuckDB báo lỗi khóa cơ sở dữ liệu

Đóng các phiên DuckDB CLI đang hoạt động và dừng những tiến trình khác có thể đang ghi vào kho dữ liệu.

### Lệnh dbt thực thi thất bại

Kiểm tra cấu hình môi trường dbt:

```bash
docker compose run --rm dbt-runner dbt debug
```

Xem nhật ký của dịch vụ:

```bash
docker compose logs dbt-runner
```

### Git báo lỗi quyền truy cập trên Linux

Kiểm tra quyền sở hữu file và khôi phục quyền nếu Docker đã tạo file thuộc sở hữu của `root`.

## 8. Phạm vi dữ liệu dự án

| Thuộc tính | Mô tả |
|---|---|
| Bộ dữ liệu | NYC TLC Yellow Taxi Trip Records |
| Thời gian bắt đầu | Tháng 01/2024 |
| Thời gian kết thúc | Tháng 12/2025 |
| Số lượng file dữ liệu theo tháng | 24 |
| Tổng số bản ghi ước tính | 89,89 triệu |
| Hệ quản trị cơ sở dữ liệu | DuckDB |
| Công cụ chuyển đổi dữ liệu | dbt |
| Công cụ điều phối ETL | Mage.ai |
| Công cụ trực quan hóa | Power BI |

---

**Tên dự án:** NYC Yellow Taxi Data Platform  
**Repository:** https://github.com/tthoan23/nyc-taxi-data-platform  
**Nguồn dữ liệu:** NYC Taxi & Limousine Commission (TLC)

