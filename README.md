# Camera Image Processing System
#项目fix版本
## 项目概述
这是一个基于Python的摄像头图像处理系统，能够实时捕获摄像头图像，进行二值化处理，添加时间戳，并在前端界面显示处理结果。

## 功能特性
- 实时摄像头图像捕获
- 图像二值化处理
- 时间戳叠加显示
- 前端界面实时预览
- 处理结果保存到文件系统
- 模块化设计，支持扩展

## 项目结构
```
camera-image-processing/
├── src/                    # 源代码目录
│   ├── main.py            # 主程序入口
│   ├── camera/            # 摄像头模块
│   ├── image_processing/  # 图像处理模块
│   ├── ui/                # 用户界面模块
│   └── utils/             # 工具模块
├── tests/                 # 测试目录
├── docs/                  # 文档目录
├── scripts/               # 脚本目录
├── config/                # 配置文件目录
├── data/                  # 数据目录
│   ├── input/             # 输入图像
│   ├── output/            # 输出图像
│   └── logs/              # 日志文件
├── requirements.txt       # 依赖包列表
├── setup.py              # 安装脚本
└── README.md             # 项目说明
```

## 安装指南
1. 安装Python 3.8或更高版本
2. 克隆项目到本地
3. 安装依赖：`pip install -r requirements.txt`
4. 运行程序：`python src/main.py`

## 使用说明
1. 启动程序后，系统会自动检测并打开默认摄像头
2. 图像将实时显示在前端窗口中
3. 按 's' 键保存当前帧
4. 按 'q' 键退出程序

## 开发指南
- 遵循PEP 8代码规范
- 使用类型注解提高代码可读性
- 模块间通过接口进行通信
- 新增功能需添加相应的单元测试

## 许可证
MIT License