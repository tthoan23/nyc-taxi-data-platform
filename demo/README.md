# Demo vấn đáp: 100 chuyến, mỗi lần chạy khoảng 20–25 giây

Dùng **nguyên code pipeline của đồ án**, chỉ thay dữ liệu bằng 4 file tháng nhỏ (01–04/2024, mỗi file 25 chuyến).
Dữ liệu này **tự sinh**, không phải số liệu thật của TLC. Kho demo nằm riêng trong `demo/.chay`, không đụng kho 24 tháng.

## Trước giờ vấn đáp

Mở Docker Desktop, rồi tại thư mục gốc của đồ án:

```bash
demo/demo.sh bat
```

Lệnh này bật container `taxi-mage-demo`, tạo dữ liệu và để kho trống. Nên chạy trước vài phút, không cần mạng.

## Kịch bản

### 1. Lần chạy đầu: nạp tháng 1 và 2

```bash
demo/demo.sh chay
```

| Chỉ vào | Nói gì |
|---|---|
| Bảng 1 | LSET từ 1990 tiến lên 29/02/2024 vì mỗi lần nạp tối đa 2 file |
| Bảng 2, tháng 1 | 25 dòng ở stage − 1 trùng (TV01) − 1 sai năm (TV03) = 23 dòng ở fact |
| Bảng 3 | Chuyến lỗi vẫn giữ trong fact và được gắn cờ, chỉ không tính vào KPI liên quan |
| Bảng 5 | 57 kiểm thử đạt hết thì LSET mới được tiến lên |

### 2. TLC đăng lại tháng 1 trong khi tháng 3, 4 đang chờ

```bash
demo/demo.sh sua-thang-1
```

```bash
demo/demo.sh chay
```

File tháng 1 mới: sửa cước 1 chuyến thành 100 USD, xóa 1 chuyến, thêm 2 chuyến.

- Bảng 4: lần này nạp **tháng 1 và 3**. File cũ bị đổi được ưu tiên, phát hiện nhờ SHA-256.
- Bảng 2: fact tháng 1 đổi từ 23 thành 24 dòng, doanh thu từ 868,28 thành 967,78. Không bị trùng vì xóa cả tháng rồi chèn lại.

### 3. Chạy tiếp: tháng 4 không bị bỏ sót

```bash
demo/demo.sh chay
```

Bảng 4 cho thấy lần 3 chỉ nạp tháng 4, LSET lên 30/04/2024. Tháng 1 không bị nạp lại nữa.

## Tình huống đặt sẵn trong tháng 1

Số dòng tính theo file gốc. Sau bước 2, file đổi nên các dòng này lùi lên 1.

| Dòng | Tình huống | Kết quả |
|---|---|---|
| 18 | Trùng y hệt dòng 1 | Loại, ghi vào `audit.duplicate_log` (TV01) |
| 19 | Giờ đón năm 2002 | Loại khỏi fact (TV03) |
| 20 | Quãng đường 0 dặm | Không hợp lệ, vẫn tính doanh thu |
| 21 | 150 dặm trong 15 phút | Không hợp lệ, 2 cờ: quãng đường và tốc độ |
| 22 | Giờ trả trước giờ đón | Không hợp lệ, cờ thời lượng |
| 23 | Tiền âm (hoàn tiền) | Không hợp lệ, không tính doanh thu |
| 24 | 0 khách | Hợp lệ, không tính vào KPI số khách |
| 25 | Flex Fare thiếu 5 cột | Hợp lệ, khóa bị thiếu trỏ về dòng 0 "Missing" |

## Chạy bằng giao diện Mage

Mở **http://demo.localhost:6792** (không cần đăng nhập) → `nyc_taxi_etl_pipeline` → Triggers → **Run@once** → Run now.
Mất khoảng 50 giây vì Mage tách mỗi block thành một tiến trình. Xong thì xem kết quả bằng `demo/demo.sh xem`.

Dùng đúng địa chỉ trên. Với `127.0.0.1:6792`, trình duyệt có thể đòi đăng nhập do lẫn cookie với Mage chính ở cổng 6791.

Không chạy bằng giao diện và dòng lệnh cùng lúc, vì DuckDB chỉ cho một tiến trình ghi.

## Lệnh khác

| Lệnh | Việc |
|---|---|
| `demo/demo.sh lam-lai` | Xóa kho demo, quay về trạng thái ban đầu để tập lại |
| `demo/demo.sh xem` | In lại 5 bảng kết quả |
| `demo/demo.sh tat` | Tắt container demo |

## Chạy trên Windows

Cần Git và Docker Desktop. Dùng CMD hoặc PowerShell, không cần WSL. Kịch bản y như trên, chỉ thay `demo/demo.sh` bằng `demo\demo.cmd`:

| Lệnh | Việc |
|---|---|
| `demo\demo.cmd bat` | Bật demo. Lần đầu tự build image nên cần mạng |
| `demo\demo.cmd chay` | Chạy pipeline một lần |
| `demo\demo.cmd sua-thang-1` | Giả lập TLC đăng lại tháng 1 |
| `demo\demo.cmd xem` | In lại 5 bảng kết quả |
| `demo\demo.cmd powerbi` | Chép 15 file vừa xuất vào `C:\nyc-taxi\export_demo` |
| `demo\demo.cmd lam-lai` | Xóa kho demo, làm lại từ đầu |
| `demo\demo.cmd tat` | Tắt container demo |

Xem bằng Power BI: giải nén `powerbi\nyc_taxi_5_trang.zip` vào `C:\nyc-taxi`, mở `nyc_taxi_5_trang.pbip`, vào Transform data → Edit parameters,
đổi `DataFolder` thành `C:\nyc-taxi\export_demo` rồi Refresh. Đổi lại `C:\nyc-taxi\export_parquet` để xem số liệu thật 24 tháng.

Không cần tạo lại symlink như README chính, vì `docker-compose.windows.yml` đã gắn sẵn thư mục dbt.

## Khác gì so với chạy thật

Code và quy tắc giống hệt. Container demo chỉ khác cấu hình: tắt lịch chạy hằng tháng, tắt đăng nhập, tắt việc dbt gửi
thống kê qua mạng, và cho Mage xét block kế tiếp mỗi 1 giây thay vì 10 giây.
