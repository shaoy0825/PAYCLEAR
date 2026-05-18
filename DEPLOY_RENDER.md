# Render 发布说明

## 目标

- 一个长期可访问的 HTTPS 正式域名
- 前端和 `server.py` 同域部署
- 保留 `/baidu/ocr` OCR 代理能力
- 后续改代码后可自动更新网站

## 已准备好的文件

- `render.yaml`
- `server.py`
- `.gitignore`
- `requirements.txt`

## 第一步：创建 GitHub 仓库

1. 登录 GitHub
2. 新建一个仓库，例如 `payclear2`
3. 不要勾选自动生成 `README`

然后在本地项目目录执行：

```bash
git add .
git commit -m "Prepare PayClear2 for Render deployment"
git branch -M main
git remote add origin https://github.com/<你的GitHub用户名>/payclear2.git
git push -u origin main
```

## 第二步：在 Render 一键部署

1. 登录 Render
2. 点击 `New` -> `Blueprint`
3. 连接你的 GitHub
4. 选择刚才的 `payclear2` 仓库
5. 直接部署仓库根目录里的 `render.yaml`

## 第三步：填写环境变量

Render 会提示填写以下变量：

- `BAIDU_OCR_API_KEY`
- `BAIDU_OCR_SECRET_KEY`

填完后继续部署。

## 部署完成后

- Render 会生成正式网址，格式类似：

```text
https://<你的服务名>.onrender.com
```

- 前端页面和 OCR 接口都在同一个域名下
- 后续只要 `git push`，Render 就会自动重新部署

## 说明

- 普通用户只能访问网站，不能修改代码
- 代码修改权限只在你的 GitHub 仓库和 Render 账号内
- 如果使用 Render 免费套餐，服务空闲后可能休眠；若要更稳定常驻，建议改为付费套餐
