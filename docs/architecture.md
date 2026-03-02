# 架构设计文档

## 1. 系统架构概述

### 1.1 设计原则
- **高内聚低耦合**: 模块功能单一，模块间通过清晰接口通信
- **可扩展性**: 易于添加新的图像处理算法或UI组件
- **可维护性**: 代码结构清晰，便于调试和修改
- **性能优先**: 保证实时处理性能，减少延迟

### 1.2 架构风格
采用**分层架构**和**模块化设计**，分为以下层次：
1. **表示层**: 用户界面和交互
2. **业务逻辑层**: 图像处理和控制逻辑
3. **数据访问层**: 摄像头访问和文件操作
4. **基础设施层**: 配置管理和日志记录

## 2. 系统组件设计

### 2.1 组件图
```
┌─────────────────────────────────────────────────────────┐
│                   用户界面 (UI Layer)                    │
├─────────────────────────────────────────────────────────┤
│ 显示模块 │ 控制面板 │ 状态显示 │ 事件处理 │              │
└─────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────┐
│                业务逻辑层 (Business Logic)               │
├─────────────────────────────────────────────────────────┤
│ 图像处理管道 │ 时间戳管理 │ 配置管理 │ 状态管理 │        │
└─────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────┐
│                数据访问层 (Data Access)                  │
├─────────────────────────────────────────────────────────┤
│ 摄像头接口 │ 文件存储 │ 图像缓存 │ 日志记录 │           │
└─────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────┐
│                基础设施层 (Infrastructure)               │
├─────────────────────────────────────────────────────────┤
│ OpenCV │ PyGame │ NumPy │ OS │ 文件系统 │               │
└─────────────────────────────────────────────────────────┘
```

### 2.2 模块详细设计

#### 2.2.1 摄像头模块 (Camera Module)
**职责**:
- 管理摄像头设备连接和释放
- 捕获视频帧
- 调整摄像头参数
- 处理摄像头异常

**接口**:
```python
class CameraInterface:
    def open(self, device_id: int = 0) -> bool
    def close(self) -> None
    def read_frame(self) -> Optional[np.ndarray]
    def set_property(self, prop_id: int, value: float) -> bool
    def get_property(self, prop_id: int) -> float
    def is_opened(self) -> bool
```

#### 2.2.2 图像处理模块 (Image Processing Module)
**职责**:
- 图像二值化处理
- 时间戳叠加
- 图像格式转换
- 处理参数管理

**子模块**:
1. **二值化处理器** (BinarizationProcessor)
2. **时间戳叠加器** (TimestampOverlay)
3. **图像转换器** (ImageConverter)

**接口**:
```python
class ImageProcessor:
    def process(self, image: np.ndarray) -> np.ndarray
    def set_parameters(self, params: Dict[str, Any]) -> None
    def get_parameters(self) -> Dict[str, Any]
```

#### 2.2.3 用户界面模块 (UI Module)
**职责**:
- 显示原始和处理后的图像
- 提供用户控制界面
- 处理用户输入事件
- 显示系统状态信息

**组件**:
1. **图像显示组件** (ImageDisplay)
2. **控制面板组件** (ControlPanel)
3. **状态栏组件** (StatusBar)

**接口**:
```python
class UIInterface:
    def update_display(self, original: np.ndarray, processed: np.ndarray) -> None
    def update_status(self, status: Dict[str, str]) -> None
    def get_events(self) -> List[UIEvent]
    def is_running(self) -> bool
```

#### 2.2.4 工具模块 (Utils Module)
**职责**:
- 配置文件管理
- 日志记录
- 文件操作
- 工具函数

**子模块**:
1. **配置管理器** (ConfigManager)
2. **日志记录器** (Logger)
3. **文件管理器** (FileManager)

## 3. 数据流设计

### 3.1 正常处理流程
```
摄像头捕获 → 原始图像 → 时间戳叠加 → 二值化处理 → 显示/保存
       │          │           │           │          │
       │          │           │           │          └─→ 用户界面显示
       │          │           │           └─→ 参数配置
       │          │           └─→ 时间配置
       │          └─→ 图像缓存
       └─→ 设备状态监控
```

