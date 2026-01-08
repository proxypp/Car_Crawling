import os
import requests
from selenium.common import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import quote_plus
import csv
import pymysql
import undetected_chromedriver as uc
from fake_useragent import UserAgent
from selenium.webdriver.support import expected_conditions as EC
import datetime
from googletrans import Translator

# DB CONNECT 함수
def dbconncet():
    conn = pymysql.connect(host='192.168.100.67', user='root', password='!@#$swit5678', port=3306, db='HUB_ONE',
                           charset='utf8')
    return conn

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

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col):
    ### info 저장.
    try:
        insert_info_data(conn, car_info, chk_col)
    except Exception as e:
        pass

    ### opt 저장.
    try:
        insert_opt_data(conn, car_opt, chk_col)
    except Exception as e:
        pass

    ### img 저장.
    try:
        insert_img_data(conn, car_img, chk_col)
    except Exception as e:
        pass

# DB INFO INSERT 함수
def insert_info_data(conn, car_info, chk_cols):
    cur = conn.cursor()
    id_no = ""
    make = ""
    model = ""
    price = ""
    car_no = ""
    model_year = ""
    status = ""
    vehicle_type = ""
    fuel_type = ""
    drive_type = ""
    engine_power = ""
    transmission = ""
    steering = ""
    color = ""
    mileage = ""
    location = ""
    city = ""
    seats = ""
    doors = ""
    lien = ""
    site = ""
    Chassis_No_info = ""
    Length_info = ""
    Width_info = ""
    Height_info = ""

    for ind, row in enumerate(car_info):
        ### 차량 정보 저장.
        try:
            site = row[0]
            id_no = row[1]
            now = datetime.datetime.now()
            if chk_cols[ind][1] in 'O':
                #car_info update
                try:
                    sql = "UPDATE CAR_INFO SET UPD_DT = %s WHERE id = %s"
                    cur.execute(sql, [now, id_no])
                    conn.commit()
                except:
                    pass
            elif chk_cols[ind][1] in 'X':
                try:
                    make = row[2]
                    model = row[3]
                    price = row[4]
                    car_no = row[8]
                    model_year = row[9]
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[11]
                    drive_type = row[5]
                    engine_power = row[15]
                    transmission = row[12]
                    steering = row[7]
                    color = row[16]
                    mileage = row[10]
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
                    sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cur.execute(sql, [site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now, Chassis_No_info, Length_info, Width_info, Height_info])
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
def excel_insert_data(car_info, car_opt, car_img, chk_col):
    ### csv 파일로 저장.
    folder_path = r"C:\car_data"
    os.makedirs(folder_path, exist_ok=True)

    today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
    base_name = "_SBT"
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
                arr.append(row[20])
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
                arr.append(row[4])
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

    # 기존 kb 파일 리스트
    existing_files = [f for f in os.listdir(folder_path) if f.startswith(base_name) and f.endswith(extension)]
    file_path = os.path.join(folder_path, f"{today_yyyymmdd}{base_name}{extension}")

    # 파일이 존재하는지 확인
    file_exists = os.path.isfile(file_path)

    # CSV 파일 저장
    with open(file_path, "a", newline="",  encoding="utf-8-sig") as f:
             writer = csv.writer(f)
             if not file_exists:
                 writer.writerow(columns)
             writer.writerows(data)

    print(f"CSV 저장 완료: {file_path}")

# DRIVER 연결 함수
def setup_driver(headless=False):
    options = uc.ChromeOptions()

    #headless 모드 = 실행시 크롬 실행 안하고 동작
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    options.add_argument('--disable-popup-blocking')
    options.add_argument('--remote-debugging-port=9222')
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--start-maximized")

    # user_agent 정보
    options.add_argument(f'user-agent={UserAgent}')

    driver = uc.Chrome(options=options)
    return driver

# 3. 차 가격 함수
def encar_price(driver):
    try:
        detail_price = driver.find_element(By.CSS_SELECTOR, ".DetailLeadCase_price__tfeps").text
    except:
        detail_price = ""
    return detail_price

