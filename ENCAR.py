import os
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service
import time, random
from urllib.parse import quote_plus
import csv
import pymysql
import datetime
import undetected_chromedriver as uc
from fake_useragent import UserAgent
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

# MODEL_ENG 가져오기
def select_info_data_excelOutData(conn, id_no, site):
    cur = conn.cursor(pymysql.cursors.DictCursor)
    sql = "SELECT MODEL_ENG FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s LIMIT 1"
    cur.execute(sql, (id_no,site,))

    # 결과 가져오기
    row = cur.fetchone()

    if row:
        # fetchone()은 튜플 형태 (value,)로 반환하므로 첫 번째 인덱스를 리턴합니다.
        return row["MODEL_ENG"]
    else:
        # 검색 결과가 없을 경우
        return ""

# 현재 환율 계산
def get_exchange_rate():
    # 무료 API 예시 (조금 지연될 수 있음)
    url = "https://open.er-api.com/v6/latest/JPY"
    response = requests.get(url).json()

    if response["result"] == "success":
        rate_to_krw = response["rates"]["KRW"]
        return rate_to_krw
    return None

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col):
    ### 엔카 info 저장.
    try:
        insert_info_data(conn, car_info, chk_col)
    except Exception as e:
        pass

    ### 엔카 opt 저장.
    try:
        insert_opt_data(conn, car_opt, chk_col)
    except Exception as e:
        pass

    ### 엔카 img 저장.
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
    model_eng = ""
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

    # 번역기 객체 생성
    translator = Translator()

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
                    model_eng = translator.translate(row[3], src='ko', dest='en')
                    model_eng = model_eng.text
                    price = row[4]
                    car_no = row[8]
                    model_year = row[9]
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[12]
                    drive_type = row[5]
                    engine_power = row[11]
                    transmission = row[13]
                    steering = row[7]
                    color = row[15]
                    mileage = row[10]
                    location = row[19]
                    city = row[16]
                    seats = row[17]
                    doors = row[20]
                    lien = row[18]
                    Chassis_No_info = row[21]
                    Length_info = row[22]
                    Width_info = row[23]
                    Height_info = row[24]

                    #car_info insert
                    sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT, MODEL_ENG) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cur.execute(sql, [site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now, Chassis_No_info, Length_info, Width_info, Height_info, model_eng])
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
def excel_insert_data(conns, car_info, car_opt, car_img, chk_col):
    ### csv 파일로 저장.
    folder_path = r"C:\car_data"
    os.makedirs(folder_path, exist_ok=True)
    today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
    base_name = "_ENCAR"
    extension = ".csv"
    columns = ["Stock Id", "Chassis No", "Maker", "Model", "Year", "Registration", "Products Type", "Mileage", "Engine Capacity (cc)", "Fuel", "Transmission", "Color", "Steering", "Seats", "Number of doors", "Drive Type", "Price", "Accessories", "Image", "Length", "Width", "Height"]

    # # 번역기 객체 생성
    # translator = Translator()

    # 현재 환율 가져오기
    rate = get_exchange_rate()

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

            CAR_YEAR = row[9].split("년")[0]
            CAR_YEAR = "20" + str(CAR_YEAR)
            CAR_MONTH = row[9].split("년")[1].split("월")[0]
            DATE = CAR_YEAR + CAR_MONTH
            DATE = DATE.replace(" ", "")
            MILEAGE = row[10].replace(",", "").replace("km", "")
            CC = row[11].replace(",", "").replace("cc", "")
            Seats = row[17].replace("인승", "")
            Price = row[4].replace("만원", "").replace(",", "")

            if rate:
                # 소수점 둘째자리까지 출력
                print(f"현재 엔화 환율: {rate:.2f}원")

                # 만원 당 엔화 계산 시에도 소수점 적용
                krw_amount = Price
                krw_amount = int(krw_amount)
                jpy_amount = round(float((krw_amount / rate) + 20), 2)
                print(jpy_amount)
                Price = jpy_amount
            else:
                print("환율 정보를 가져오지 못했습니다.")
                Price = "Ask"

            ### Model 영어 내역 가져오기
            model_name = select_info_data_excelOutData(conns, row[1], "Encar")
            if model_name == "":
                model_name = row[3]

            ## 데이터 순서대로 넣기
            # Stock Id
            arr.append(row[1])
            # Chassis No
            arr.append(row[21])
            # Maker
            arr.append(row[2])
            #Maker = translator.translate(row[2], src='ko', dest='en')
            #arr.append(Maker.text)

            # Model
            arr.append(model_name)
            #Model = translator.translate(row[3], src='ko', dest='en')
            #arr.append(Model.text)

            # Year
            arr.append(CAR_YEAR)
            # Registration
            arr.append(DATE)
            # Products Type
            arr.append(row[14])
            #ProductsType = translator.translate(row[14], src='ko', dest='en')
            #arr.append(ProductsType.text)

            # Mileage
            arr.append(MILEAGE)
            # Engine Capacity (cc)
            arr.append(CC)
            # Fuel
            arr.append(row[12])
            #Fuel = translator.translate(row[12], src='ko', dest='en')
            #arr.append(Fuel.text)

            # Transmission
            arr.append(row[13])
            #Transmission = translator.translate(row[13], src='ko', dest='en')
            #arr.append(Transmission.text)

            # Color
            arr.append(row[15])
            #Color = translator.translate(row[15], src='ko', dest='en')
            #arr.append(Color.text)

            # Steering
            arr.append(row[7])
            # Seats
            arr.append(Seats)
            # Number of doors
            arr.append(row[20])
            # drive type
            arr.append(row[5])
            # Price
            arr.append(Price)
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

            ### data row에 추가
            data.append(arr)

    # 기존 encar 파일 리스트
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
    # options.add_argument(
    # "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36")

    driver = uc.Chrome(options=options)
    # driver = uc.Chrome(options=options, incognito=True, use_subprocess=True, enable_cdp_events=False)
    return driver

