from setuptools import find_packages, setup


setup(
    name="devops-task-manager",
    version="1.0.0",
    description="Simple Flask + PostgreSQL Task Manager for CSC336 Assignment 3",
    packages=find_packages(include=["app", "app.*"]),
    include_package_data=True,
    python_requires=">=3.10",
    install_requires=[
        "Flask==3.1.0",
        "gunicorn==23.0.0",
        "psycopg2-binary==2.9.10",
    ],
)
