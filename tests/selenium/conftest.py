
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from helpers import login

@pytest.fixture(scope="session")
def driver():
    """Setup Chrome WebDriver with options and login automatically."""
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    # Uncomment below for headless CI
    # options.add_argument("--headless")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    # Login once before all tests
    login(driver)
    
    yield driver
    driver.quit()
