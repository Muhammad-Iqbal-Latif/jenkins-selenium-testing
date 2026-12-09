# DevOps Lab Guide & Comparison Report (Tasks 1 & 2)

Repository fork: `https://github.com/Muhammad-Iqbal-Latif/jenkins-selenium-testing.git`  
Upstream source: `https://github.com/mimrancomsats/jenkins-selenium-testing.git`

---

## 1. Local Workspace Setup & Verification Summary

Inside this directory (`/home/beluga/DevOps/Task_9`), the following has been configured:
- **Git Remotes:** `origin` -> your fork (`Muhammad-Iqbal-Latif/jenkins-selenium-testing`), `upstream` -> `mimrancomsats/jenkins-selenium-testing`.
- **Python Environment:** `selenium-env/` with `selenium` and `pytest` installed (`ignored` via `.gitignore` along with `reports/`, `.pytest_cache/`, `__pycache__/`).
- **Headless Chrome Fix (`--window-size=1920,1080`):** Modern headless Chrome (`--headless`, Chrome 158+) defaults to a compact viewport where clicking the submit button on `https://www.selenium.dev/selenium/web/web-form.html` can raise `ElementClickInterceptedException`. Added `options.add_argument("--window-size=1920,1080")` to:
  - `python-selenium-testcase.py`
  - `selenium-testcase.py`
  - `pytest-selenium-testcase.py`
  - `selenium-project/test-suite/conftest.py`
  - `Selenium-project-docker/pytests/conftest.py`
- **Jenkinsfiles Updated:**
  - `Jenkinsfilenoemail`: Baseline non-Docker pipeline (installs venv, runs `pytest --junitxml=reports/results.xml`, publishes `junit` in `post { always }`).
  - `Jenkinsfileemail`: Adds `catchError` around test execution, publishes JUnit results, and adds a dedicated **`Email Notification`** stage using `emailext` with **Job Name**, **Build Number**, **Build Status**, and **Build URL** in both subject and body.
  - `JenkinsfileDocker`: Creates `reports/`, bind-mounts `$(pwd)/reports:/app/reports` into the container, uses `catchError` so failures don't skip reporting, and publishes `reports/results.xml` via `junit`.
  - `JenkinsfileDockeremail`: Combines Docker bind mounts, JUnit publishing, fixed `post { always }` Docker cleanup, and the **`Email Notification`** stage.

> **QA Recipient Configured:** `QA_EMAIL` is set to `iqballatif4444@gmail.com` in `Jenkinsfileemail` and `JenkinsfileDockeremail`. Update it if you want to send notifications to additional QA team members.

---

## 2. Dockerfile & Bind Mount Analysis (Task 2)

From `Selenium-project-docker/Dockerfile`:
- **Working directory inside container:** `/app` (`WORKDIR /app`)
- **Report directory inside container:** `/app/reports` (`RUN mkdir -p reports`)
- **Pytest command:** `CMD ["pytest", "-v", "--junitxml=reports/results.xml", "test-suite/"]`
- **Generated report path inside container:** `/app/reports/results.xml`

In `JenkinsfileDocker` and `JenkinsfileDockeremail`:
1. `mkdir -p reports` creates `${WORKSPACE}/Selenium-project-docker/reports` on the Jenkins host before running Docker.
2. `rm -f reports/results.xml` clears any stale report from an earlier build.
3. `docker run --name ${CONTAINER_NAME} -v "$(pwd)/reports:/app/reports" ${IMAGE_NAME}` bind-mounts the host workspace `reports` folder directly to `/app/reports` in the container.
4. `catchError(buildResult: 'FAILURE', stageResult: 'FAILURE')` ensures that if one or more Selenium tests fail (causing `pytest` and `docker run` to exit with code `1`), the build is still marked `FAILURE` **without skipping** `Publish Test Results` or `Email Notification`.
5. `junit allowEmptyResults: true, testResults: "reports/results.xml"` reads `results.xml` from the Jenkins workspace and renders total, passed, failed, and skipped test metrics on the Jenkins job dashboard.

---

## 3. Comparison: Extended E-mail Notification vs. E-mail Notification in Jenkins

| Feature / Aspect | **E-mail Notification** (`Mailer` plugin) | **Extended E-mail Notification** (`Email Extension` / `email-ext` plugin) |
|---|---|---|
| **Plugin & Availability** | Built-in core Jenkins plugin (`Mailer`). | Optional plugin (`Email Extension Plugin`), installed via Plugin Manager. |
| **System Config Section** | `Manage Jenkins -> System -> E-mail Notification` | `Manage Jenkins -> System -> Extended E-mail Notification` |
| **Pipeline Step** | `mail(...)` | `emailext(...)` |
| **Trigger Conditions** | Basic only: sends on build failure, unstable build, or return to normal (back to stable). | Granular triggers: `Always`, `Failure - Any`, `Failure - 1st`, `Fixed`, `Still Failing`, `Unstable`, `Aborted`, `Before Build`, etc. |
| **Subject & Body Customization** | Static plain text strings; limited customization. | Full dynamic templating with environment variables, Groovy/Jelly templates, and Token Macro support (`${JOB_NAME}`, `${BUILD_NUMBER}`, `${BUILD_STATUS}`, `${BUILD_URL}`). |
| **MIME Format** | Plain text (`text/plain`) only. | Supports both plain text (`text/plain`) and rich HTML (`text/html`). |
| **Attachments & Logs** | Not supported. | Supports attaching files via `attachmentsPattern` (e.g., `**/reports/results.xml`) and attaching build console logs (`attachLog: true`, `compressLog: true`). |
| **Recipient Selection** | Fixed recipient list and/or committers ("culprits"). | Supports explicit `to`/`cc`/`bcc`/`replyTo`, default recipients (`$DEFAULT_RECIPIENTS`), culprits, upstream committers, developers, and requestor providers. |
| **Pre-send Scripts & Conditions** | Not supported. | Supports `presendScript` and `postsendScript` for advanced conditional logic. |
| **Best Use Case** | Quick, simple failure alerts with zero setup overhead. | Production CI/CD pipelines requiring detailed QA reports, HTML formatting, custom subjects/bodies, and test report attachments. |

