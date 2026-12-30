#!/usr/bin/env bash
# Bộ lệnh demo vấn đáp. Mọi thứ nằm trong demo/.chay, không đụng kho 24 tháng.
set -euo pipefail
cd "$(dirname "$0")"
C=taxi-mage-demo

case "${1:-}" in
  bat)          # bật container demo và tạo dữ liệu mới
    mkdir -p .chay/{raw,export_parquet,warehouse,tmp,mage_home,dbt_target}
    docker compose up -d
    printf 'Chờ Mage'
    for _ in $(seq 1 60); do curl -sf -o /dev/null http://127.0.0.1:6792/api/statuses && break; printf '.'; sleep 2; done
    curl -sf -o /dev/null http://127.0.0.1:6792/api/statuses || { echo ' Mage chưa lên, xem: docker logs '$C; exit 1; }
    echo ' xong: http://demo.localhost:6792'
    "./demo.sh" lam-lai ;;
  lam-lai)      # xóa kho demo, tạo lại 4 file tháng ban đầu
    rm -f .chay/warehouse/taxi_demo.duckdb* .chay/raw/*.parquet .chay/export_parquet/*.parquet
    cp tham_chieu/* .chay/raw/
    echo 'Dữ liệu nguồn:'
    docker exec $C python3 /home/src/demo/tao_du_lieu.py ;;
  chay)         # chạy pipeline một lần
    BD=$(date +%s)
    if ! docker exec $C mage run taxi_etl nyc_taxi_etl_pipeline > .chay/chay.log 2>&1; then
      tail -30 .chay/chay.log; echo 'Pipeline LỖI, xem demo/.chay/chay.log'; exit 1
    fi
    echo "Chạy xong sau $(( $(date +%s) - BD )) giây"
    docker exec $C python3 /home/src/demo/xem.py ;;
  sua-thang-1)  # giả lập TLC đăng lại file tháng 1
    docker exec $C python3 /home/src/demo/tao_du_lieu.py sua-thang-1 ;;
  xem)  docker exec $C python3 /home/src/demo/xem.py ;;
  tat)  docker compose down ;;
  *) echo 'Dùng: demo/demo.sh bat | chay | sua-thang-1 | xem | lam-lai | tat'; exit 1 ;;
esac
