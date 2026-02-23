import os
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import quote_plus
import csv
import pymysql
import datetime
import undetected_chromedriver as uc
from fake_useragent import UserAgent
from pathlib import Path

# DRIVER 연결 함수
def setup_driver(headless=False):
    options = uc.ChromeOptions()
    #options = Options()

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

def scrape_autobell_selenium():
    driver = setup_driver(headless=False)
    wait = WebDriverWait(driver, 3)

    ### 자료 배열 선언
    results = []
    ### 중복 확인용 배열 선언
    chk_col = []
    ### csv 컬럼용 배열 선언
    columns = []

    try:
        # 검색어 입력
        kw = quote_plus(keyword)

        # 주소 값 입력
        try:
            # url 예시 : f'{base_url}#!{"action":"(And.Hidden.N._.CarType.Y.)", "toggle": {{}},"layer":"","sort":"ModifiedDate","page":1,"limit":{item_number},"searchKey":"","loginCheck":false}'
            url = f'{base_url}#!{{"action": "(And.Hidden.N._.CarType.Y.)", "toggle": {{}}, "layer": "", "sort": "ModifiedDate", "page": {page}, "limit": {items_per_page}}}'
            driver.get(url)
        except:
            print("오류로 인해 차량 조회 없이 종료")
            exit(1)

        time.sleep(8)
        print("시작 시간 : " + time.strftime('%Y.%m.%d - %H:%M:%S'))

        # 봇 예방용 세션
        session = requests.Session()
        response = session.get(url)

        # 전체 차량 수 검색
        all_count = driver.find_elements(By.CSS_SELECTOR, ".total-cnt > strong")
        all_count = all_count[0].text
        all_count = all_count.replace(",", "")
        all_count = int(all_count) // items_per_page
        print(all_count)

        # 일반 검색 매물 리스트
        ## items = driver.find_elements(By.CSS_SELECTOR, "#sr_normal > tr")


if __name__ == "__main__":
    # try:
    #     conn = dbconncet()
    #     print('DB 연결완료')
    #
    # except pymysql.Error as e:
    #     print(f"연결실패: {e}")

    scrape_autobell_selenium()
    if not data:
        print("자료가 없습니다.")

    # # DB 연결 종료
    # conn.close()