# 2. 차명 함수
def encar_name(driver):
    try:
        detail_page = driver.find_element(By.CSS_SELECTOR, ".DetailSummary_tit_car__0OEVh").text
    except:
        detail_page = ""
    return detail_page

# 3. 차 가격 함수
def encar_price(driver):
    try:
        detail_price = driver.find_element(By.CSS_SELECTOR, ".DetailLeadCase_price__tfeps").text
    except:
        detail_price = ""
    return detail_price

def scrape_encar_selenium(keyword, max_pages=1, items_per_page=20):
    ### 현재 환율 가져오기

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
            base_url = f"https://www.encar.com/dc/dc_carsearchlist.do?carType=kor"
            driver.get(base_url)
        except:
            print("오류로 인해 차량 조회 없이 종료")
            exit(1)

        time.sleep(3)
        print("시작 시간 : " + time.strftime('%Y.%m.%d - %H:%M:%S'))

        # 전체 차량 수 검색
        all_count = driver.find_elements(By.CSS_SELECTOR, ".allcount > em")
        all_count = all_count[0].text
        all_count = all_count.replace(",", "")
        all_count = int(all_count) // items_per_page
        print(all_count)

        # 주소 값 조회(max_pages = 검색 페이지, items_per_page = 검색 페이지별 차량 수)
        for page in range(1, all_count + 1):
            #url 예시 : f'{base_url}#!{"action":"(And.Hidden.N._.CarType.Y.)", "toggle": {{}},"layer":"","sort":"ModifiedDate","page":1,"limit":{item_number},"searchKey":"","loginCheck":false}'
            url = f'{base_url}#!{{"action": "(And.Hidden.N._.CarType.Y.)", "toggle": {{}}, "layer": "", "sort": "ModifiedDate", "page": {page}, "limit": {items_per_page}}}'
            driver.get(url)
            print("page : " + str(page))

            # 봇 예방용 세션
            session = requests.Session()
            response = session.get(url)

            # 일반 검색 매물 리스트
            items = driver.find_elements(By.CSS_SELECTOR, "#sr_normal > tr")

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

                # 차대 번호 조회
                try:
                    item.find_element(By.CSS_SELECTOR, ".inf > .detail > .ins > a").click()
                    # 차량 상세 페이지로 driver 변경
                    new_tab = driver.window_handles[-1]
                    driver.switch_to.window(new_tab)
                    total_status = driver.find_element(By.XPATH, "//table[@class='ckst']//tr[4]/td[2]")
                    print(total_status.text)
                    Chassis_No = total_status.text

                    try:
                        # 상세 페이지 탭 닫기
                        if driver.current_window_handle == driver.window_handles[0]:
                            print("현재 탭은 첫 번째 탭입니다.")
                        else:
                            try:
                                driver.close()
                            except:
                                pass

                        # 원래 탭으로 driver 변경
                        driver.switch_to.window(driver.window_handles[0])
                    except:
                        pass

                except:
                    Chassis_No = ""
                    pass

                # 검색 페이지별 차량을 순차적으로 클릭
                try:
                    item.find_element(By.CSS_SELECTOR, ".inf > a").click()
                except Exception as e:
                    print("봇 조회로 인해 넘어감")
                    # 봇 탐지 우회용
                    time.sleep(random.uniform(1, 2.2))  # 랜덤 대기
                    continue

                ### 1. 엔카 사이트
                # 리스트 추가
                arr_car_info.append("Encar")

                ### 2. 엔카 고유 번호 조회
                id_no = ""
                try:
                    id_no = item.get_attribute("data-impression")
                    words = id_no.split("|")
                    id_no = words[0]
                    print(id_no)
                except:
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
                    sel_result = select_info_data(conn, id_no, "Encar")
                    chk_arr.append(sel_result)
                except Exception as e:
                    print(e)
                    continue

                ### 중복 배열에 저장.
                chk_col.append(chk_arr)

                ### 3. 엔카 제조사 조회
                make = ""
                try:
                    make = item.find_element(By.CSS_SELECTOR, ".cls > strong").text
                    print(make)
                except Exception as e:
                    make = ""

                # 리스트 추가
                arr_car_info.append(make)

                # 차량 상세 페이지로 driver 변경
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                ### 4. 차명 조회
                detail_name = ""
                try:
                    detail_name = encar_name(driver)
                    print("1. 차명 : " + detail_name)
                except Exception as e:
                    detail_name = ""

                ### 이미지 데이터 출력
                src = ""
                try:
                    img_items = driver.find_elements(By.CSS_SELECTOR, ".swiper-wrapper > div")
                    for ind, img_item in enumerate(img_items[1:21]):
                        img = img_item.find_element(By.CSS_SELECTOR, "button > img")
                        src = img.get_attribute("src")
                        data_src = img.get_attribute("data-src")
                        if data_src is not None:
                            src = img.get_attribute("data-src")
                        elif src is not None:
                            src = src
                        else:
                            src = ""

                        # 리스트 추가
                        #print(src)
                        arr_car_img.append(src)
                except:
                    for i in range(0, 20):
                        # 리스트 추가
                        print(src)
                        arr_car_img.append(src)
                    pass

                # 리스트 추가
                arr_car_info.append(detail_name)

                ### 5. 가격 조회
                try:
                    detail_price = driver.find_element(By.CSS_SELECTOR, ".DetailLeadCase_price__tfeps").text
                    print("2. 가격 : " + detail_price)
                    # 컬럼명 추가
                except Exception as e:
                    detail_price = ""
                    pass

                ### 가격 부분에서 계약 중일 경우 다음 건으로 넘어감
                if '계약중' in detail_price or '계약 중' in detail_price or '9999' in detail_price:
                    continue

                # 리스트 추가
                arr_car_info.append(detail_price)

                ### 6. 2륜/4륜 조회
                drive_type = "2WD"
                if "4WD" in detail_name:
                    drive_type = "4WD"
                print("2륜/4륜 구분 : " + drive_type)

                # 리스트 추가
                arr_car_info.append(drive_type)

                ### 7. 판매 이력
                # 리스트 추가
                arr_car_info.append("Sale")

                ### 8. STEERING LHD
                # 리스트 추가
                arr_car_info.append("LHD")

                ### 9. 차량 상세 정보 조회
                try:
                    driver.find_element(By.CSS_SELECTOR, ".DetailSummary_btn_detail__msm-h").click()
                    detail_items = driver.find_elements(By.CSS_SELECTOR, ".DetailSummary_info_detail__IfKy1 > ul > li")
                    for ind, detail_item in enumerate(detail_items[:11]):
                        # 차량 상세 정보
                        detail_span = detail_item.find_element(By.CSS_SELECTOR, "span").text
                        #### 상세 정보 출력 위치
                        print(detail_span)
                        # 리스트 추가
                        arr_car_info.append(detail_span)

                    # 상세 정보 닫기
                    driver.find_element(By.CSS_SELECTOR, ".BottomSheet-module_close_btn__FNC9C").click()
                    print("")

                except:
                    # 옵션 수 10개로 만들기
                    for i in range(0, 11):
                        # 리스트 추가
                        arr_car_info.append("")

                ### 10. Location
                # 리스트 추가
                arr_car_info.append("korea")

                ### 11. Door
                # 리스트 추가
                arr_car_info.append("")

                ### 12. 차량 옵션 (옵션 수 60)
                try:
                    driver.find_element(By.CSS_SELECTOR, ".Button-module_base__cjH4X.Button-module_size_44__QRpRb.Button-module_color_black_outlined__xK-I5").click()
                    new_tab = driver.window_handles[-1]
                    driver.switch_to.window(new_tab)

                    driver.find_element(By.CSS_SELECTOR, ".PeerIntoCarOptions_btn_option__R2G9W").click()
                    option_items = driver.find_elements(By.CSS_SELECTOR, ".PeerIntoCarOptions_on__a8ZQy")
                    for ind, option_item in enumerate(option_items):
                        # 옵션 상세 정보
                        try:
                            option_span2 = option_item.find_element(By.CSS_SELECTOR, "li > a > span:nth-child(2)").text
                            option_span3 = option_item.find_element(By.CSS_SELECTOR, "li > a > span:nth-child(3)").text
                            #### 옵션 정보 출력 위치
                            print("옵션 : " + option_span2 + " " + option_span3)

                            # 리스트 추가
                            arr_car_opt.append(option_span2 + " " + option_span3)
                        except:
                            pass
                            # try:
                            #     option_span1 = option_item.find_element(By.CSS_SELECTOR, "li > div").get_attribute('textContent')
                            # except:
                            #     option_span1 = ""
                            # try:
                            #     option_span3 = option_item.find_element(By.CSS_SELECTOR, ".PeerIntoCarOptions_price_option__mhJt0").text
                            # except:
                            #     option_span3 = ""
                            # #### 선택 옵션 정보 출력 위치
                            # print("선택 옵션 : " + option_span1 + " " + option_span3)
                            #
                            # # 리스트 추가
                            # arr_car_opt.append(option_span1 + " " + option_span3)

                    # 옵션 수 60개로 만들기
                    for i in range(len(arr_car_opt), 61):
                        # 리스트 추가
                        arr_car_opt.append("")
                    # 옵션 탭 닫기
                    try:
                        driver.find_element(By.CSS_SELECTOR,".Header-module_btn__O8vtr.Header-module_left__5GJVY.Header-module_ico_back__3L3ae").click()
                    except:
                        pass

                    # 상세 탭으로 driver 변경
                    driver.switch_to.window(driver.window_handles[-1])
                except:
                    # 옵션 수 60개로 만들기
                    for i in range(0, 60):
                        #리스트 추가
                        arr_car_opt.append("")
                    pass

                # Chassis_No 추가
                arr_car_info.append(Chassis_No)
                # Length 추가
                arr_car_info.append("0")
                # Width 추가
                arr_car_info.append("0")
                # Height 추가
                arr_car_info.append("0")

                # ### 13. 성능기록부 (성능기록부 13개 고정)
                # try:
                #     # 성능기록부 13개 받아오는지 확인
                #     capa_qty = 0
                #
                #     driver.find_element(By.CSS_SELECTOR, ".ResponsiveTemplete_list_wrap__ArXRz > .ResponsiveTemplete_button_type__pjT76 > button").click()
                #     new_tab = driver.window_handles[-1]
                #     driver.switch_to.window(new_tab)
                #
                #     # 자동차 종합상태
                #     total_status = driver.find_elements(By.CSS_SELECTOR, ".tbl_total > tbody > tr")
                #     capa_qty = len(total_status)
                #
                #     for ind, total_state in enumerate(total_status):
                #         try:
                #             total_td_state = total_state.find_element(By.CSS_SELECTOR, ".txt_state.on").text
                #         except:
                #             total_td_state = ""
                #
                #         try:
                #             total_td_detail = total_state.find_element(By.CSS_SELECTOR, ".txt_detail").text
                #         except:
                #             total_td_detail = ""
                #             pass
                #
                #         # 리스트 추가
                #         arr_car_info.append(total_td_state + " " + total_td_detail)
                #     else:
                #         print("")
                #
                #     # 사고 교환 수리 등 이력
                #     repair_status = driver.find_elements(By.CSS_SELECTOR, ".tbl_repair > tbody > tr")
                #     capa_qty += len(repair_status)
                #
                #     for ind, repair_state in enumerate(repair_status):
                #         try:
                #             th_state = repair_state.find_element(By.CSS_SELECTOR, "th").text
                #         except:
                #             th_state = ""
                #         try:
                #             td_state = repair_state.find_element(By.CSS_SELECTOR, ".txt_state.on").text
                #         except:
                #             td_state = ""
                #
                #         print(th_state + " : " + td_state)
                #
                #         # 리스트 추가
                #         arr_car_info.append(td_state)
                #
                #     # 성능기록부 수 고정하기 # 13
                #     for i in range(capa_qty, 13):
                #         arr_car_info.append("")
                #
                #     #성능 기록부 탭 닫기
                #     if driver.current_window_handle == driver.window_handles[0]:
                #         print("현재 탭은 첫 번째 탭입니다.")
                #     else:
                #         driver.close()
                #
                #     # 상세 탭으로 driver 변경
                #     driver.switch_to.window(driver.window_handles[-1])
                # except:
                #     pass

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
                if len(car_info) >= items_per_page:
                    try:
                        # DB 저장.
                        db_insert(conn, car_info, car_opt, car_img, chk_col)

                        ## 엑셀 저장.
                        excel_insert_data(conn, car_info, car_opt, car_img, chk_col)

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
                # DB 저장.
                db_insert(conn, car_info, car_opt, car_img, chk_col)

                ## 엑셀 저장.
                excel_insert_data(conn, car_info, car_opt, car_img, chk_col)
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
    conn.close()
