import os
import requests
from selenium.common import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import urlparse, quote
import csv
import pymysql
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import multiprocessing
from selenium.webdriver.support import expected_conditions as EC
import datetime
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
import shutil
import uuid
import stat
import glob
import gc

# 1. 전역 변수 설정 (처음에는 None으로 설정)
BATCH_SIZE = 5
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "thailand_sbt"

def log_msg(msg):
    """로그 출력 함수"""
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {msg}")

### 이미지 경로 로컬 변경
DOMAIN_MAP = {
    'img.sbtjapan.com':    'thailand',
}

BASE_URL = "https://link-tracker.pages-in.workers.dev"

def convert_to_short_url(original_url):
    try:
        parsed = urlparse(original_url)
        keyword = DOMAIN_MAP.get(parsed.hostname)
        if not keyword:
            return original_url

        suffix = parsed.path.lstrip('/')
        query  = parsed.query

        # query 안에 포함된 도메인도 keyword로 치환
        for domain, kw in DOMAIN_MAP.items():
            query = query.replace(domain, kw)

        short = f"{BASE_URL}/go/{keyword}"
        if suffix:
            short += f"?path={quote(suffix, safe='')}"
        if query:
            short += f"{'&' if suffix else '?'}query={quote(query, safe='')}"

        return short
    except:
        return original_url

######################## SBT THAILAND 크롤링
# DB CONNECT 함수
def dbconncet():
    # conn = pymysql.connect(
    #     host='192.168.10.120',
    #     user='root',
    #     password='!@#$swit5678',
    #     port=3348,
    #     db='hub_one',
    #     charset='utf8',
    #     autocommit=True  # 자동 커밋 설정
    # )
    conn = pymysql.connect(
        host='112.185.250.123',
        user='root',
        password='!@#$swit5678',
        port=3348,
        db='hub_one',
        charset='utf8',
        autocommit=True  # 자동 커밋 설정
    )
    return conn

def cleanup_temp_folders():
    """자신이 생성한 임시 폴더만 삭제 (다른 프로그램 것은 건드리지 않음)"""
    log_msg("임시 폴더 정리 시작...")
    base_path = r"C:\temp"

    # PROGRAM_ID로 시작하는 폴더만 찾기
    targets = glob.glob(os.path.join(base_path, f"{PROGRAM_ID}_*"))

    deleted_count = 0
    for target in targets:
        try:
            # 10분 이상 된 것만 삭제 (안전장치)
            create_time = os.path.getctime(target)
            if time.time() - create_time > 600:  # 10분
                shutil.rmtree(target, onerror=remove_readonly)
                deleted_count += 1
        except:
            pass

    if deleted_count > 0:
        log_msg(f"이전 잔여 폴더 {deleted_count}개 삭제 완료")

# DB SELECT 함수
def select_info_data(conn, id_no, site):
    cur = conn.cursor()
    sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s"
    cur.execute(sql, (id_no,site,))
    result = "X"

    # 결과 가져오기
    row = cur.fetchone()
    if row:
        if int(row[0]) == 0:
            print("데이터가 없습니다.")
        else:
            print("데이터가 존재합니다.")
            result = "O"
    return result

def check_db_connection(conn):
    """DB 연결 끊김 방지 (Ping)"""
    try:
        conn.ping(reconnect=True)
    except Exception as e:
        log_msg(f"DB 재연결 시도 중 에러: {e}")

# 현재 환율 계산
def get_exchange_rate():
    # 무료 API 예시 (조금 지연될 수 있음)
    url = "https://open.er-api.com/v6/latest/USD"
    response = requests.get(url).json()

    if response["result"] == "success":
        rate_to_krw = response["rates"]["JPY"]
        return rate_to_krw
    return None

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col, rate):
    ### info 저장.
    check_db_connection(conn)
    try:
        insert_info_data(conn, car_info, chk_col, rate)
    except Exception as e:
        log_msg(f"INFO Insert Error: {e}")

    try:
        insert_opt_data(conn, car_opt, chk_col)
    except Exception as e:
        log_msg(f"OPT Insert Error: {e}")

    try:
        insert_img_data(conn, car_img, chk_col)
    except Exception as e:
        log_msg(f"IMG Insert Error: {e}")

