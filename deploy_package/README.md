# DemoShot - 部署指南

## 方式1：ModelScope 魔搭（推荐，国内可访问）

1. 打开 https://www.modelscope.cn/ 注册账号
2. 进入"我的 → 我的Studio → 创建Studio"
3. 名称填 `demoshot`，运行环境选 `Python 3.10`，类型选 `空白`
4. 创建后，把本目录所有文件上传（拖拽到文件管理器）
5. 在终端执行：
   ```
   pip install -r requirements.txt
   streamlit run app.py --server.port 7860
   ```
6. 在"设置"里把启动命令设为上面的命令
7. 完成！访问 https://demoshot.modelscope.cn

## 方式2：另一台电脑本地运行

```bash
pip install -r requirements.txt
streamlit run app.py --server.port 8501
# 浏览器打开 http://localhost:8501
```

## 文件结构

```
app.py           ← 网页界面
engine.py        ← 视频引擎
requirements.txt ← Python依赖
packages.txt     ← 系统依赖
```
