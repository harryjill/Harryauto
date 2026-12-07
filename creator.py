import time
import random
import re
import requests
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.chrome.options import Options as ChromeOptions
import db

# PALITAN ITO NG LINK MO
GITHUB_PROXY_URL = "https://raw.githubusercontent.com/harryjill/Harryauto/main/proxies.txt"

def get_working_proxy():
    try:
        res = requests.get(GITHUB_PROXY_URL, timeout=10)
        if res.status_code != 200: return None
        proxy_list = [line.strip() for line in res.text.splitlines() if line.strip()]
        while proxy_list:
            proxy = random.choice(proxy_list)
            try:
                proxy_url = {"http": f"http://{proxy}", "https": f"http://{proxy}"}
                test = requests.get("https://api.ipify.org?format=json", proxies=proxy_url, timeout=5)
                if test.status_code == 200: return proxy
            except: pass
            proxy_list.remove(proxy)
        return None
    except: return None

def get_temp_email():
    try:
        domains = requests.get("https://api.mail.tm/domains").json()
        domain = domains["hydra:member"][0]["domain"]
        email = f"user{int(time.time())}{random.randint(100,999)}@{domain}"
        password = "FbPass123!"
        resp = requests.post("https://api.mail.tm/accounts", json={"address": email, "password": password})
        if resp.status_code != 201: return None, None, None
        login = requests.post("https://api.mail.tm/token", json={"address": email, "password": password})
        return email, password, login.json()["token"]
    except: return None, None, None

def wait_for_code(token, timeout=90):
    headers = {"Authorization": f"Bearer {token}"}
    start = time.time()
    while time.time() - start < timeout:
        try:
            msgs = requests.get("https://api.mail.tm/messages", headers=headers).json()
            for msg in msgs.get("hydra:member", []):
                if "facebook" in msg["from"]["address"].lower():
                    detail = requests.get(f"https://api.mail.tm/messages/{msg['id']}", headers=headers).json()
                    match = re.search(r'\b(\d{5,6})\b', detail.get("text", ""))
                    if match: return match.group(1)
        except: pass
        time.sleep(5)
    return None

def get_driver(proxy):
    browser = random.choice(["firefox", "chrome"])
    if browser == "firefox":
        options = FirefoxOptions()
        options.add_argument("-headless")
        if proxy:
            host, port = proxy.split(":")
            options.set_preference("network.proxy.type", 1)
            options.set_preference("network.proxy.http", host)
            options.set_preference("network.proxy.http_port", int(port))
            options.set_preference("network.proxy.ssl", host)
            options.set_preference("network.proxy.ssl_port", int(port))
        return webdriver.Firefox(options=options)
    else:
        options = ChromeOptions()
        options.add_argument("--headless")
        options.add_argument("--disable-blink-features=AutomationControlled")
        if proxy: options.add_argument(f'--proxy-server=http://{proxy}')
        return webdriver.Chrome(options=options)

def set_profile_pic(driver):
    try:
        img_data = requests.get("https://picsum.photos/200/200").content
        with open("temp_pic.jpg", 'wb') as f: f.write(img_data)
        driver.get("https://www.facebook.com/profile.php")
        time.sleep(5)
        driver.find_element(By.XPATH, "//div[@aria-label='Edit Profile Picture']").click()
        time.sleep(3)
        driver.find_element(By.XPATH, "//input[@type='file']").send_keys(os.path.abspath("temp_pic.jpg"))
        time.sleep(5)
        driver.find_element(By.XPATH, "//div[@aria-label='Save']").click()
        if os.path.exists("temp_pic.jpg"): os.remove("temp_pic.jpg")
    except: pass

def check_account_health(email, cookies_json):
    """Bubuksan ang FB gamit ang cookies. Kung checkpoint/login, patay na."""
    proxy = get_working_proxy()
    if not proxy: return
    driver = get_driver(proxy)
    try:
        driver.get("https://www.facebook.com")
        time.sleep(3)
        for cookie in eval(cookies_json):
            driver.add_cookie(cookie)
        driver.get("https://www.facebook.com/me")
        time.sleep(5)
        
        current_url = driver.current_url.lower()
        if "checkpoint" in current_url or "login" in current_url:
            print(f"[HEALTH] SUSPENDED: {email}")
            db.move_to_suspended(email, "FbPass123!") # I-move sa dead table
        else:
            print(f"[HEALTH] ACTIVE: {email}")
    except Exception as e:
        print(f"[HEALTH] Error checking {email}: {e}")
    finally:
        driver.quit()

def run_creation():
    db.init_db()
    email, passwd, token = get_temp_email()
    if not email: return "Failed email."
    
    proxy = get_working_proxy()
    if not proxy: return "No proxy."

    driver = get_driver(proxy)
    try:
        driver.get("https://www.facebook.com/r.php")
        time.sleep(random.uniform(4, 6))
        
        driver.find_element(By.NAME, "firstname").send_keys("James")
        driver.find_element(By.NAME, "lastname").send_keys("Smith")
        driver.find_element(By.NAME, "reg_email__").send_keys(email)
        driver.find_element(By.NAME, "reg_passwd__").send_keys(passwd)
        
        Select(driver.find_element(By.ID, "month")).select_by_value(str(random.randint(1, 12)))
        Select(driver.find_element(By.ID, "day")).select_by_value(str(random.randint(1, 28)))
        Select(driver.find_element(By.ID, "year")).select_by_value(str(random.randint(1985, 2000)))
        driver.find_element(By.XPATH, "//input[@name='sex' and @value='2']").click()
        
        driver.find_element(By.NAME, "websubmit").click()
        time.sleep(5)
        
        # KUNG CHECKPOINT AGAD, WAG I-SAVE.
        if "checkpoint" in driver.current_url:
            return "Blocked."
            
        code = wait_for_code(token)
        if not code: return "No code."

        driver.find_element(By.NAME, "code").send_keys(code)
        driver.find_element(By.NAME, "confirm").click()
        time.sleep(10)
        
        # KUNG CHECKPOINT PAGKATAPOS NG CODE, WAG I-SAVE.
        if "checkpoint" in driver.current_url:
            return "Suspended."

        set_profile_pic(driver)
        
        # I-save sa ACTIVE table
        db.save_active_account(email, passwd, driver.get_cookies())
        return f"SUCCESS: {email}"

    except Exception as e:
        return f"Error: {e}"
    finally:
        driver.quit()

def run_health_checker():
    """Bubunot ng random active account at titingnan kung patay na."""
    accounts = db.get_active_accounts()
    if not accounts: return
    
    # Pumili ng random
    acc = random.choice(accounts)
    acc_id, email, password, cookies = acc
    
    print(f"[HEALTH] Checking status of: {email}")
    check_account_health(email, cookies)

if __name__ == "__main__":
    db.init_db()
    print("SYSTEM READY. Waiting for START from Telegram...")
    
    while True:
        if db.get_status() == True:
            # 1. Mag-create ng bago
            res = run_creation()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] {res}")
            
            # 2. Mag-check ng isang random na account kung patay na
            print("--- RUNNING HEALTH CHECK ---")
            run_health_checker()
            
            time.sleep(30)
        else:
            time.sleep(5)
