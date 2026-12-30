# Dự án BI Yellow Taxi NYC 2024–2025

Đồ án môn học. Sinh viên phải tự giải thích được từng block trước giảng viên, từ đầu đến cuối. **Dễ hiểu quan trọng hơn đầy đủ.** Bản cũ (nhánh `t2-merge-main`) chạy đúng nhưng quá chi tiết, đọc lại không hiểu, nên mới làm lại.

## Tài liệu, theo thứ tự ưu tiên
1. `docs/bao-cao.md`: báo cáo thiết kế. Grain, fact, dimension, SCD, cờ, KPI đều theo đây. Mã TVxx và BQxx lấy từ đây.
2. `BI_PROJECT_LAB_2627.pdf`: đề bài.
3. Code cũ chỉ để tham khảo: `git show t2-merge-main:<file>`, `git show main:<file>`.

Báo cáo không nói rõ thì hỏi, không tự quyết.

## Luồng pipeline `nyc_taxi_etl_pipeline`
```
init_duckdb → get_lset_cet → taxi_parquet, taxi_zone_csv, taxi_zone_shape → duckdbloader
→ clean_stage → dbt_seed → dim_date → dim_time → dim_trip_profile → dim_location
→ dim_location_geometry → fact_taxi_trip → ket_thuc_batch
```
- Từ `dim_date` đến `fact_taxi_trip`, mỗi model dbt là một block dbt riêng trên giao diện Mage.
- Ba block đọc nguồn chạy song song được vì không mở DuckDB. Mọi block có mở DuckDB phải nối tiếp nhau, vì DuckDB chỉ cho một tiến trình ghi.
- `taxi_parquet` chỉ trả về danh sách file cần nạp. Dữ liệu chuyến đi do DuckDB đọc thẳng từ Parquet, không qua pandas.

## Schema trong DuckDB
| Schema | Trả lời câu hỏi | Bảng |
|---|---|---|
| `stage` | Nguồn đưa gì vào? | `yellow_trip` (thô, đủ mọi file), `taxi_zone`, `taxi_zone_shape`, `clean_trip` (chỉ các file của lần chạy này) |
| `dds` | Phân tích trên gì? | `fact_taxi_trip`, 7 dimension, `dim_location_geometry` |
| `etl` | Đã nạp tới đâu? | `metadata` (source_name, lset, cet) |
| `audit` | Lần chạy đó ra sao? | `etl_batch`, `etl_step_log`, `source_manifest`, `test_log`, `duplicate_log` |
| `olap` | | Làm sau |

Tên cột của bảng audit lấy theo `sql/00_schemas_audit.sql` của `t2-merge-main`, bỏ `etl_run`, `data_profile`, `reference_file`.

## Incremental bằng LSET và CET
- LSET là cuối tháng của file mới nhất đã nạp **thành công**. CET là cuối tháng của file mới nhất sẽ nạp lần này.
- Mỗi lần chạy lấy các file có tháng nằm trong khoảng (LSET, CET].
- Chỉ `ket_thuc_batch` được gán LSET = CET, sau khi mọi test đạt. Pipeline lỗi giữa chừng thì LSET đứng yên và lần sau nạp lại đúng các file đó.
- Nạp lại không sinh dòng trùng: xóa theo `source_file_id` rồi chèn, trong một transaction.

## Cây thư mục
```
docker/  docker-compose.yml  docs/  sql/  scripts/  data/raw/  warehouse/  tmp/
taxi_etl/   project Mage: custom, data_loaders, data_exporters, transformers, pipelines
taxi_dbt/   project dbt: macros, models/dds, seeds, tests
taxi_etl/dbt/taxi_dbt → ../../taxi_dbt   (symlink, để Mage thấy project dbt)
```

## Cách viết code
- Mỗi file mở đầu bằng 1–3 dòng tiếng Việt: nhận gì, làm gì, trả gì. Quy tắc làm sạch ghi kèm mã TV, ví dụ `-- TV07`.
- SQL viết thẳng, chia thành CTE có tên theo việc nó làm. Không viết macro Jinja hay hàm sinh SQL để tránh lặp vài dòng.
- Mỗi block dưới khoảng 80 dòng, riêng `clean_stage` dưới 150. Dài hơn thì bỏ bớt việc, không nén code.
- Không thêm bảng, cột, block, thư viện hay tài liệu mà prompt và báo cáo không yêu cầu.
- Khóa dimension cố định theo báo cáo 5.8, không dùng ROW_NUMBER.

## Môi trường
- Docker chỉ có khoảng 4 GB RAM. DuckDB đặt `memory_limit` 2GB, 2 luồng, `temp_directory` là `/home/src/tmp`.
- Chạy code trong container `taxi-mage-t3`, giao diện ở http://localhost:6791. Không đụng container, nhánh hay file `.duckdb` khác.
- Thử trên file 2024-01 và 2024-02 trước. Chỉ nạp đủ 24 tháng khi được yêu cầu.
- Không push. Commit sau mỗi bước khi người dùng đồng ý.

## Khi báo cáo xong một bước
Nêu lệnh đã chạy và số liệu thật nhận được. Chưa chạy thì nói là chưa chạy. Số lệch với kỳ vọng thì tìm nguyên nhân, không sửa kỳ vọng cho khớp.