---

## 4. Step-by-Step Instructions to Complete on EC2, GitHub, and Jenkins

### Step A: EC2 Ubuntu Setup (if running Jenkins on EC2)
1. **Install Headless Google Chrome:**
   ```bash
   sudo apt update
   wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
   sudo apt update
   sudo apt install -y ./google-chrome-stable_current_amd64.deb || sudo apt-get install -f -y
   google-chrome --version
   ```
2. **Install Python pip, venv, Selenium, and Pytest:**
   ```bash
   sudo apt install -y python3-pip python3-venv
   python3 -m venv selenium-env
   source selenium-env/bin/activate
   pip install selenium pytest
   ```
3. **Install Docker & Grant `jenkins` User Permission (for Task 2):**
   ```bash
   sudo apt install -y docker.io
   sudo usermod -aG docker jenkins
   sudo systemctl restart jenkins
   ```
   *(Ensure EC2 Security Group allows inbound TCP on port `8080` so GitHub Webhooks can reach Jenkins.)*

### Step B: Push Changes to Your Fork
1. Verify `QA_EMAIL` (`iqballatif4444@gmail.com`) in `Jenkinsfileemail` and `JenkinsfileDockeremail`.
2. Commit and push from `/home/beluga/DevOps/Task_9`:
   ```bash
   git add .
   git commit -m "Configure Email Notification stage, Docker bind mounts, and headless window size"
   git push origin main
   ```

### Step C: Configure GitHub Webhook
1. Open `https://github.com/Muhammad-Iqbal-Latif/jenkins-selenium-testing/settings/hooks`.
2. Click **Add webhook**.
3. **Payload URL:** `http://<YOUR_EC2_PUBLIC_IP>:8080/github-webhook/`
4. **Content type:** `application/json`
5. Select **Just the push event** and click **Add webhook**.

### Step D: Configure Email Extension Plugin & SMTP in Jenkins
1. Go to **Manage Jenkins -> Plugins -> Installed plugins** and verify **Email Extension Plugin** is installed (if missing, install it from **Available plugins**).
2. Go to **Manage Jenkins -> System -> Extended E-mail Notification**:
   - **SMTP server:** `smtp.gmail.com` (for Gmail)
   - **SMTP Port:** `465` (with **Use SSL** checked) or `587` (with **Use TLS** checked)
   - **Credentials:** Add Username (your Gmail) + Password (**Google App Password**, not your normal login password)
   - **Default user e-mail suffix / Reply-To / Default Recipients:** configure as desired, then click **Save**.

### Step E: Run Task 1 Jenkins Pipeline (`Selenium-testsuite`)
1. **New Item** -> Name: `Selenium-testsuite` -> Type: **Pipeline** -> **OK**.
2. Under **Triggers** (Build Triggers): check **GitHub hook trigger for GITScm polling**.
3. Under **Pipeline**:
   - **Definition:** `Pipeline script from SCM`
   - **SCM:** `Git`
   - **Repository URL:** `https://github.com/Muhammad-Iqbal-Latif/jenkins-selenium-testing.git`
   - **Branch Specifier:** `*/main`
   - **Script Path:** `Jenkinsfilenoemail` -> **Save**.
4. Push any small file/commit to `main` to trigger the webhook and verify `Jenkinsfilenoemail` passes.
5. For the **Email Notification task**, change **Script Path** in `Selenium-testsuite` to `Jenkinsfileemail`, save, push another commit (or run Build Now), and confirm the QA inbox receives the email containing job name, build number, build status, and build URL.

### Step F: Run Task 2 Jenkins Pipeline (`Selenium-testsuite-docker`)
1. **New Item** -> Name: `Selenium-testsuite-docker` -> Type: **Pipeline** -> **OK**.
2. Enable **GitHub hook trigger for GITScm polling**.
3. Configure **Pipeline script from SCM** -> Git -> `https://github.com/Muhammad-Iqbal-Latif/jenkins-selenium-testing.git` -> `*/main`:
   - Start with **Script Path:** `JenkinsfileDocker` (or `JenkinsfileDockeremail` once SMTP is configured).
4. Push a commit to `main` to trigger the pipeline.
5. Verify:
   - Console output shows `Finished: SUCCESS`.
   - `Selenium-project-docker/reports/results.xml` exists in the Jenkins workspace after the container terminates.
   - Jenkins job page shows **Latest Test Result** with total, passed, failed, and skipped counts.
6. **Intentional Failure Verification (Task 2 Step 8):**
   - Temporarily break an assertion in `Selenium-project-docker/pytests/test_page.py` (for example, `assert driver.title == "Wrong Title"`).
   - Commit and push to `main`.
   - Verify the pipeline marks the build `FAILURE`, **`results.xml` is still created in `reports/`**, Jenkins still publishes the JUnit statistics (`3 tests, 1 failed`), and (if using `JenkinsfileDockeremail`) sends the `FAILURE` email notification.
   - Revert the intentional failure commit and push again so `main` returns to `SUCCESS`.
