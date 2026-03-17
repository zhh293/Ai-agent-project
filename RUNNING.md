# 智能体项目启动与功能验证指南

本文档提供从环境准备、依赖安装、配置到启动及功能验证的完整步骤，确保你能顺利运行该项目的所有功能（包括浏览器自动化）。

---

## 1. 环境准备

确保你已安装以下基础环境：
- **Python 3.10+** (建议使用 Conda 或 venv)
- **Node.js 18+** (用于前端)
- **Microsoft Edge 浏览器** (或手动安装 Playwright Chromium)

### 推荐：创建虚拟环境
```bash
# 如果使用 Conda
conda create -n ai_agent python=3.10
conda activate ai_agent
```

---

## 2. 后端安装与配置

### 2.1 安装 Python 依赖
在项目根目录下执行：
```bash
pip install -r requirements.txt
pip install playwright
```

### 2.2 安装浏览器内核 (关键步骤)
为确保 `browser_action` (浏览器自动化) 功能可用，请手动安装 Chromium：
```bash
python -m playwright install chromium
```
> **注意**：如果下载慢，可尝试挂梯子或直接使用本机已安装的 Microsoft Edge (代码已做自动回退兼容)。

### 2.3 配置环境变量
在项目根目录新建 `.env` 文件（或设置系统环境变量），填入你的 OpenRouter Key：

```ini
# .env
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENROUTER_MODEL=openai/gpt-4o-mini
OPENROUTER_APP_URL=http://localhost:5173
OPENROUTER_APP_NAME=AIAgentLocal
```
> **注意**：如果不配置 Key，后端会默认使用 `sk-fake`，导致无法真正调用模型。

---

## 3. 前端安装

进入 `frontend` 目录安装依赖：
```bash
cd frontend
npm install
```

---

## 4. 启动项目

需要分别启动后端和前端。

### 4.1 启动后端 (API 服务)
在项目根目录下：
```bash
# Windows
python app/main.py

# 或者使用 uvicorn 直接启动
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
后端启动成功后会监听 `http://localhost:8000`。

### 4.2 启动前端 (界面)
在 `frontend` 目录下：
```bash
npm run dev
```
前端启动后访问终端显示的地址（通常是 `http://localhost:5173`）。

---

## 5. 功能验证清单

### 5.1 基础对话
1. 打开前端页面。
2. 输入 `你好` 并发送。
3. **预期**：AI 能正常回复，且右侧 "Event Feed" 有流式日志滚动。

### 5.2 浏览器自动化 (Playwright)
1. 输入指令：`帮我打开 bilibili.com 并截图`。
2. **预期**：
   - 触发 `Approval Required` 弹窗（审批）。
   - 点击 **Approve**。
   - AI 调用 `browser_action` 打开浏览器。
   - 几秒后，对话框内显示 B 站截图。
   - 右侧 "Visual Trace" 面板出现新的浏览器操作记录。

### 5.3 命令行工具 (Shell)
1. 输入指令：`执行 ls 命令查看当前目录文件`。
2. **预期**：
   - 触发审批弹窗。
   - 确认后，AI 返回当前目录下的文件列表。

---

## 6. 常见问题排查

**Q: 浏览器报错 `Executable doesn't exist`**
A: 请确保执行了 `python -m playwright install chromium`。

**Q: 审批确认后 500 报错**
A: 这是早期版本问题，最新代码已修复。如果遇到，请确保后端代码已更新至最新。

**Q: 模型回复空或报错 403**
A: 检查 `.env` 中的 `OPENROUTER_API_KEY` 是否正确，且该 Key 有权访问配置的模型。
