"""
Setup script for Pixibox 3D Blender Plugin
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="pixibox-3d-blender",
    version="2.0.0",
    author="Pixibox.ai",
    author_email="dev@pixibox.ai",
    description="Pixibox 3D - AI-powered 3D model generation for Blender",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/pixibox/pixibox-3d-blender",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Multimedia :: Graphics :: 3D",
        "Topic :: Multimedia :: Graphics :: 3D Modeling",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.10",
    install_requires=[
        "Pillow>=9.0.0",
        "websocket-client>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=22.0.0",
            "isort>=5.0.0",
            "flake8>=4.0.0",
            "mypy>=0.950",
        ],
    },
    entry_points={
        "console_scripts": [
            "pixibox-addon=pixibox_addon.cli:main",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/pixibox/pixibox-3d-blender/issues",
        "Documentation": "https://docs.pixibox.ai/blender",
        "Source Code": "https://github.com/pixibox/pixibox-3d-blender",
    },
)
