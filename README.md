# PDF 对比工具

一个用于比较两个 PDF 文件差异的 Web 应用，支持透明色块标注和多种视图模式。

## 功能特性

- 📄 **PDF 差异检测**：自动识别文本和视觉差异
- 🎨 **透明色块标注**：用红/绿/黄色块标注删除/新增/修改内容
- 👀 **多种视图模式**：
  - 左右并排对比
  - 合并重叠视图
- 🔍 **缩放控制**：自由调整查看比例
- 📱 **响应式设计**：支持桌面和移动设备
- 🌙 **暗色主题**：支持明/暗主题切换

## 安装

### 环境要求

- Python 3.8+
- pip

### 安装依赖

```bash
cd ~/comparePDF
pip install -r requirements.txt
```

## 使用方法

### 启动服务

```bash
source venv/bin/activate  # 激活虚拟环境
python app.py
```

服务将在 `http://localhost:9090` 启动。

### 使用步骤

1. 打开浏览器访问 `http://localhost:9090`
2. 上传两个要对比的 PDF 文件（可拖拽或点击选择）
3. 点击"开始对比"按钮
4. 查看对比结果：
   - 使用视图切换按钮切换左右对比/合并视图
   - 使用页面导航查看不同页面
   - 使用缩放控制调整显示大小
   - 查看差异列表了解具体变更

## 差异标注说明

| 颜色 | 含义 |
|------|------|
| 🔴 红色 | 删除的内容 |
| 🟢 绿色 | 新增的内容 |
| 🟡 黄色 | 修改的内容 |

## 技术栈

- **后端**: Python Flask
- **PDF 处理**: PyMuPDF (fitz)
- **图像处理**: Pillow
- **前端**: HTML5 / CSS3 / JavaScript

## 项目结构

```
comparePDF/
├── app.py              # Flask 主应用
├── pdf_processor.py    # PDF 处理模块
├── diff_engine.py      # 差异检测引擎
├── annotator.py        # 标注生成器
├── requirements.txt    # Python 依赖
├── templates/
│   └── index.html      # 主页面模板
└── static/
    ├── css/
    │   └── style.css   # 样式表
    └── js/
        └── main.js     # 前端脚本
```

## License

MIT
