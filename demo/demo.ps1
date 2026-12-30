# Bộ lệnh demo vấn đáp cho Windows, làm đúng việc của demo.sh. Gọi qua demo.cmd, ví dụ: demo\demo.cmd bat
# Mọi thứ nằm trong demo\.chay, không đụng kho 24 tháng.
param([string]$Lenh, [string]$ThuMucPowerBI = 'C:\nyc-taxi\export_demo')
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ProgressPreference = 'SilentlyContinue'
Set-Location $PSScriptRoot
$C = 'taxi-mage-demo'
$Compose = @('compose', '-f', 'docker-compose.yml', '-f', 'docker-compose.windows.yml')

function Dung-NeuLoi($ThongBao) {
    if ($LASTEXITCODE -ne 0) { Write-Host $ThongBao; exit 1 }
}

function Mage-DaLen {
    try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 http://127.0.0.1:6792/api/statuses | Out-Null; return $true }
    catch { return $false }
}

function Lam-Lai {   # xóa kho demo, tạo lại 4 file tháng ban đầu
    Remove-Item .chay/warehouse/taxi_demo.duckdb*, .chay/raw/*.parquet, .chay/export_parquet/*.parquet -ErrorAction SilentlyContinue
    if (Test-Path .chay/warehouse/taxi_demo.duckdb) { Write-Host 'Không xóa được kho demo: pipeline còn đang chạy?'; exit 1 }
    Copy-Item tham_chieu/* .chay/raw/ -Force
    Write-Host 'Dữ liệu nguồn:'
    docker exec $C python3 /home/src/demo/tao_du_lieu.py
    Dung-NeuLoi 'Không tạo được dữ liệu.'
}

switch ($Lenh) {
    'bat' {          # bật container demo và tạo dữ liệu mới
        $anh = docker images -q taxi_bi_mage:latest
        Dung-NeuLoi 'Docker chưa chạy: mở Docker Desktop, đợi báo đang chạy rồi thử lại.'
        if (-not $anh) {
            Write-Host 'Chưa có image, build lần đầu (cần mạng, mất vài phút)...'
            docker compose -f ../docker-compose.yml build
            Dung-NeuLoi 'Build image bị lỗi.'
        }
        foreach ($t in 'raw', 'export_parquet', 'warehouse', 'tmp', 'mage_home', 'dbt_target', 'dbt_link/taxi_dbt') {
            New-Item -ItemType Directory -Force ".chay/$t" | Out-Null
        }
        Copy-Item ../taxi_etl/dbt/*.yaml .chay/dbt_link/ -Force
        docker @Compose up -d
        Dung-NeuLoi 'Không bật được container.'
        Write-Host 'Chờ Mage' -NoNewline
        for ($i = 0; $i -lt 60 -and -not (Mage-DaLen); $i++) { Write-Host '.' -NoNewline; Start-Sleep 2 }
        if (-not (Mage-DaLen)) { Write-Host " Mage chưa lên, xem: docker logs $C"; exit 1 }
        Write-Host ' xong: http://demo.localhost:6792'
        Lam-Lai
    }
    'lam-lai' { Lam-Lai }
    'chay' {         # chạy pipeline một lần
        $bd = Get-Date
        docker exec $C sh -c 'mage run taxi_etl nyc_taxi_etl_pipeline > /home/src/demo/.chay/chay.log 2>&1'
        if ($LASTEXITCODE -ne 0) {
            Get-Content .chay/chay.log -Tail 30 -Encoding UTF8
            Write-Host 'Pipeline LỖI, xem demo\.chay\chay.log'; exit 1
        }
        Write-Host "Chạy xong sau $([int]((Get-Date) - $bd).TotalSeconds) giây"
        docker exec $C python3 /home/src/demo/xem.py
    }
    'sua-thang-1' { docker exec $C python3 /home/src/demo/tao_du_lieu.py sua-thang-1 }   # giả lập TLC đăng lại tháng 1
    'xem' { docker exec $C python3 /home/src/demo/xem.py }
    'powerbi' {      # chép 15 file vừa xuất sang thư mục riêng cho Power BI
        $files = @(Get-ChildItem .chay/export_parquet/*.parquet)
        if ($files.Count -ne 15) { Write-Host "Có $($files.Count)/15 file: chạy pipeline trước đã."; exit 1 }
        New-Item -ItemType Directory -Force $ThuMucPowerBI | Out-Null
        $files | Copy-Item -Destination $ThuMucPowerBI -Force
        Write-Host "Đã chép 15 file vào $ThuMucPowerBI. Đặt tham số DataFolder thành thư mục này rồi bấm Refresh."
    }
    'tat' { docker @Compose down }
    default { Write-Host 'Dùng: demo\demo.cmd bat | chay | sua-thang-1 | xem | powerbi | lam-lai | tat'; exit 1 }
}
