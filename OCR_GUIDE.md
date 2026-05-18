## 文本识别 API 接入指南（百度 OCR）

本项目的小票文字识别使用百度智能云 OCR（Accurate 接口）。为避免浏览器直连产生 CORS 问题、并避免在前端暴露 Key/Secret，项目通过本地 `server.py` 提供同源代理接口：

- 浏览器端：请求 `POST /baidu/ocr`
- 本地服务：`server.py` 负责向百度 OCR 请求并返回识别结果

### 1. 获取 API Key / Secret Key

1. 注册并登录百度智能云
2. 进入控制台，开通「OCR 文字识别」服务
3. 在应用/鉴权信息中获取 `API Key` 与 `Secret Key`
4. 记得在服务列表找到【通用文字识别（高精度含位置版）】，点击右侧【应用授权】，授权给你的应用。

！！！！临时测试可以直接找我用我的就好了！！！！

### 2. 启动本地代理服务

在项目根目录运行（默认端口为 `9040`，也可自定义，但需与浏览器访问端口一致）：

```bash
PORT=9040 \
BAIDU_OCR_API_KEY="填写你的 API Key" \
BAIDU_OCR_SECRET_KEY="填写你的 Secret Key" \
python3 server.py
```

### 3. 打开或刷新页面

在浏览器打开（或刷新）：

- 如果是在 `PAYCLEAR2` 目录内启动 `server.py`：`http://localhost:9040/`
- 如果是在父目录启动 `python3 PAYCLEAR2/server.py`：`http://localhost:9040/PAYCLEAR2/`
- 如果自定义了 `PORT`，请把上面的 `9040` 替换成对应端口。

### 4. 常见问题

- 小票识别失败：优先检查 `localhost`、`PORT` 与页面路径是否一致。
- 快速自检：访问 `http://localhost:PORT/baidu/health`，确认 `ok=true` 且 `hasKeys=true`。

### 5. 部署说明！！！！！！！！！！！！！！！！！

本项目的【前端页面】可以直接部署到 GitHub Pages 等静态网站；但小票 OCR 依赖本地 `server.py` 作为百度 OCR 代理（`/baidu/ocr`），因此仅部署静态前端后，小票识别功能默认无法在外网直接使用。若需要让外网用户也能 OCR，需将 `server.py` 部署为可公网访问的后端地址，并处理 HTTPS/CORS，同时通过环境变量配置 `BAIDU_OCR_API_KEY/BAIDU_OCR_SECRET_KEY`（不要写进前端或仓库）。
