import undetected_chromedriver as uc
import time
driver = uc.Chrome(version_main=148, use_subprocess=True)
driver.get("https://www.encar.com")
time.sleep(5)
print("정상:", driver.title)
driver.quit()