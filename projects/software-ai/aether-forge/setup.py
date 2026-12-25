"""
setup.py
========
SS4 Studios — Aether-Forge Meta-Engine
Architect: Saksham Singla

setuptools package configuration.

Usage:
    pip install -e .          # editable install for development
    python setup.py sdist     # build a source distribution tarball
    python setup.py bdist_wheel  # build a wheel (requires wheel package)
"""

from pathlib import Path
from setuptools import setup, find_packages

# Read the long description from README.md so PyPI (or local index) gets it.
_HERE = Path(__file__).parent
_LONG_DESC = (_HERE / "README.md").read_text(encoding="utf-8")

setup(
    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------
    name="aether-forge-meta-engine",
    version="1.0.0",
    author="SS4 Studios / Saksham Singla",
    author_email="saksham@ss4studios.com",
    description=(
        "SS4 Studios Aether-Forge Meta-Engine — "
        "AI-powered swarm orchestration, lore generation, and local telemetry "
        "in a native Windows desktop application."
    ),
    long_description=_LONG_DESC,
    long_description_content_type="text/markdown",
    url="https://github.com/ss4studios/aether-forge-meta-engine",
    license="Proprietary",

    # ------------------------------------------------------------------
    # Package discovery
    # ------------------------------------------------------------------
    packages=find_packages(exclude=["build*", "dist*", "tests*", "*.egg-info"]),
    # Include the web/ frontend assets so the package is self-contained.
    package_data={
        "aether_forge": ["../web/**/*"],
    },
    include_package_data=True,

    # ------------------------------------------------------------------
    # Runtime dependencies (mirrors requirements.txt)
    # ------------------------------------------------------------------
    install_requires=[
        "eel>=0.14.0",
        "gevent>=22.10.0",
        "bottle>=0.12.0",
        "psutil>=5.9.0",
        "aiohttp>=3.8.0",
        "Pillow>=9.0.0",
        "requests>=2.28.0",
    ],
    extras_require={
        "win": ["pywebview>=4.0"],
        "dev": [
            "pytest>=7.0",
            "pytest-asyncio>=0.21",
            "black",
            "ruff",
            "mypy",
        ],
    },

    # ------------------------------------------------------------------
    # Entry points
    # ------------------------------------------------------------------
    entry_points={
        "console_scripts": [
            "aether-forge=aether_forge.main:main",
        ],
    },

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: Other/Proprietary License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Desktop Environment",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    keywords=[
        "AI",
        "swarm",
        "orchestration",
        "lore",
        "local LLM",
        "Ollama",
        "Eel",
        "desktop",
        "Windows",
        "SS4 Studios",
    ],
    zip_safe=False,
)
