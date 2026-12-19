import pytest
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

from helpers import navigate_to, wait_for_alert

# Helper to wait for success message (green background)
def wait_for_success(wait):
    return wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'bg-green-50')]")))

# ----- Posts -----
def test_create_text_post(driver):
    navigate_to(driver, "/facebook/posts")
    wait = WebDriverWait(driver, 15)
    # Select page (second option)
    select_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "select")))
    Select(select_el).select_by_index(1)
    # Fill content
    textarea = driver.find_element(By.TAG_NAME, "textarea")
    textarea.send_keys(f"Selenium text post {int(time.time())}")
    # Publish
    publish_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Publish')]")))
    publish_btn.click()
    # Wait for success
    success = wait_for_success(wait)
    assert "Post published" in success.text or "scheduled" in success.text

def test_create_post_with_feeling(driver):
    navigate_to(driver, "/facebook/posts")
    wait = WebDriverWait(driver, 15)
    select_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "select")))
    Select(select_el).select_by_index(1)
    # Open feeling modal
    feeling_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Feeling')]")))
    feeling_btn.click()
    # Wait for modal and pick first feeling option
    feeling_option = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".grid > div:first-child")))
    feeling_option.click()
    # Fill text
    textarea = driver.find_element(By.TAG_NAME, "textarea")
    textarea.send_keys("Post with feeling")
    publish_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Publish')]")))
    publish_btn.click()
    success = wait_for_success(wait)
    assert "Post published" in success.text or "scheduled" in success.text

def test_save_draft(driver):
    navigate_to(driver, "/facebook/posts")
    wait = WebDriverWait(driver, 15)
    select_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "select")))
    Select(select_el).select_by_index(1)
    textarea = driver.find_element(By.TAG_NAME, "textarea")
    textarea.send_keys(f"Draft post {int(time.time())}")
    draft_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Finish later')]")))
    draft_btn.click()
    success = wait_for_success(wait)
    assert "saved as draft" in success.text

def test_post_list_view(driver):
    navigate_to(driver, "/facebook/posts/list")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".max-w-6xl")))
    assert wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".bg-white.rounded-xl")))

def test_filter_posts(driver):
    navigate_to(driver, "/facebook/posts/list")
    wait = WebDriverWait(driver, 10)
    select_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "select")))
    Select(select_el).select_by_visible_text("Published")
    time.sleep(2)  # allow filter to apply

# ----- Boost -----
def test_boost_from_post_list(driver):
    navigate_to(driver, "/facebook/posts/list")
    wait = WebDriverWait(driver, 15)
    # Click Boost button
    boost_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Boost')]")))
    boost_btn.click()
    # Wait for modal
    wait.until(EC.presence_of_element_located((By.XPATH, "//h2[contains(text(),'Boost Post')]")))
    # Step 1: Goal -> Next
    next_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Next: Audience')]")))
    next_btn.click()
    # Step 2: Audience -> Next (if skip, sometimes it auto‑advances)
    try:
        next_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Next: Budget')]")))
        next_btn.click()
    except:
        pass
    # Step 3: Budget -> Boost
    submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Boost Post')]")))
    submit_btn.click()
    # Wait for modal to close
    wait.until(EC.invisibility_of_element_located((By.XPATH, "//h2[contains(text(),'Boost Post')]")))

def test_boost_history(driver):
    navigate_to(driver, "/facebook/boosts")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Boosted Posts')]")))

# ----- Pages -----
def test_page_manager(driver):
    navigate_to(driver, "/facebook/pages")
    wait = WebDriverWait(driver, 15)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Facebook Pages')]")))
    sync_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Sync Pages')]")))
    sync_btn.click()
    alert_text = wait_for_alert(driver)
    assert "synced" in alert_text.lower() or "sync" in alert_text.lower()

# ----- Campaigns -----
def test_campaign_list(driver):
    navigate_to(driver, "/facebook/campaigns")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Campaigns')]")))

# ----- Audiences -----
def test_audience_list(driver):
    navigate_to(driver, "/facebook/audiences")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Audiences')]")))

# ----- Creatives -----
def test_creatives_list(driver):
    navigate_to(driver, "/facebook/creatives")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Ad Creatives')]")))

# ----- Analytics -----
def test_analytics_dashboard(driver):
    navigate_to(driver, "/facebook/analytics")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Analytics')]")))

# ----- Leads -----
def test_leads_page(driver):
    navigate_to(driver, "/facebook/leads")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'Lead Attribution')]")))

# ----- ROI -----
def test_roi_page(driver):
    navigate_to(driver, "/facebook/roi")
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'ROI Dashboard')]")))

# ----- AI -----
def test_ai_wizard(driver):
    navigate_to(driver, "/facebook/ai")
    wait = WebDriverWait(driver, 15)
    wait.until(EC.presence_of_element_located((By.XPATH, "//h1[contains(text(),'AI Campaign Generator')]")))
    product_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder='Product']")))
    product_input.send_keys("AI Test Product")
    generate_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Generate')]")))
    generate_btn.click()
    # Wait for suggestions – may appear in a div with purple background
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='purple']")))