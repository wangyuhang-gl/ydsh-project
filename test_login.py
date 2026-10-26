import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from pageO.ruoyi_login_page import RuoYiLoginPage


class LoginService:
    def __init__(self, driver):
        self.login_page = RuoYiLoginPage(driver)

    def login(self, username, password):
        self.login_page.input_username(username)
        self.login_page.input_password(password)
        self.login_page.click_login_button()


@pytest.fixture
def driver():
    service = Service(ChromeDriverManager().install())
    d = webdriver.Chrome(service=service)
    d.implicitly_wait(10)
    d.get("https://ruoyi.site/login")
    yield d
    d.quit()


def test_login(driver):
    login_service = LoginService(driver)
    login_service.login("admin", "password123")
    assert "欢迎" in driver.page_source
