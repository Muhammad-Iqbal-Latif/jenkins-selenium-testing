from contextlib import contextmanager
import os
import threading
import time

from flask import Flask, jsonify, redirect, render_template, request, url_for
import psycopg2
from psycopg2.extras import RealDictCursor


app = Flask(__name__)

_db_init_lock = threading.Lock()
_db_initialized = False


def get_db_config():
    """Return PostgreSQL connection settings from environment variables."""
    return {
        "host": os.environ.get("DB_HOST", "localhost"),
        "port": int(os.environ.get("DB_PORT", "5432")),
        "dbname": os.environ.get("DB_NAME", "taskdb"),
        "user": os.environ.get("DB_USER", "postgres"),
        "password": os.environ.get("DB_PASSWORD", "postgres"),
        "connect_timeout": 5,
    }


@contextmanager
def db_cursor(commit=False):
    """Yield a PostgreSQL cursor and manage transaction and connection lifecycle."""
    conn = psycopg2.connect(**get_db_config(), cursor_factory=RealDictCursor)
    try:
        with conn.cursor() as cursor:
            yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(retries=10, delay_seconds=2):
    """Create the tasks table if it does not exist, retrying while DB boots."""
    global _db_initialized
    with _db_init_lock:
        if _db_initialized:
            return
        last_error = None
        for attempt in range(retries):
            try:
                with db_cursor(commit=True) as cursor:
                    cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS tasks (
                            id SERIAL PRIMARY KEY,
                            title VARCHAR(255) NOT NULL,
                            priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
                            completed BOOLEAN NOT NULL DEFAULT FALSE,
                            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                        )
                        """
                    )
                _db_initialized = True
                return
            except psycopg2.OperationalError as exc:
                last_error = exc
                if attempt < retries - 1:
                    time.sleep(delay_seconds)
        raise last_error


@app.before_request
def ensure_schema():
    """Ensure schema exists before serving requests."""
    if not _db_initialized and request.endpoint != "health":
        init_db(retries=3, delay_seconds=1)


@app.route("/", methods=["GET"])
def index():
    """Render the task dashboard backed by PostgreSQL."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT id, title, priority, completed, created_at "
            "FROM tasks ORDER BY id DESC"
        )
        tasks = cursor.fetchall()

    total_count = len(tasks)
    completed_count = sum(1 for task in tasks if task["completed"])
    pending_count = total_count - completed_count

    return render_template(
        "index.html",
        tasks=tasks,
        total_count=total_count,
        completed_count=completed_count,
        pending_count=pending_count,
        db_host=get_db_config()["host"],
    )


@app.route("/add", methods=["POST"])
def add_task():
    """Insert a new task into PostgreSQL."""
    title = request.form.get("title", "").strip()
    priority = request.form.get("priority", "Medium").strip()
    if priority not in {"Low", "Medium", "High"}:
        priority = "Medium"

    if title:
        with db_cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO tasks (title, priority) VALUES (%s, %s)",
                (title[:255], priority),
            )

    return redirect(url_for("index"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    """Toggle the completion state of an existing task."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE tasks SET completed = NOT completed WHERE id = %s",
            (task_id,),
        )
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    """Delete a task from PostgreSQL."""
    with db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    return redirect(url_for("index"))


@app.route("/health", methods=["GET"])
def health():
    """Verify database connectivity and return application health status."""
    try:
        init_db(retries=1, delay_seconds=0)
        with db_cursor() as cursor:
            cursor.execute("SELECT 1")
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "unhealthy",
                    "database": "disconnected",
                    "error": str(exc),
                }
            ),
            503,
        )


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
