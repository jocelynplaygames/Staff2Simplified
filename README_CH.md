# 五线谱转简谱系统

一个基于计算机视觉的五线谱识别和简谱转换系统。

## 功能特性

- ✅ **五线谱线条检测**: 准确识别五线谱的水平线条
- ✅ **谱号识别**: 自动识别高音谱号(G谱号)和低音谱号(F谱号)
- ✅ **五线谱配对**: 将高音谱号和低音谱号配对成完整的五线谱
- ✅ **图像标注**: 在原始图像上标注检测结果
- ✅ **详细报告**: 生成详细的检测报告

## 项目结构

```
piano/
├── correct_staff_detector.py    # 主要的五线谱检测器（推荐使用）
├── input_images/                # 输入图像目录
│   └── score.pdf               # 五线谱PDF文件
├── output_correct_staff/        # 检测结果输出目录
│   ├── page_1_correct_staff.png
│   ├── page_2_correct_staff.png
│   ├── ...
│   ├── page_1_correct_report.txt
│   ├── page_2_correct_report.txt
│   ├── ...
│   └── correct_summary_report.txt
├── utils/                       # 工具函数
├── src/                         # 源代码
└── README.md                    # 项目说明
```

## 安装依赖

```bash
# 创建虚拟环境
python -m venv python/venv

# 激活虚拟环境
# Windows:
python/venv/Scripts/activate
# Linux/Mac:
source python/venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

### 1. 准备输入文件

将五线谱PDF文件放在 `input_images/` 目录下，命名为 `score.pdf`。

### 2. 运行检测

```bash
# 激活虚拟环境
python/venv/Scripts/activate

# 运行五线谱检测
python correct_staff_detector.py
```

### 3. 查看结果

检测结果将保存在 `output_correct_staff/` 目录中：

- **标注图像**: `page_X_correct_staff.png` - 在原始图像上标注检测结果
- **详细报告**: `page_X_correct_report.txt` - 每页的详细检测信息
- **总体报告**: `correct_summary_report.txt` - 所有页面的统计信息

## 检测结果说明

### 标注颜色含义

- **绿色线条**: 高音谱号线条
- **红色线条**: 低音谱号线条
- **绿色圆点**: 高音谱号(G谱号)
- **红色圆点**: 低音谱号(F谱号)
- **彩色文字**: 五线谱编号

### 报告内容

- 检测到的五线谱数量
- 完整五线谱数量（高音+低音谱号配对）
- 不完整五线谱数量
- 每个五线谱的详细信息

## 技术特点

### 五线谱检测算法

1. **图像预处理**: 
   - 灰度转换
   - CLAHE对比度增强
   - 双边滤波降噪
   - 高斯模糊平滑

2. **线条检测**:
   - Canny边缘检测
   - 霍夫线变换检测水平线
   - 角度过滤（±3度内）

3. **线条分组**:
   - 基于间距聚类
   - 标准差分析
   - 最佳5线选择

4. **谱号识别**:
   - 模板匹配
   - 位置启发式
   - 阈值判断

5. **五线谱配对**:
   - 高音谱号+低音谱号组合
   - 距离约束（300像素内）
   - 位置排序

## 性能指标

- ✅ **准确率**: 成功检测到完整五线谱
- ✅ **稳定性**: 支持多页PDF处理
- ✅ **效率**: 快速处理高分辨率图像
- ✅ **可视化**: 清晰的标注和报告

## 系统要求

- Python 3.8+
- OpenCV 4.x
- NumPy
- PyMuPDF
- PIL/Pillow
- Matplotlib

## 更新日志

### v1.0.0 (当前版本)
- ✅ 实现五线谱线条检测
- ✅ 实现谱号识别和配对
- ✅ 实现图像标注功能
- ✅ 实现详细报告生成
- ✅ 支持多页PDF处理

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

## 许可证

MIT License 