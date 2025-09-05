from setuptools import setup, find_packages

setup(
    name="crontab-to-launchd",
    version="0.1.0",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    entry_points={
        "console_scripts": [
            "crontab-to-launchd=crontab_to_launchd.main:main",
        ],
    },
    python_requires=">=3.8",
    description="Convert crontab entries to macOS launchd plist format",
    long_description="A Python tool to convert Unix crontab entries to macOS launchd plist XML format with comprehensive validation using plutil.",
    author="Generated with assistance",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: MacOS",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: System :: Systems Administration",
        "Topic :: Utilities",
    ],
)