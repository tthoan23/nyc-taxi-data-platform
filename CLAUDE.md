## Quy tắc thiết kế DDS
- Nguồn sự thật: docs/bao-cao-thiet-ke-dds.md. Nếu code, tài liệu t2 hoặc DDS cũ của main
  mâu thuẫn với báo cáo thì làm theo báo cáo. Gặp chỗ báo cáo không nói rõ thì hỏi, không tự quyết.
- Mọi quy tắc làm sạch trong code ghi kèm mã TV tương ứng (ví dụ: -- TV05) và rule_version.
- Khóa dimension cố định lấy từ seed (mục 5.8), không sinh bằng ROW_NUMBER.
- Không sửa lịch sử, không push lên t1/t2. Không xóa dữ liệu cũ hay file .duckdb cũ.
  Hỏi trước khi dừng container bi_mage_orchestrator.
