"""
Hermes Single-Agent Trading Framework
Setup Configuration
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="hermes-single-agent-trading",
    version="1.0.0",
    author="MiniMax Agent",
    author_email="support@example.com",
    description="Hermes Single-Agent Trading Framework - One Agent, Nine Personas",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-repo/hermes-single-agent-trading",
    packages=find_packages(exclude=["tests", "tests.*", "docs"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Topic :: Office/Business :: Financial :: Investment",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
    ],
    python_requires=">=3.10",
    install_requires=[
        "pydantic>=2.5.0",
        "python-dotenv>=1.0.0",
        "numpy>=1.24.0",
        "pandas>=2.0.0",
        "requests>=2.31.0",
        "httpx>=0.27.0",
        "click>=8.1.0",
        "rich>=13.7.0",
        "loguru>=0.7.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.1.0",
        ],
        "data": [
            "yfinance>=0.2.36",
            "ta-lib>=0.4.28",
        ],
        "all": [
            "yfinance>=0.2.36",
            "ta-lib>=0.4.28",
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "hermes-trading=src.cli.main:cli",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
