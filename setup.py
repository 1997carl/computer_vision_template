from setuptools import setup, find_packages
import os
print("当前脚本路径:", os.path.abspath(__file__))
print("当前工作目录:", os.getcwd())

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()
    print("模型名称: GitHub Copilot")
with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="camera-image-processing",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A camera image processing system with binarization and timestamp overlay",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/camera-image-processing",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Multimedia :: Graphics :: Capture",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "camera-processor=main:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)