# DB INFO INSERT 함수
def insert_info_data(conn, car_info, chk_cols, rate):
    cur = conn.cursor()
    now = datetime.datetime.now()

    for ind, row in enumerate(car_info):
        ### 차량 정보 저장.
        try:
            site = row[0]
            id_no = row[1]

            # 이미 존재하면 날짜만 업데이트
            if chk_cols[ind][1] in 'O':
                #car_info update
                try:
                    sql = "UPDATE CAR_INFO SET UPD_DT = %s WHERE id = %s"
                    cur.execute(sql, [now, id_no])
                    conn.commit()
                except:
                    pass
            # 신규 데이터 Insert
            elif chk_cols[ind][1] in 'X':
                try:
                    PRICE = ""
                    if row[4] != "" or row[4] != "Ask":
                        PRICE = row[4].replace(",", "").replace("USD", "")

                    MILEAGE = ""
                    if row[10] != "":
                        MILEAGE = row[10].replace(",", "").replace("km", "")
                    CC = ''
                    if row[15] != "":
                        CC = row[15].replace(",", "").replace("cc", "")

                    PRICE_JPY = "0"
                    try:
                        if rate or PRICE != "Ask":
                            # 만원 당 엔화 계산 시에도 소수점 적용
                            usd_amount = PRICE
                            usd_amount = int(usd_amount)
                            usd_amount = int(round(float(((usd_amount * rate) / 10000) + 20), 2) * 10000)
                            PRICE_JPY = usd_amount
                        else:
                            print("환율 정보를 가져오지 못했습니다.")
                            PRICE_JPY = "Ask"
                    except:
                        print("Ask.")
                        PRICE_JPY = "Ask"

                    make = row[2]
                    model = row[3]
                    price = PRICE
                    car_no = row[8]
                    model_year = row[9]
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[11]
                    drive_type = row[5]
                    engine_power = CC
                    transmission = row[12]
                    steering = row[7]
                    color = row[16]
                    mileage = MILEAGE
                    location = row[19]
                    city = ""
                    seats = row[18]
                    doors = row[20]
                    lien = ""
                    Chassis_No_info = ""
                    Length_info = row[22]
                    Width_info = row[23]
                    Height_info = row[24]

                    #car_info insert
                    sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT, PRICE_JPY) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cur.execute(sql, [site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now, Chassis_No_info, Length_info, Width_info, Height_info, PRICE_JPY])
                    conn.commit()
                except:
                    pass
        except:
            pass

# DB OPT INSERT 함수
def insert_opt_data(conn, car_opt, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_opt):
        if chk_cols[ind][1] in 'X':
            #car_opt insert
            try:
                sql = ("INSERT INTO CAR_OPT(ID_NO, OPT01, OPT02, OPT03, OPT04, OPT05, OPT06, OPT07, OPT08, OPT09, OPT10, OPT11, OPT12, OPT13, OPT14, OPT15, OPT16, OPT17, OPT18, OPT19, OPT20, OPT21, OPT22, OPT23, OPT24, OPT25, OPT26, OPT27, OPT28, OPT29, OPT30, OPT31, OPT32, OPT33, OPT34, OPT35, OPT36, OPT37, OPT38, OPT39, OPT40, OPT41, OPT42, OPT43, OPT44, OPT45, OPT46, OPT47, OPT48, OPT49, OPT50, OPT51, OPT52, OPT53, OPT54, OPT55, OPT56, OPT57, OPT58, OPT59, OPT60) "
                       "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
                cur.execute(sql, [row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10]
                                        , row[11], row[12], row[13], row[14], row[15], row[16], row[17], row[18], row[19], row[20]
                                        , row[21], row[22], row[23], row[24], row[25], row[26], row[27], row[28], row[29], row[30]
                                        , row[31], row[32], row[33], row[34], row[35], row[36], row[37], row[38], row[39], row[40]
                                        , row[41], row[42], row[43], row[44], row[45], row[46], row[47], row[48], row[49], row[50]
                                        , row[51], row[52], row[53], row[54], row[55], row[56], row[57], row[58], row[59], row[60]])
                conn.commit()
            except:
                pass

