# 心屿自评 · 手机端 App 使用与打包指南

本项目同时支持 **PWA 手机网页应用（苹果 iPhone / 安卓通用）** 与 **Capacitor 原生安卓工程（可云端一键生成 `.apk` 安装包）**。

---

## 方式一：最快体验 PWA 手机应用（iPhone & 安卓通用）

### 1. 本地 Wi-Fi 预览（电脑和手机连同一个 Wi-Fi）
在项目根目录运行：
```bash
node server.js
```
控制台会打印出局域网地址（例如 `http://192.168.x.x:8080`），用手机浏览器打开即可完整体验。

### 2. 部署成随时随地可安装的线上 PWA
将 `www/` 文件夹免费拖放上传到 **Cloudflare Pages**、**Netlify** 或 **Vercel**（自动带 HTTPS）：
- **安卓手机（Chrome / Edge）**：打开网址后，点击页面顶部的 **「📲 安装应用」** 按钮（或浏览器菜单 →「添加到主屏幕 / 安装应用」），桌面就会生成独立图标，全屏离线可用。
- **苹果手机（iPhone Safari）**：打开网址后，点击底部中间的 **「分享」** 图标 → 选择 **「添加到主屏幕」**，即可生成独立 App 图标并全屏运行。

---

## 方式二：零本机环境，GitHub 云端免费打包安卓 `.apk`

本机不需要安装十几 GB 的 Android Studio。工程已配好 `android/` 原生壳与 `.github/workflows/build-apk.yml` 自动打包流程：

1. 在 GitHub 上新建一个仓库（公开或私有均可）。
2. 将本项目推送到 GitHub（`.gitignore` 已自动排除 `node_modules/` 与 `P1.jpg`）：
   ```bash
   git init
   git add .
   git commit -m "init xinyu mental health app"
   git branch -M main
   git remote add origin https://github.com/你的用户名/你的仓库名.git
   git push -u origin main
   ```
3. 打开 GitHub 仓库顶部的 **Actions** 页面，等待 **Build Android APK** 工作流跑完（约 2–4 分钟，显示绿色对勾 ✅）。
4. 点进该次构建记录，在页面最下方的 **Artifacts** 区域下载 **`xinyu-mental-health-apk`**，解压即可得到 `app-debug.apk`，发送到安卓手机点击安装即可！

---

## 后续修改题目或界面后的同步步骤

平时只需修改根目录的 `index.html`，改完后在项目根目录执行：
```bash
npm.cmd run cap:sync
```
该命令会自动把最新 `index.html` 同步到 `www/index.html` 与 `android/app/src/main/assets/public/`；重新推送代码到 GitHub 即可自动触发打包新版 APK。
