# DevOps Task Manager — CSC336 Assignment 3

Containerized **Flask + PostgreSQL** web application automated via a **5-stage Jenkins Declarative Pipeline** on AWS EC2 with GitHub Webhook integration, Dockerized deployment, containerized Selenium testing, JUnit XML reporting, and email notifications.

## Project Structure

- `app/` — Flask web application (`app/app.py`), HTML template, and CSS styling backed by PostgreSQL.
- `tests/` — Automated Selenium functional tests (`tests/test_app.py`) generating JUnit XML (`reports/report.xml`).
- `Dockerfile` — Container image definition for the Flask web application.
- `Dockerfile.selenium` — Separate container image definition for headless Chromium + Selenium + pytest.
- `Jenkinsfile` — Declarative CI/CD pipeline implementing Linting, Build, Containerized Deployment, Containerized Selenium Testing, and Email Notification.
- `.flake8` — Code linting configuration for Stage 1.
- `setup.py` / `requirements.txt` — Python dependency & wheel packaging metadata for Stage 2.

## Pipeline Stages

1. **Code Linting:** Fetches source code from GitHub, runs `flake8`, archives `reports/flake8-report.txt`, and publishes results via Warnings Next Generation.
2. **Code Build:** Installs dependencies, validates dependency compatibility (`pip check`), compiles modules, and builds a `.whl` distribution artifact.
3. **Containerized Deployment:** Builds the web app Docker image, deploys PostgreSQL (`taskapp-db`) and Flask (`taskapp-web`) in separate containers on a shared Docker bridge network (`taskapp-net`), and verifies `/health` and `/` on port `5000`.
4. **Containerized Selenium Testing:** Builds `Dockerfile.selenium`, executes 3 automated Selenium tests against the live web app container, saves JUnit XML to `reports/report.xml`, publishes test results, and archives `report.xml`.
5. **Email Notification (`post { always }`):** Sends an HTML email on both `SUCCESS` and `FAILURE` containing Build Number, Pipeline Status, Jenkins Build URL, and `report.xml` attached.