### 3.2 控制流
```
用户输入 → 事件处理 → 业务逻辑 → 配置更新 → 模块调整
   │          │           │           │          │
   │          │           │           │          └─→ 参数生效
   │          │           │           └─→ 配置保存
   │          │           └─→ 状态更新
   │          └─→ UI刷新
   └─→ 系统响应
```

## 4. 接口设计

### 4.1 模块间接口
1. **Camera → ImageProcessor**: 原始图像数据 (numpy array)
2. **ImageProcessor → UI**: 处理后的图像数据 (numpy array)
3. **UI → Controller**: 用户事件 (按键、鼠标点击等)
4. **Controller → All Modules**: 配置参数和状态指令

### 4.2 外部接口
1. **摄像头硬件接口**: 通过OpenCV VideoCapture
2. **文件系统接口**: 通过Python标准库
3. **用户界面接口**: 通过Pygame或Tkinter

## 5. 数据结构设计

### 5.1 核心数据结构
```python
@dataclass
class ImageFrame:
    """图像帧数据结构"""
    timestamp: datetime
    original: np.ndarray
    processed: np.ndarray
    metadata: Dict[str, Any]

@dataclass
class SystemConfig:
    """系统配置数据结构"""
    camera_device_id: int = 0
    resolution: Tuple[int, int] = (640, 480)
    binarization_threshold: int = 128
    timestamp_position: Tuple[int, int] = (10, 30)
    save_path: str = "data/output"
```

### 5.2 配置数据结构
```yaml
camera:
  device_id: 0
  width: 640
  height: 480
  fps: 30

processing:
  binarization:
    method: "global"
    threshold: 128
    max_value: 255
  timestamp:
    position: [10, 30]
    font_scale: 0.7
    color: [255, 255, 255]
    thickness: 2

ui:
  window_width: 1280
  window_height: 480
  refresh_rate: 30

system:
  save_path: "data/output"
  log_level: "INFO"
```

## 6. 错误处理设计

### 6.1 异常分类
1. **设备异常**: 摄像头无法打开、断开连接等
2. **处理异常**: 图像处理失败、参数无效等
3. **IO异常**: 文件保存失败、配置读取失败等
4. **UI异常**: 窗口创建失败、渲染错误等

### 6.2 恢复策略
1. **摄像头异常**: 尝试重连，最多3次，间隔1秒
2. **处理异常**: 跳过当前帧，记录错误日志
3. **IO异常**: 使用默认配置或上一次成功值
4. **UI异常**: 尝试重新初始化，失败则退出

## 7. 性能设计

### 7.1 优化策略
1. **图像缓存**: 避免重复内存分配
2. **异步处理**: UI刷新与图像处理分离
3. **资源复用**: 重用OpenCV和Pygame资源
4. **懒加载**: 按需加载模块和资源

### 7.2 性能指标
1. **帧率**: ≥30fps
2. **处理延迟**: <100ms
3. **内存占用**: <500MB
4. **启动时间**: <5秒

## 8. 部署设计

### 8.1 环境要求
- Python 3.8+
- OpenCV 4.8+
- NumPy 1.24+
- Pygame 2.5+

### 8.2 安装方式
1. **源码安装**: `pip install -e .`
2. **包安装**: `pip install camera-image-processing`
3. **可执行文件**: 通过PyInstaller打包

### 8.3 目录结构
```
project/
├── src/                    # 源代码
├── tests/                  # 测试代码
├── docs/                   # 文档
├── scripts/                # 脚本
├── config/                 # 配置
├── data/                   # 数据
└── dist/                   # 发布包
```

## 9. 测试设计

### 9.1 测试策略
1. **单元测试**: 测试每个模块的功能
2. **集成测试**: 测试模块间协作
3. **系统测试**: 测试完整业务流程
4. **性能测试**: 测试系统性能指标

### 9.2 测试工具
- pytest: 测试框架
- pytest-cov: 测试覆盖率
- unittest.mock: 模拟测试