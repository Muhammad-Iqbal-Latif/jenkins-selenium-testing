def sendPipelineNotification(String status) {
    def statusColor = (status == 'SUCCESS') ? '#10b981' : '#ef4444'
    def emailParams = [
        to: "${env.QA_EMAIL}",
        subject: "[Jenkins CI/CD] ${env.JOB_NAME} #${env.BUILD_NUMBER} - ${status}",
        mimeType: 'text/html',
        body: """
            <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #1e293b;">
                <h2 style="color: ${statusColor}; margin-bottom: 8px;">
                    Jenkins Pipeline Execution: ${status}
                </h2>
                <table style="border-collapse: collapse; margin: 12px 0;">
                    <tr>
                        <td style="padding: 6px 12px; font-weight: bold;">Job Name:</td>
                        <td style="padding: 6px 12px;">${env.JOB_NAME}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 12px; font-weight: bold;">Build Number:</td>
                        <td style="padding: 6px 12px;">#${env.BUILD_NUMBER}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 12px; font-weight: bold;">Status:</td>
                        <td style="padding: 6px 12px; font-weight: bold; color: ${statusColor};">${status}</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 12px; font-weight: bold;">Build URL:</td>
                        <td style="padding: 6px 12px;"><a href="${env.BUILD_URL}">${env.BUILD_URL}</a></td>
                    </tr>
                </table>
                <p>The Selenium JUnit XML execution report (<code>report.xml</code>) is attached when available.</p>
            </div>
        """.stripIndent().trim()
    ]
    if (fileExists('reports/report.xml')) {
        emailParams.attachmentsPattern = 'reports/report.xml'
    }
    emailext(emailParams)
}

pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    environment {
        APP_IMAGE      = "taskapp-web:${env.BUILD_NUMBER}"
        SELENIUM_IMAGE = "taskapp-selenium:${env.BUILD_NUMBER}"
        DOCKER_NETWORK = "taskapp-net"
        DB_CONTAINER   = "taskapp-db"
        APP_CONTAINER  = "taskapp-web"
        DB_VOLUME      = "taskapp-pgdata"
        APP_PORT       = "5000"
        DB_NAME        = "taskdb"
        DB_USER        = "postgres"
        DB_PASSWORD    = "postgres"
        QA_EMAIL       = "iqballatif4444@gmail.com"
    }

    stages {
        stage('Stage 1: Code Linting') {
            steps {
                echo 'Fetching application source code from GitHub...'
                checkout scm

                script {
                    docker.image('python:3.11-slim').inside('--security-opt label=disable -e HOME=/tmp') {
                        sh '''
                            mkdir -p reports
                            rm -f reports/flake8-report.txt reports/lint-summary.txt
                            python3 -m venv /tmp/lint-venv
                            /tmp/lint-venv/bin/pip install --no-cache-dir --quiet flake8
                            echo "Running Flake8 linting checks..."
                            /tmp/lint-venv/bin/flake8 app tests setup.py --tee --output-file=reports/flake8-report.txt
                            echo "Flake8 Lint Check: PASSED (0 issues found)" > reports/lint-summary.txt
                            /tmp/lint-venv/bin/flake8 app tests setup.py --count --statistics >> reports/lint-summary.txt
                            cat reports/lint-summary.txt
                        '''
                    }
                }
            }
            post {
                always {
                    archiveArtifacts artifacts: 'reports/flake8-report.txt,reports/lint-summary.txt', allowEmptyArchive: true
                    script {
                        try {
                            recordIssues(
                                enabledForFailure: true,
                                tool: flake8(pattern: 'reports/flake8-report.txt')
                            )
                        } catch (NoSuchMethodError ignored) {
                            echo 'Warnings Next Generation plugin not installed; lint reports archived as artifacts.'
                        }
                    }
                }
            }
        }

        stage('Stage 2: Code Build') {
            steps {
                script {
                    docker.image('python:3.11-slim').inside('--security-opt label=disable -e HOME=/tmp') {
                        sh '''
                            rm -rf build dist
                            python3 -m venv /tmp/build-venv
                            /tmp/build-venv/bin/pip install --no-cache-dir --quiet --upgrade pip setuptools wheel
                            /tmp/build-venv/bin/pip install --no-cache-dir -r requirements.txt
                            /tmp/build-venv/bin/pip check
                            /tmp/build-venv/bin/python -m compileall -q app tests setup.py
                            /tmp/build-venv/bin/pip wheel --no-deps --no-build-isolation -w dist .
                            echo "Build artifacts generated:"
                            ls -lh dist/
                        '''
                    }
                }
            }
            post {
                success {
                    archiveArtifacts artifacts: 'dist/*.whl', allowEmptyArchive: true
                }
            }
        }

        stage('Stage 3: Containerized Deployment') {
            steps {
                script {
                    echo "Building Web Application Docker image: ${env.APP_IMAGE}"
                    docker.build("${env.APP_IMAGE}", "-f Dockerfile .")
                }

                sh '''
                    docker network inspect ${DOCKER_NETWORK} >/dev/null 2>&1 || docker network create ${DOCKER_NETWORK}

                    echo "Deploying PostgreSQL Database container (${DB_CONTAINER})..."
                    docker rm -f ${DB_CONTAINER} >/dev/null 2>&1 || true
                    docker run -d \
                        --name ${DB_CONTAINER} \
                        --network ${DOCKER_NETWORK} \
                        -e POSTGRES_DB=${DB_NAME} \
                        -e POSTGRES_USER=${DB_USER} \
                        -e POSTGRES_PASSWORD=${DB_PASSWORD} \
                        -v ${DB_VOLUME}:/var/lib/postgresql/data \
                        --health-cmd="pg_isready -U ${DB_USER} -d ${DB_NAME}" \
                        --health-interval=5s \
                        --health-timeout=5s \
                        --health-retries=12 \
                        postgres:15-alpine

                    db_status="starting"
                    for i in $(seq 1 30); do
                        db_status=$(docker inspect --format='{{.State.Health.Status}}' ${DB_CONTAINER} 2>/dev/null || echo "starting")
                        if [ "$db_status" = "healthy" ]; then
                            echo "Database container is healthy."
                            break
                        fi
                        echo "Waiting for database container ($i/30): $db_status"
                        sleep 2
                    done
                    [ "$db_status" = "healthy" ]

                    echo "Deploying Web Application container (${APP_CONTAINER})..."
                    docker rm -f ${APP_CONTAINER} >/dev/null 2>&1 || true
                    docker run -d \
                        --name ${APP_CONTAINER} \
                        --network ${DOCKER_NETWORK} \
                        -p ${APP_PORT}:5000 \
                        -e DB_HOST=${DB_CONTAINER} \
                        -e DB_PORT=5432 \
                        -e DB_NAME=${DB_NAME} \
                        -e DB_USER=${DB_USER} \
                        -e DB_PASSWORD=${DB_PASSWORD} \
                        ${APP_IMAGE}

                    echo "Verifying application accessibility and database communication on port ${APP_PORT}..."
                    healthy=0
                    for i in $(seq 1 20); do
                        if curl -fsS http://localhost:${APP_PORT}/health | grep -Eq '"database":[[:space:]]*"connected"'; then
                            healthy=1
                            break
                        fi
                        sleep 2
                    done

                    if [ "$healthy" -ne 1 ]; then
                        echo "Application health check failed!"
                        docker logs ${APP_CONTAINER} || true
                        exit 1
                    fi

                    echo "Health endpoint response:"
                    curl -fsS http://localhost:${APP_PORT}/health
                    echo ""
                    curl -fsS -o /dev/null -w "Homepage HTTP status: %{http_code}\n" http://localhost:${APP_PORT}/
                    docker ps --filter "network=${DOCKER_NETWORK}"
                '''
            }
        }

        stage('Stage 4: Containerized Selenium Testing') {
            steps {
                script {
                    echo "Building Selenium test container image: ${env.SELENIUM_IMAGE}"
                    docker.build("${env.SELENIUM_IMAGE}", "-f Dockerfile.selenium .")
                }

                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        mkdir -p reports
                        rm -f reports/report.xml
                        chmod 777 reports

                        echo "Running Selenium tests inside Docker container against http://${APP_CONTAINER}:5000..."
                        docker run --rm \
                            --security-opt label=disable \
                            --network ${DOCKER_NETWORK} \
                            --shm-size=256m \
                            -e APP_URL=http://${APP_CONTAINER}:5000 \
                            -e HOME=/tmp \
                            -v "${WORKSPACE}/reports:/tests/reports" \
                            ${SELENIUM_IMAGE}
                    '''
                }
            }
            post {
                always {
                    junit testResults: 'reports/report.xml', allowEmptyResults: true
                    archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
                }
            }
        }

        stage('Stage 5: Email Notification') {
            steps {
                script {
                    env.EMAIL_SENT = 'true'
                    def status = currentBuild.currentResult ?: 'SUCCESS'
                    sendPipelineNotification(status)
                }
            }
        }
    }

    post {
        failure {
            script {
                if (env.EMAIL_SENT != 'true') {
                    sendPipelineNotification(currentBuild.currentResult ?: 'FAILURE')
                }
            }
        }
        always {
            sh '''
                docker image prune -f >/dev/null 2>&1 || true
            '''
        }
    }
}