# DB IMG INSERT 함수
def insert_img_data(conn, car_img, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_img):
        if chk_cols[ind][1] in 'X':
            try:
                img_arr = []
                for i in range(0, 22):
                    try:
                        img_arr.append(row[i])
                    except:
                        img_arr.append("")

                #car_img insert
                sql = ("INSERT INTO CAR_IMG(ID_NO, IMG01, IMG02, IMG03, IMG04, IMG05, IMG06, IMG07, IMG08, IMG09, IMG10, IMG11, IMG12, IMG13, IMG14, IMG15, IMG16, IMG17, IMG18, IMG19, IMG20) "
                       "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
                cur.execute(sql, [img_arr[0], img_arr[1], img_arr[2], img_arr[3], img_arr[4], img_arr[5], img_arr[6], img_arr[7], img_arr[8], img_arr[9], img_arr[10]
                                            , img_arr[11], img_arr[12], img_arr[13], img_arr[14], img_arr[15], img_arr[16], img_arr[17], img_arr[18], img_arr[19], img_arr[20]])
                conn.commit()
            except:
                pass

# excel 등록 함수
def excel_insert_data(car_info, car_opt, car_img, chk_col, rate):
    ### csv 파일로 저장.
    folder_path = r"D:\car_data"
    os.makedirs(folder_path, exist_ok=True)

    today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
    base_name = "_thailand"
    extension = ".csv"
    columns = ["Stock Id", "Chassis No", "Maker", "Model", "Year", "Registration", "Products Type", "Mileage", "Engine Capacity (cc)", "Fuel", "Transmission", "Color", "Steering", "Seats", "Number of doors", "Drive Type", "Price", "Accessories", "Image", "Length", "Width", "Height"]

    ### 엑셀에 넣을 데이터
    data = []
    for inde, row in enumerate(car_info):
        # 임시 배열 선언
        arr = []
        if chk_col[inde][1] in 'X':
            # opt 합치기
            Accessories = ""
            try:
                values = [x for x in car_opt[inde][1:] if x]  # 빈 값 제거
                Accessories = "|".join(values)
                # Accessories = "" if not car_opt[ind][1:] else "|".join(car_opt[ind][1:])
            except:
                pass

            # img 합치기
            image = ""
            try:
                values = [x for x in car_img[inde][1:] if x]  # 빈 값 제거
                image = "|".join(values)
                # image = "" if not car_img[ind][1:] else "|".join(car_img[ind][1:])
            except:
                pass
            PRICE = ""
            if row[4] != "" or row[4] != "Ask":
                PRICE = row[4].replace(",", "").replace("USD", "")

            PRICE_JPY = "0"
            try:
                if rate or PRICE != "Ask":
                    # 만원 당 엔화 계산 시에도 소수점 적용
                    usd_amount = PRICE
                    usd_amount = int(usd_amount)
                    usd_amount = int(round(float(((usd_amount * rate) / 10000) + 20), 2) * 10000)
                    PRICE_JPY = usd_amount
                else:
                    PRICE_JPY = "Ask"
            except:
                PRICE_JPY = "Ask"

            MILEAGE = ""
            if row[10] != "":
                MILEAGE = row[10].replace(",", "").replace("km", "")
            CC = ''
            if row[15] != "":
                CC = row[15].replace(",", "").replace("cc", "")

            if row[9] != "":
                # 데이터 순서대로 넣기
                # Stock Id
                arr.append(row[1])
                # Chassis No
                arr.append("")
                # Maker
                arr.append(row[2])
                # Model
                arr.append(row[3])
                # Year
                arr.append(row[9])
                # Registration
                arr.append("")
                # Products Type
                arr.append(row[14])
                # Mileage
                arr.append(MILEAGE)
                # Engine Capacity (cc)
                arr.append(CC)
                # Fuel
                arr.append(row[11])
                # Transmission
                arr.append(row[12])
                # Color
                arr.append(row[16])
                # Steering
                arr.append(row[7])
                # Seats
                arr.append(row[18])
                # Number of doors
                arr.append(row[20])
                # Drive Type
                arr.append(row[5])
                # Price
                arr.append(PRICE_JPY)
                # Accessories
                arr.append(Accessories)
                # Image
                arr.append(image)
                # Length
                arr.append(row[22])
                # Width
                arr.append(row[23])
                # Height
                arr.append(row[24])
                data.append(arr)

                print("Excel 영문 변환 후 저장")
        else:
            print("이미 저장 된 차량 내역입니다.")
    # 데이터가 있을 경우 excel 저장.
    if data:
        # 기존 SBT 파일 리스트
        existing_files = [f for f in os.listdir(folder_path) if
                          f.startswith(base_name) and f.endswith(extension)]
        file_path = os.path.join(folder_path, f"{today_yyyymmdd}{base_name}{extension}")

        # 파일이 존재하는지 확인
        file_exists = os.path.isfile(file_path)
        try:
            # CSV 파일 저장
            with open(file_path, "a", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(columns)
                writer.writerows(data)
            print(f"CSV 저장 완료: {file_path}")
        except Exception as e:
            log_msg(f"CSV Write Error: {e}")

# DRIVER 연결 함수
def setup_driver(headless=False):
    options = uc.ChromeOptions()

    #headless 모드 = 실행시 크롬 실행 안하고 동작
    if headless:
        options.add_argument("--headless=new")

    random_dir = f"C:\\temp\\{PROGRAM_ID}_{uuid.uuid4()}"
    options.add_argument(f"--user-data-dir={random_dir}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    options.add_argument('--disable-popup-blocking')
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--start-maximized")
    options.page_load_strategy = 'eager'

    try:
        detected_version = None
        try:
            version_string = ChromeDriverManager(chrome_type=ChromeType.GOOGLE).driver.get_browser_version_from_os()
            detected_version = int(version_string.split('.')[0])
            log_msg(f"OS 설치 크롬 버전 감지됨: {detected_version}")
        except Exception as e:
            log_msg(f"크롬 버전 감지 실패(자동으로 진행): {e}")
            detected_version = None

        driver = uc.Chrome(
            options=options,
            use_subprocess=True,
            driver_executable_path=None,
            version_main=detected_version
        )

        driver.my_temp_dir = random_dir
        driver.program_id = PROGRAM_ID  # ← 추가
        time.sleep(2)
        return driver

    except Exception as e:
        log_msg(f"드라이버 초기화 실패: {e}")
        if os.path.exists(random_dir):
            try:
                shutil.rmtree(random_dir, ignore_errors=True)
            except:
                pass
        raise e

def remove_readonly(func, path, excinfo):
    """파일 삭제 시 권한 에러 해결을 위한 헬퍼 함수"""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except:
        pass

def force_close_driver(driver):
    if not driver:
        return

    temp_dir = getattr(driver, 'my_temp_dir', None)
    program_id = getattr(driver, 'program_id', None)

    driver_pid = None
    browser_pid = None

    # PID 먼저 수집 (quit 전에!)
    try:
        if driver.service and driver.service.process:
            driver_pid = driver.service.process.pid
        if hasattr(driver, 'browser_pid'):
            browser_pid = driver.browser_pid
    except:
        pass

    # 정상 종료 시도
    try:
        # 열린 탭 정리
        try:
            while len(driver.window_handles) > 1:
                driver.switch_to.window(driver.window_handles[-1])
                driver.close()
            driver.switch_to.window(driver.window_handles[0])
        except:
            pass

        driver.quit()
        time.sleep(2)
    except:
        pass

    # 강제 종료 (자기 PID만)
    try:
        if driver_pid:
            result = subprocess.run(
                f"taskkill /F /T /PID {driver_pid}",
                shell=True,
                capture_output=True,
                timeout=10
            )
        if browser_pid:
            subprocess.run(
                f"taskkill /F /T /PID {browser_pid}",
                shell=True,
                capture_output=True,
                timeout=10
            )
    except Exception as e:
        log_msg(f"프로세스 킬 중 에러: {e}")

    # 자기 임시 폴더만 삭제
    if temp_dir and os.path.exists(temp_dir):
        # 폴더명 검증 (안전장치)
        if program_id and program_id in os.path.basename(temp_dir):
            time.sleep(2)

            for i in range(10):  # 재시도 10회
                try:
                    shutil.rmtree(temp_dir, onerror=remove_readonly)
                    log_msg(f"임시 폴더 삭제 성공: {temp_dir}")
                    break
                except PermissionError:
                    time.sleep(2)
                except Exception as e:
                    if i == 9:
                        log_msg(f"폴더 삭제 실패: {e}")
                    break

            # 최종 실패 시
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)

    # 메모리 정리
    try:
        gc.collect()
    except:
        pass

def scrape_sbt_selenium(keyword, items_per_page=20):
    global conn

    # URL 정의
    base_url = f"https://www.sbtjapan.com/used-cars/search?is_new_available=3&s=-created_at&inventory_location=50&show_numbers=20"

    # 1. 전체 페이지 수 계산
    log_msg("전체 페이지 수 계산 시작...")
    total_pages = 1
    try:
        temp_driver = setup_driver(headless=False)  # SBT는 헤드리스 탐지가 심할 수 있어 False 권장
        temp_driver.get(base_url)
        time.sleep(4)

        # 쿠키 동의
        try:
            WebDriverWait(temp_driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button#cookie-accept"))).click()
        except:
            pass

        try:
            all_count_elem = temp_driver.find_element(By.CSS_SELECTOR,
                                                      ".search-result__result-number-block > .search-result__result-number")
            all_count = int(all_count_elem.text.replace(",", ""))
            total_pages = (all_count // items_per_page) + 1
            log_msg(f"총 차량 수: {all_count}, 총 페이지: {total_pages}")
        except:
            log_msg("페이지 수 계산 실패, 기본값 1로 설정")
        finally:
            force_close_driver(temp_driver)
    except Exception as e:
        log_msg(f"초기화 단계 에러: {e}")
        return

    # 2. 배치 단위 크롤링
    for start_chunk in range(1, total_pages + 1, BATCH_SIZE):
        end_chunk = min(start_chunk + BATCH_SIZE, total_pages + 1)
        log_msg(f"\n>>> 배치 시작: {start_chunk} ~ {end_chunk - 1} 페이지")

        driver = None
        # [수정] 재시도 로직 추가
        for attempt in range(3):
            try:
                driver = setup_driver(headless=False)
                check_db_connection(conn)
                break
            except Exception as e:
                log_msg(f"드라이버 시작 실패({attempt + 1}/3): {e}")
                time.sleep(5)
                if driver: force_close_driver(driver)

        if not driver: continue

        try:
            check_db_connection(conn)

            # --- 페이지 루프 ---
            for page in range(start_chunk, end_chunk):
                log_msg(f"--- Page {page} 처리 중 ---")

                car_info = []
                car_opt = []
                car_img = []
                chk_col = []

                try:
                    url = f'{base_url}&page={page}'
                    driver.get(url)
                    time.sleep(random.uniform(2.0, 3.5))

                    # 쿠키 동의 (매번 뜰 수 있음)
                    try:
                        driver.find_element(By.CSS_SELECTOR, "button#cookie-accept").click()
                    except:
                        pass

                    # 리스트 아이템 가져오기
                    try:
                        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR,
                                                                                        ".search-result__list-inner > .search-result__list > .search-result__item")))
                        items = driver.find_elements(By.CSS_SELECTOR,
                                                     ".search-result__list-inner > .search-result__list > .search-result__item")
                    except:
                        log_msg("매물이 없거나 로딩 실패")
                        continue

                    success_count = 0
                    fail_count = 0

                    # --- 아이템 루프 ---
                    # 리스트를 순회하며 클릭 -> 새 탭 -> 수집 -> 닫기 방식을 사용 (back() 대신)
                    for idx in range(len(items)):
                        try:
                            log_msg(f"   [{idx + 1}/{len(items)}] 차량 처리 중...")
                            max_stale_retries = 3
                            item = None

                            for retry in range(max_stale_retries):
                                try:
                                    # 스크롤 후 대기 (화면에 보이게)
                                    driver.execute_script("window.scrollTo(0, 0);")  # 상단으로
                                    time.sleep(0.5)

                                    items = driver.find_elements(By.CSS_SELECTOR,
                                                                 ".search-result__list-inner > .search-result__list > .search-result__item")
                                    if idx >= len(items):
                                        log_msg(f" 인덱스 초과 (idx={idx}, len={len(items)})")
                                        break

                                    item = items[idx]

                                    # 해당 아이템으로 스크롤
                                    driver.execute_script(
                                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", item)
                                    time.sleep(1)

                                    break  # 성공하면 탈출

                                except StaleElementReferenceException:
                                    if retry < max_stale_retries - 1:
                                        log_msg(f" Stale Element 재시도 ({retry + 1}/{max_stale_retries})")
                                        time.sleep(1.5)
                                    else:
                                        raise

                            if not item:
                                fail_count += 1
                                continue

                            # 상세 페이지 진입 (재시도 로직)
                            detail_opened = False
                            for click_retry in range(3):
                                try:
                                    target = item.find_element(By.CSS_SELECTOR,
                                                               ".card-product__wrap > .card-product__image > img")
                                    driver.execute_script("arguments[0].click();", target)
                                    time.sleep(random.uniform(3.0, 4.5))  # 2.0~3.0 → 3.0~4.5

                                    detail_opened = True
                                    break

                                except Exception as e:
                                    if click_retry < 2:
                                        log_msg(f" 클릭 재시도 ({click_retry + 1}/3)")
                                        time.sleep(2)
                                    else:
                                        log_msg(f" 클릭 최종 실패: {e}")

                            if not detail_opened:
                                fail_count += 1
                                continue

                            # 에러 페이지 체크 (판매 완료 등)
                            try:
                                if driver.find_elements(By.CSS_SELECTOR, ".error__head"):
                                    log_msg("판매 완료된 차량")
                                    if len(driver.window_handles) > 1:
                                        driver.close()
                                        driver.switch_to.window(driver.window_handles[0])
                                    else:
                                        driver.back()  # 같은 탭이면 뒤로가기
                                    time.sleep(random.uniform(2.0, 3.0))
                                    continue
                            except:
                                pass

                            # 새 탭 전환 확인
                            if len(driver.window_handles) > 1:
                                driver.switch_to.window(driver.window_handles[-1])
                                time.sleep(random.uniform(1.5, 2.5))

                            # === 상세 데이터 수집 ===
                            arr_car_info = ["SBT"]

                            # ID NO
                            try:
                                id_no = driver.find_element(By.CSS_SELECTOR,
                                                            ".product-detail__identification > .product-detail__id > .product-detail__id-number").text
                                print(id_no)
                            except:
                                # ID를 못 찾으면 수집 불가 -> 탭 닫고 복귀
                                if len(driver.window_handles) > 1: driver.close()
                                driver.switch_to.window(driver.window_handles[0])
                                continue

                            arr_car_info.append(id_no)

                            # DB 중복 체크
                            sel_result = select_info_data(conn, id_no, "SBT")
                            chk_col.append([id_no, sel_result])

                            # 초기화
                            arr_car_opt = [id_no]
                            arr_car_img = [id_no]

                            # 제조사 및 모델
                            try:
                                detail_name = driver.find_element(By.CSS_SELECTOR,
                                                                  "div.product-detail__name-inner > .product-detail__name").get_attribute(
                                    "innerText")
                            except:
                                detail_name = ""

                            try:
                                # 정보 블록 가져오기
                                detail_items2 = driver.find_elements(By.CSS_SELECTOR,
                                                                     ".product-detail__info-inner > .product-detail__info-block > ul > li.product-detail__info-item > div.product-detail__info-value")
                                arr_detail_items2 = [x.text for x in detail_items2]
                                make = arr_detail_items2[0] if len(arr_detail_items2) > 0 else ""
                            except:
                                make = ""
                                arr_detail_items2 = []

                            arr_car_info.append(make)
                            print("모델 명 : " +make)
                            arr_car_info.append(detail_name)
                            print("차명 : " + detail_name)

                            # 이미지 (최대 20개)
                            try:
                                img_items = driver.find_elements(By.CSS_SELECTOR,
                                                                 ".product-detail__thumbnails-list > .swiper-wrapper > .swiper-slide img")
                                for img in img_items[:20]:
                                    try:
                                        src = img.get_attribute("src")
                                        src = convert_to_short_url(src)
                                        arr_car_img.append(src)
                                        print(src)
                                    except:
                                        arr_car_img.append("")
                            except:
                                pass
                            while len(arr_car_img) < 21: arr_car_img.append("")

                            # 가격
                            try:
                                detail_price = driver.find_element(By.CSS_SELECTOR,
                                                                   "div.product-detail__place-inner > .product-detail__place-wrap > .product-detail__place-block").text
                            except:
                                try:
                                    detail_price = driver.find_element(By.CSS_SELECTOR,
                                                                       ".product-detail__base-price-range").text
                                except:
                                    detail_price = ""
                            arr_car_info.append(detail_price)
                            print("가격 : " + detail_price)

                            # 기타 고정값
                            arr_car_info.append("")  # Drive type placeholder (will fill later)
                            arr_car_info.append("Sale")  # Status
                            arr_car_info.append("RHD")  # Steering

                            # CAR NO (Empty)
                            arr_car_info.append("")

                            # Year
                            try:
                                arr_car_info.append(detail_name[0:4])
                            except:
                                arr_car_info.append("")

                            # 상세 스펙 (Mileage, Engine, Fuel, Trans etc)
                            arr_detail_items = []
                            try:
                                status_vals = driver.find_elements(By.CSS_SELECTOR,
                                                                   ".product-detail__status-area > div > .product-detail__status-value")
                                arr_detail_items = [x.text for x in status_vals]
                            except:
                                pass
                            while len(arr_detail_items) < 8: arr_detail_items.append("")

                            # Mapping (순서 주의: Mileage, Fuel, Trans, None, Type, CC, Color, City, Seats, Location, Door)
                            arr_car_info.append(arr_detail_items[0])  # Mileage
                            print(arr_detail_items[0])
                            arr_car_info.append(arr_detail_items[5])  # Fuel
                            print(arr_detail_items[5])
                            arr_car_info.append(arr_detail_items[2])  # Trans
                            print(arr_detail_items[2])
                            arr_car_info.append("")  # None

                            try:
                                arr_car_info.append(arr_detail_items2[3])  # Product Type
                                print(arr_detail_items2[3])
                            except:
                                arr_car_info.append("")

                            arr_car_info.append(arr_detail_items[1])  # Engine Power (CC)
                            print(arr_detail_items[1])

                            try:
                                arr_car_info.append(arr_detail_items2[2])  # Color
                                print(arr_detail_items2[2])
                            except:
                                arr_car_info.append("")

                            arr_car_info.append("")  # City
                            arr_car_info.append(arr_detail_items[7])  # Seats
                            print(arr_detail_items[7])
                            arr_car_info.append("ThaiLand")  # Location
                            arr_car_info.append(arr_detail_items[6])  # Doors
                            print(arr_detail_items[6])

                            # Drive Type Update (Index 5)
                            arr_car_info[5] = arr_detail_items[3]
                            print(arr_detail_items[3])

                            # 옵션 (최대 60개)
                            try:
                                opts = driver.find_elements(By.CSS_SELECTOR, ".product-detail__option-item.-available")
                                for opt in opts:
                                    try:
                                        opt_value = opt.text.split('\n')[0].strip()
                                        arr_car_opt.append(opt.text.split('\n')[0].strip())
                                        print("옵션 : " + opt_value)
                                    except:
                                        pass
                            except:
                                pass
                            while len(arr_car_opt) < 61: arr_car_opt.append("")

                            # 차대번호 (없음)
                            arr_car_info.append("")  # Chassis No

                            # 길이/너비/높이 파싱
                            l, w, h = 0, 0, 0
                            try:
                                if len(arr_detail_items2) > 6:
                                    dims = arr_detail_items2[6].split("×")
                                    l = int(float(dims[0].replace("m", "")) * 1000)
                                    print(l)
                                    w = int(float(dims[1].replace("m", "")) * 1000)
                                    print(w)
                                    h = int(float(dims[2].replace("m", "")) * 1000)
                                    print(h)
                            except:
                                pass
                            arr_car_info.extend([l, w, h])
                            time.sleep(random.uniform(1.0, 1.5))

                            try:
                                if len(driver.window_handles) > 1:
                                    driver.close()
                                    driver.switch_to.window(driver.window_handles[0])
                                else:
                                    driver.back()

                                time.sleep(random.uniform(2.5, 3.5))  # 중요!

                            except Exception as e:
                                log_msg(f" 탭 닫기 중 에러: {e}")
                                try:
                                    driver.switch_to.window(driver.window_handles[0])
                                    time.sleep(2)
                                except:
                                    pass

                            # 리스트에 추가
                            car_info.append(arr_car_info)
                            car_opt.append(arr_car_opt)
                            car_img.append(arr_car_img)

                            success_count += 1
                            print(f"수집 완료: {id_no} - {detail_name}")

                        except Exception as e:
                            log_msg(f" 차량 개별 에러 (idx={idx}): {e}")
                            fail_count += 1

                            # 탭 정리
                            try:
                                while len(driver.window_handles) > 1:
                                    driver.switch_to.window(driver.window_handles[-1])
                                    driver.close()
                                driver.switch_to.window(driver.window_handles[0])
                                time.sleep(2)
                            except:
                                pass
                            continue

                    log_msg(f"   페이지 크롤링 완료: 성공 {success_count}건, 실패 {fail_count}건")

                    # --- 한 페이지 끝날 때마다 저장 ---
                    if car_info:
                        rate = get_exchange_rate()
                        log_msg(f"페이지 {page} 저장 중... ({len(car_info)}건)")
                        db_insert(conn, car_info, car_opt, car_img, chk_col, rate)
                        excel_insert_data(car_info, car_opt, car_img, chk_col, rate)

                except Exception as e:
                    log_msg(f"페이지 {page} 전체 에러: {traceback.format_exc()}")
                    # 브라우저 상태 초기화
                    while len(driver.window_handles) > 1:
                        driver.switch_to.window(driver.window_handles[-1])
                        driver.close()
                    driver.switch_to.window(driver.window_handles[0])

        except Exception as e:
            log_msg(f"드라이버/네트워크 치명적 에러: {e}")
            time.sleep(60)

        finally:
            # 배치 종료 후 드라이버 강제 종료
            if driver:
                force_close_driver(driver)
                time.sleep(3)
                log_msg("배치 종료: 드라이버 메모리 정리 완료")
            time.sleep(10)


# ==========================================
# 4. 메인 실행부
# ==========================================
if __name__ == "__main__":
    multiprocessing.freeze_support()

    cleanup_temp_folders()

    conn = None
    try:
        conn = dbconncet()
        if conn:
            log_msg("DB 연결 성공. SBT 크롤링 시작합니다.")
            scrape_sbt_selenium("", items_per_page=20)
        else:
            log_msg("DB 연결 실패로 종료합니다.")
    except KeyboardInterrupt:
        log_msg("사용자 중단")
    except Exception as e:
        log_msg(f"알 수 없는 에러: {e}")
    finally:
        if conn: conn.close()
        print("전체 수집 완료")
        input("아무 키나 눌러 종료...")

