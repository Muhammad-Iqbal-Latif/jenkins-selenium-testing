import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


APP_URL = os.environ.get("APP_URL", "http://localhost:5000").rstrip("/")


def _create_webdriver():
    """Initialize a headless Chromium WebDriver configured for Docker."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    for binary_path in ("/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome"):
        if os.path.exists(binary_path):
            options.binary_location = binary_path
            break

    driver_path = os.environ.get("CHROMEDRIVER_PATH", "/usr/bin/chromedriver")
    if os.path.exists(driver_path):
        service = Service(executable_path=driver_path)
        return webdriver.Chrome(service=service, options=options)

    return webdriver.Chrome(options=options)


@pytest.fixture()
def driver():
    """Provide a fresh WebDriver instance for each test case."""
    browser = _create_webdriver()
    browser.implicitly_wait(5)
    yield browser
    browser.quit()


def _create_task(driver, title, priority="Medium"):
    """Submit a task through the UI form and wait for it to render."""
    wait = WebDriverWait(driver, 15)
    title_input = wait.until(EC.visibility_of_element_located((By.ID, "task-title-input")))
    title_input.clear()
    title_input.send_keys(title)

    priority_select = Select(driver.find_element(By.ID, "task-priority-select"))
    priority_select.select_by_visible_text(priority)

    driver.find_element(By.ID, "add-task-btn").click()
    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, f'li.task-item[data-task-title="{title}"]')
        )
    )


def test_homepage_loads_and_database_connected(driver):
    """Verify the application loads cleanly and reports database connectivity."""
    driver.get(APP_URL)
    wait = WebDriverWait(driver, 15)

    assert "Intentional Failure Verification" in driver.title
    heading = wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1")))
    assert heading.text.strip() == "DevOps Task Manager"

    db_badge = driver.find_element(By.ID, "db-status")
    assert "Database: Connected" in db_badge.text


def test_create_task_persists_in_database(driver):
    """Verify creating a task stores it in PostgreSQL and survives page reload."""
    task_title = f"Selenium Persist {uuid.uuid4().hex[:8]}"
    driver.get(APP_URL)

    _create_task(driver, task_title, priority="High")

    driver.refresh()
    wait = WebDriverWait(driver, 15)
    task_row = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, f'li.task-item[data-task-title="{task_title}"]')
        )
    )
    assert "HIGH" in task_row.text.upper()

    # Clean up created task so DB remains tidy across runs
    task_row.find_element(By.CSS_SELECTOR, 'button[data-action="delete"]').click()
    wait.until(
        EC.invisibility_of_element_located(
            (By.CSS_SELECTOR, f'li.task-item[data-task-title="{task_title}"]')
        )
    )


def test_toggle_and_delete_task(driver):
    """Verify toggling completion state and deleting a task update PostgreSQL."""
    task_title = f"Selenium Toggle {uuid.uuid4().hex[:8]}"
    driver.get(APP_URL)
    wait = WebDriverWait(driver, 15)

    _create_task(driver, task_title, priority="Low")

    selector = f'li.task-item[data-task-title="{task_title}"]'
    task_row = driver.find_element(By.CSS_SELECTOR, selector)
    task_row.find_element(By.CSS_SELECTOR, 'button[data-action="toggle"]').click()

    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, f'{selector}.is-completed')
        )
    )

    driver.refresh()
    completed_row = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, f'{selector}.is-completed')
        )
    )
    toggle_btn = completed_row.find_element(
        By.CSS_SELECTOR, 'button[data-action="toggle"]'
    )
    assert "Undo" in toggle_btn.text

    completed_row.find_element(By.CSS_SELECTOR, 'button[data-action="delete"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, selector)))
