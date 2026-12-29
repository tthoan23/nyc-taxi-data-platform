# Nhận: không có đầu vào (dữ liệu tự sinh, cố định, lần nào chạy cũng ra giống nhau).
# Làm:  tạo 4 file tháng 01-04/2024, mỗi file 25 chuyến; tháng 1 có 8 tình huống bẩn đặt sẵn.
#       Tham số "sua-thang-1": tạo lại file tháng 1 như thể TLC đăng lại (sửa 1, xóa 1, thêm 2 chuyến).
# Trả:  file parquet trong /home/src/data/raw, cùng tên và cùng 19 cột với file thật của TLC năm 2024.
import random
import sys
from datetime import datetime, timedelta

import duckdb
import pandas as pd

RAW = '/home/src/data/raw'
VUNG = [161, 236, 237, 162, 230, 186, 170, 48, 142, 239, 132, 138, 79, 234, 68]


def chuyen(gio_don, phut, dam, don, tra, khach=1, thanh_toan=1, vendor=2, cuoc=None, tip=None):
    """Một chuyến sạch: tổng tiền luôn bằng đúng tổng các khoản."""
    cuoc = round(3 + 2.5 * dam + 0.5 * phut, 2) if cuoc is None else cuoc
    tip = (round(cuoc * 0.2, 2) if thanh_toan == 1 else 0.0) if tip is None else tip
    san_bay = 1.75 if don in (132, 138) else 0.0
    return {
        'VendorID': vendor, 'tpep_pickup_datetime': gio_don,
        'tpep_dropoff_datetime': gio_don + timedelta(minutes=phut),
        'passenger_count': khach, 'trip_distance': float(dam), 'RatecodeID': 1, 'store_and_fwd_flag': 'N',
        'PULocationID': don, 'DOLocationID': tra, 'payment_type': thanh_toan,
        'fare_amount': cuoc, 'extra': 0.0, 'mta_tax': 0.5, 'tip_amount': tip, 'tolls_amount': 0.0,
        'improvement_surcharge': 1.0, 'total_amount': round(cuoc + 0.5 + tip + 1.0 + 2.5 + san_bay, 2),
        'congestion_surcharge': 2.5, 'Airport_fee': san_bay,
    }


def chuyen_sach(thang, n):
    rnd = random.Random(thang)
    ds = []
    for i in range(n):
        gio = datetime(2024, thang, 1 + i, rnd.randint(6, 22), rnd.randint(0, 59))
        dam = round(rnd.uniform(0.8, 12), 1)
        don, tra = rnd.sample(VUNG, 2)
        ds.append(chuyen(gio, max(5, int(dam * 4)), dam, don, tra, khach=rnd.randint(1, 4),
                         thanh_toan=rnd.choice([1, 1, 1, 2]), vendor=rnd.choice([1, 2])))
    return ds


def thang_1():
    ds = chuyen_sach(1, 17)                                             # dòng 1-17: sạch
    g = datetime(2024, 1, 20, 10, 0)
    ds.append(dict(ds[0]))                                              # dòng 18: trùng y hệt dòng 1 -> TV01
    ds.append(chuyen(datetime(2002, 12, 31, 23, 0), 15, 3.0, 161, 236)) # dòng 19: đón năm 2002 -> TV03
    ds.append(chuyen(g, 15, 0.0, 161, 236, cuoc=17.7))                  # dòng 20: quãng đường 0
    ds.append(chuyen(g + timedelta(hours=1), 15, 150.0, 161, 236, cuoc=900.0))  # dòng 21: 150 dặm trong 15 phút
    ds.append(chuyen(g + timedelta(hours=2), -15, 3.0, 161, 236, cuoc=17.7))    # dòng 22: trả trước giờ đón
    hoan = chuyen(g + timedelta(hours=3), 15, 3.0, 161, 236, thanh_toan=4, cuoc=17.7)
    for cot in ('fare_amount', 'mta_tax', 'improvement_surcharge', 'congestion_surcharge', 'total_amount'):
        hoan[cot] = -hoan[cot]
    ds.append(hoan)                                                     # dòng 23: tiền âm (hoàn tiền)
    ds.append(chuyen(g + timedelta(hours=4), 15, 3.0, 161, 236, khach=0))       # dòng 24: 0 khách
    flex = chuyen(g + timedelta(hours=5), 15, 3.0, 161, 236, thanh_toan=0)
    for cot in ('passenger_count', 'RatecodeID', 'store_and_fwd_flag', 'congestion_surcharge', 'Airport_fee'):
        flex[cot] = None
    ds.append(flex)                                                     # dòng 25: Flex Fare thiếu 5 cột
    return ds


def thang_1_dang_lai():
    ds = thang_1()
    sua = ds[1]                                                         # sửa dòng 2: cước thành 100 USD
    sua['total_amount'] = round(sua['total_amount'] - sua['fare_amount'] + 100, 2)
    sua['fare_amount'] = 100.0
    del ds[2]                                                           # xóa dòng 3
    ds.append(chuyen(datetime(2024, 1, 30, 8, 0), 12, 2.0, 237, 236))   # thêm 2 chuyến
    ds.append(chuyen(datetime(2024, 1, 30, 9, 0), 40, 11.0, 138, 161))
    return ds


def ghi(ten_thang, ds):
    df = pd.DataFrame(ds)
    con = duckdb.connect()
    con.register('df', df)
    con.execute(f"""
        copy (select * replace (
                VendorID::integer as VendorID, PULocationID::integer as PULocationID,
                DOLocationID::integer as DOLocationID, passenger_count::bigint as passenger_count,
                RatecodeID::bigint as RatecodeID, payment_type::bigint as payment_type,
                tpep_pickup_datetime::timestamp as tpep_pickup_datetime,
                tpep_dropoff_datetime::timestamp as tpep_dropoff_datetime) from df)
        to '{RAW}/yellow_tripdata_{ten_thang}.parquet' (format parquet)
    """)
    print(f'  yellow_tripdata_{ten_thang}.parquet: {len(df)} dòng')


if len(sys.argv) > 1 and sys.argv[1] == 'sua-thang-1':
    ghi('2024-01', thang_1_dang_lai())
else:
    ghi('2024-01', thang_1())
    for t in (2, 3, 4):
        ghi(f'2024-{t:02d}', chuyen_sach(t, 25))
