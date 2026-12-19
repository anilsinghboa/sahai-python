from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://localhost:5173"
USERNAME = "gurukripa@wabot.com"
PASSWORD = "admin@123"

def login(driver):
    driver.get(f"{BASE_URL}/login")
    wait = WebDriverWait(driver, 20)
    email_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email']")))
    email_input.send_keys(USERNAME)
    password_input = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
    password_input.send_keys(PASSWORD)
    submit_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']")))
    submit_btn.click()
    wait.until(EC.url_contains("/dashboard"))

def navigate_to(driver, path):
    driver.get(f"{BASE_URL}{path}")
    WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

def wait_for_alert(driver, timeout=10):
    wait = WebDriverWait(driver, timeout)
    alert = wait.until(EC.alert_is_present())
    text = alert.text
    alert.accept()
    return text