def scrape_encar_selenium(keyword, max_pages=1, items_per_page=20):
    driver = setup_driver(headless=False)
    wait = WebDriverWait(driver, 3)

    ### car_info 배열 선언
    car_info = []
    ### car_opt 배열 선언
    car_opt = []
    ### car_img 배열 선언
    car_img = []
    ### 중복 확인용 배열 선언
    chk_col = []

    try:
        # 검색어 입력
        kw = quote_plus(keyword)

        # 주소 값 입력
        try:
            base_url = f"https://www.sbtjapan.com/used-cars/search?is_new_available=3&s=-created_at&inventory_location=50&show_numbers=20"
            driver.get(base_url)
        except:
            print("오류로 인해 차량 조회 없이 종료")
            exit(1)

        time.sleep(2)
        print("시작 시간 : " + time.strftime('%Y.%m.%d - %H:%M:%S'))

        # 전체 차량 수 검색
        all_count = driver.find_element(By.CSS_SELECTOR, ".search-result__result-number-block > .search-result__result-number")
        all_count = all_count.text
        all_count = all_count.replace(",", "")
        all_count = int(all_count) // items_per_page
        print(all_count)

        COOKIE_ACCEPT_SELECTOR = "button#cookie-accept"

        try:
            # 10초 동안 쿠키 동의 버튼이 나타날 때까지 기다립니다.
            cookie_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, COOKIE_ACCEPT_SELECTOR))
            )

            # 버튼을 찾으면 클릭하여 닫습니다.
            cookie_button.click()

        except Exception as e:
            # 다른 예외 발생 시 처리 (예: 이미 클릭된 경우 등)
            print(e)
            pass

        # 주소 값 조회(max_pages = 검색 페이지, items_per_page = 검색 페이지별 차량 수)
        for page in range(1, all_count + 1):
            url = f'{base_url}&page={page}'
            driver.get(url)
            print("page : " + str(page))

            # 봇 예방용 세션
            session = requests.Session()
            response = session.get(url)

            time.sleep(2)

            # 일반 검색 매물 리스트
            items = driver.find_elements(By.CSS_SELECTOR, ".search-result__list-inner > .search-result__list > .search-result__item")

            ### 반복문 시작
            for idx, item in enumerate(items[:items_per_page]):
                ### csv 파일 저장용 배열 선언
                chk_arr = []
                ### car_info 배열 선언
                arr_car_info = []
                ### car_opt 배열 선언
                arr_car_opt = []
                ### car_img 배열 선언
                arr_car_img = []
                Chassis_No = ""

                # 일반 검색 매물 리스트를 찾는 셀렉터 정의 (재사용을 위해)
                ITEM_SELECTOR = ".search-result__list-inner > .search-result__list > .search-result__item"
                TARGET_CLICK_SELECTOR = ".card-product__wrap > .card-product__image > img"

                # 검색 페이지별 차량을 순차적으로 클릭
                try:
                    ### 1번 방법
                    # item.find_element(By.CSS_SELECTOR, ".card-product__wrap > .card-product__image > img").click()
                    
                    ### 2번 방법
                    # target = WebDriverWait(driver, 10).until(
                    #     EC.element_to_be_clickable((By.CSS_SELECTOR, ".owl-item.active > .item"))
                    # )
                    # driver.execute_script("arguments[0].scrollIntoView(true);", target)
                    # time.sleep(0.3)  # transition 시간 고려
                    # target.click()
                    
                    ### 3번 방법
                    # target = item.find_element(By.CSS_SELECTOR, ".card-product__wrap > .card-product__image > img")
                    # driver.execute_script("arguments[0].click();", target)

                    # 1. 요소를 찾기 직전에 항상 대기
                    # 명시적 대기 시작
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ITEM_SELECTOR))  # 이제 EC가 정의되어 오류가 나지 않습니다.
                    )

                    # ... (이후 차량 리스트를 찾고 순회하는 코드)
                    items = driver.find_elements(By.CSS_SELECTOR, ITEM_SELECTOR)

                    if idx >= len(items):
                        break

                    item = items[idx]

                    # 3. 클릭할 요소를 i번째 아이템 내에서 찾음
                    target = item.find_element(By.CSS_SELECTOR, TARGET_CLICK_SELECTOR)

                    # 4. 클릭 수행 (상세 페이지로 이동)
                    driver.execute_script("arguments[0].click();", target)
                    print(f"{idx + 1}번째 차량 클릭 성공. 상세 페이지로 이동.")

                except Exception as e:
                    print(e)
                    print("봇 조회로 인해 넘어감")
                    time.sleep(3)
                    continue

                ### 1. 사이트
                time.sleep(2)

                ### 이미 팔렸을 경우 다음으로 이동.
                try:
                    driver.find_element(By.CSS_SELECTOR, "body > div > div.layout__main.main > div > div > div > section > div > .error")
                    error = driver.find_element(By.CSS_SELECTOR, ".error__head").text
                    print(error)
                    try:
                        # 상세 페이지 탭 닫기
                        if driver.current_window_handle == driver.window_handles[0]:
                            print("현재 탭은 첫 번째 탭입니다.")
                        else:
                            driver.close()

                        # 원래 탭으로 driver 변경
                        driver.switch_to.window(driver.window_handles[0])
                    except:
                        continue
                    continue
                except Exception as e:
                    pass

                # 차량 상세 페이지로 driver 변경
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                # 리스트 추가
                arr_car_info.append("SBT")

                ### 2. 고유 번호 조회
                id_no = ""
                try:
                    id_no = driver.find_element(By.CSS_SELECTOR, ".product-detail__identification > .product-detail__id > .product-detail__id-number")
                    id_no = id_no.text
                except Exception as e:
                    id_no  = ""
                    continue

                # 리스트 추가
                arr_car_info.append(id_no)
                arr_car_opt.append(id_no)
                arr_car_img.append(id_no)

                ##### DB id_no 체크용 배열
                chk_arr.append(id_no)

                ### 고유 번호가 저장 되어 있는지 확인
                try:
                    sel_result = select_info_data(conn, id_no, "SBT")
                    chk_arr.append(sel_result)
                except Exception as e:
                    print(e)
                    continue

                ### 중복 배열에 저장.
                chk_col.append(chk_arr)

                ### 3. KB 제조사 조회
                make = ""
                detail_name = ""
                try:
                    detail_name = driver.find_element(By.CSS_SELECTOR, "div.product-detail__name-inner > .product-detail__name").get_attribute("innerText")
                    print("2. 차명 : " + detail_name)
                except Exception as e:
                    detail_name = ""

                make = ""
                detail_items2 = ""
                arr_detail_items2 = []
                try:
                    #make = driver.find_element(By.CSS_SELECTOR, "body > div.layout.page--home > div.layout__main.main > div.main__inner > div.layout__main.main > div > section:nth-child(3) > div > div > div > div.product-detail__info-inner > div:nth-child(2) > ul > li:nth-child(1) > div.product-detail__info-value").text
                    detail_items2 = driver.find_elements(By.CSS_SELECTOR, "body > div.layout.page--home > div.layout__main.main > div.main__inner > div.layout__main.main > div > section:nth-child(2) > div > div > div > div.product-detail__info-inner > .product-detail__info-block > ul > li.product-detail__info-item > div.product-detail__info-value")
                    for ind, detail_item in enumerate(detail_items2[:8]):
                        # 차량 상세 정보
                        detail_info = detail_item.text
                        #### 상세 정보 출력 위치
                        print(detail_info)
                        # 리스트 추가
                        arr_detail_items2.append(detail_info)

                    make = detail_items2[0].text
                    print("1. 제조사 : " + make)
                except Exception as e:
                    make = ""
                    print("1. 제조사 : " + make)

                # 리스트 추가
                arr_car_info.append(make)

                # 리스트 추가
                arr_car_info.append(detail_name)

                ### 이미지 데이터 출력
                src = ""
                try:
                    img_items = driver.find_elements(By.CSS_SELECTOR, ".product-detail__thumbnails-list > .swiper-wrapper > .swiper-slide")
                    for ind, img_item in enumerate(img_items[:19]):
                        img = img_item.find_element(By.CSS_SELECTOR, "img")
                        try:
                            src = img.get_attribute("src")
                        except:
                            src = ""

                        # 리스트 추가
                        print(src)
                        arr_car_img.append(src)
                except:
                    for i in range(0, 20):
                        # 리스트 추가
                        print(src)
                        arr_car_img.append(src)
                    pass

                ### 5. 가격 조회
                try:
                    detail_price = driver.find_element(By.CSS_SELECTOR, "div.product-detail__place-inner > .product-detail__place-wrap > .product-detail__place-block").text
                    print("2. 가격 : " + detail_price)
                    # 컬럼명 추가
                except Exception as e:
                    try:
                        detail_price = driver.find_element(By.CSS_SELECTOR, "div.product-detail__place-inner > .product-detail__place-wrap > .product-detail__base-price-range").text
                        print("2. 가격 : " + detail_price)
                    except:
                        detail_price = ""
                        pass

                # 리스트 추가
                arr_car_info.append(detail_price)

                ###
                drive_type = ""
                # 리스트 추가
                arr_car_info.append(drive_type)

                ### 7. 판매 이력
                # 리스트 추가
                arr_car_info.append("Sale")

                ### 8. STEERING
                STEERING = "RHD"

                # 리스트 추가
                arr_car_info.append(STEERING)

                detail_items = ""
                arr_detail_items = []
                ### 9. 차량 상세 정보 조회
                try:
                    detail_items = driver.find_elements(By.CSS_SELECTOR,
                                                        ".product-detail__status-area > div > .product-detail__status-value")
                    for ind, detail_item in enumerate(detail_items[:8]):
                        # 차량 상세 정보
                        detail_info = detail_item.text
                        #### 상세 정보 출력 위치
                        print(detail_info)
                        # 리스트 추가
                        arr_detail_items.append(detail_info)
                except:
                    for i in range(0, 8):
                        # 리스트 추가
                        arr_detail_items.append("")
                    pass

                ## 차량 번호판 정보 없음
                arr_car_info.append("")

                ## 연식
                try:
                    arr_car_info.append(detail_name[0:4])
                except:
                    arr_car_info.append("")
                    pass

                ## 마일리지
                try:
                    arr_car_info.append(arr_detail_items[0])
                except:
                    arr_car_info.append("")
                    pass

                ## 연료
                try:
                    arr_car_info.append(arr_detail_items[5])
                except:
                    arr_car_info.append("")
                    pass

                ## Transmission
                try:
                    arr_car_info.append(arr_detail_items[2])
                except:
                    arr_car_info.append("")
                    pass

                ## 정보없음.
                arr_car_info.append("")

                ## Products Type
                try:
                    arr_car_info.append(arr_detail_items2[3])
                except:
                    arr_car_info.append("")
                    pass

                ## engine_power
                try:
                    arr_car_info.append(arr_detail_items[1])
                except:
                    arr_car_info.append("")
                    pass

                ## Color
                try:
                    arr_car_info.append(arr_detail_items2[2])
                except:
                    arr_car_info.append("")
                    pass

                ## city.
                arr_car_info.append("")

                ## seats.
                try:
                    arr_car_info.append(arr_detail_items[7])
                except:
                    arr_car_info.append("")
                    pass

                ### 10. Location
                LOCATION = "ThaiLand"
                arr_car_info.append(LOCATION)

                ### 11. Door
                try:
                    arr_car_info.append(arr_detail_items[6])
                except:
                    arr_car_info.append("")
                    pass

                ## drive_type 입력
                try:
                    arr_car_info[5] = arr_detail_items[3]
                except:
                    arr_car_info[5] = ""
                    pass

                ### 12. 차량 옵션 (옵션 수 60) 가정
                try:
                    option_items = driver.find_elements(By.CSS_SELECTOR, ".product-detail__option-inner > .product-detail__option-wrap > div.product-detail__option-block.-js-accordion-inner > .product-detail__option-content.-js-accordion-slider > .product-detail__option-list > div.product-detail__option-item.-available")
                    for ind, option_item in enumerate(option_items):
                        # 옵션 상세 정보
                        try:
                            option_value = option_item.text
                            #### 옵션 정보 출력 위치
                            print("옵션 : " + option_value)

                            # 리스트 추가
                            arr_car_opt.append(option_value)
                        except:
                            pass

                    # 옵션 수 60개로 만들기
                    for i in range(len(arr_car_opt), 61):
                        # 리스트 추가
                        arr_car_opt.append("")
                except:
                    # 옵션 수 60개로 만들기
                    for i in range(0, 60):
                        #리스트 추가
                        arr_car_opt.append("")
                    pass

                ### 13. 차대 번호 조회
                Chassis_No = ""
                print("차대 번호 :" + Chassis_No)
                
                ## 차량 길이 값 가져오기
                arr_temp_data = ""
                try:
                    arr_temp = arr_detail_items2[6]
                    arr_temp_data = arr_temp.split("×")
                except:
                    arr_temp = ""

                # 끝난 후 driver 원래대로 변경
                driver.back()

                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                # 차대 번호 추가
                arr_car_info.append(Chassis_No)

                length = 0
                try:
                    length_arr = arr_temp_data[0].split("m")
                    length = int(float(length_arr[0]) * 1000)
                except:
                    length = 0
                    pass

                width = ""
                try:
                    width_arr = arr_temp_data[1].split("m")
                    width = int(float(width_arr[0]) * 1000)
                except:
                    width = "0"
                    pass

                height = ""
                try:
                    height_arr = arr_temp_data[2].split("m")
                    height = int(float(height_arr[0]) * 1000)
                except:
                    height = "0"
                    pass

                # Length 추가
                arr_car_info.append(length)
                # Width 추가
                arr_car_info.append(width)
                # Height 추가
                arr_car_info.append(height)

                # 봇 탐지 우회용
                time.sleep(random.uniform(1, 2.2))  # 랜덤 대기

                try:
                    # 상세 페이지 탭 닫기
                    if driver.current_window_handle == driver.window_handles[0]:
                        print("현재 탭은 첫 번째 탭입니다.")
                    else:
                        driver.close()

                    # 원래 탭으로 driver 변경
                    driver.switch_to.window(driver.window_handles[0])
                except:
                    pass

                #car_info 리스트 추가
                car_info.append(arr_car_info)
                car_opt.append(arr_car_opt)
                car_img.append(arr_car_img)

                #20건부터 excel 파일 생성 및 DB 저장.
                if len(car_info) >= 20:
                    try:
                        ## DB 저장.
                        db_insert(conn, car_info, car_opt, car_img, chk_col)

                        ## 엑셀 저장.
                        excel_insert_data(car_info, car_opt, car_img, chk_col)

                        # car_info 초기화
                        car_info = []
                        # car_opt 초기화
                        car_opt = []
                        # car_img 초기화
                        car_img = []
                        chk_col = []
                    except:
                        pass

    except:
        print("종합 오류 확인")
        pass
    
    finally:
        print("종료 시간 : " + time.strftime('%Y.%m.%d - %H:%M:%S'))
        try:
            if len(car_info) > 0:
                ## DB 저장.
                db_insert(conn, car_info, car_opt, car_img, chk_col)

                ## 엑셀 저장.
                excel_insert_data(car_info, car_opt, car_img, chk_col)
        except:
            pass
            
        if driver:
            try:
                driver.quit()
            except Exception as e:
                # 로그만 남기고 무시
                print("driver.quit() 중 예외:", repr(e))


if __name__ == "__main__":
    try:
        conn = dbconncet()
        print('DB 연결완료')

    except pymysql.Error as e:
        print(f"연결실패: {e}")

    try:
        scrape_encar_selenium("", max_pages=1, items_per_page=20)
    except:
        pass

    # DB 연결 종료
    # conn.close()
