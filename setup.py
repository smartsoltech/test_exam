"""
Setup script for Polza Email Validation Pipeline
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="polza-email-pipeline",
    version="2.0.0",
    author="Polza Outreach Engine",
    author_email="tech@polza.io",
    description="Professional email validation and Telegram notification pipeline",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/polza/email-pipeline",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Communications :: Email",
        "Topic :: Internet :: Name Service (DNS)",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "dnspython>=2.4.0",
        "requests>=2.31.0",
        "python-dotenv>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.950",
        ],
    },
    entry_points={
        "console_scripts": [
            "email-validator=src.email_validator.cli:main",
            "telegram-bot=src.telegram_bot.cli:main", 
            "email-pipeline=email_pipeline:main",
        ],
    },
)