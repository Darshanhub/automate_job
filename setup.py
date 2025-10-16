"""Setup configuration for apply-on-yes package."""
from setuptools import setup, find_packages

setup(
    name="apply-on-yes",
    version="0.1.0",
    packages=find_packages(include=["app", "app.*"]),
    python_requires=">=3.11",
)
