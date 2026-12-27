# HotAPI 本地视频生成器

一个简单的本地 Web 应用，可以在同一局域网内使用，通过 HotAPI 生成视频。

## 功能

- **文生视频**（Text-to-Video）
- **图生视频**（Image-to-Video）：上传本地图片或粘贴图片 URL 作为首帧
- 支持多个热门模型（Wan 3.0、Seedance 2.6 Flash / 2.5 / 2.6、HappyWan）
- 可调时长、分辨率、比例、Seed、是否生成音频
- 自动轮询任务状态，生成完成后直接播放
- API Key 保存在本地 `config.json`

## 安装与运行

### 1. 安装依赖

```bash
cd hotapi-video-app
pip install -r requirements.txt
```

### 2. 设置 API Key

**推荐方式**：设置环境变量

```bash
# Windows PowerShell
$env:HOTAPI_API_KEY="hk_live_你的密钥"

# Linux / macOS
export HOTAPI_API_KEY="hk_live_你的密钥"
```

也可以启动后在网页里直接输入并保存。

### 3. 启动

```bash
python app.py
```

启动后会显示本机和局域网地址，例如：

```
本机访问：http://127.0.0.1:5000
局域网访问：http://192.168.1.100:5000
```

同一 WiFi 下的手机、平板、其他电脑都可以直接访问使用。

## 图生视频说明

- 支持上传本地图片（JPEG/PNG/WebP）或直接填写图片 HTTPS URL。
- 本地图片会先上传到 HotAPI 的临时存储（24小时后自动删除），再作为视频首帧。
- 提示词在图生模式下为**可选**，主要用于描述画面如何运动。

## 注意事项

1. **费用**：视频按秒计费，不同模型和分辨率价格差异较大。请先确认余额。
2. **结果保留**：生成的视频在 CDN 上只保留 **7 天**，请及时下载。
3. **安全**：API Key 只存在你自己的电脑上，不要把 `config.json` 分享给别人。
4. **防火墙**：如果其他设备无法访问，请检查本机防火墙是否允许 5000 端口。

## 支持的模型

- `w3.0-spicy` — Wan 3.0（最便宜）
- `seedance-2.6-flash-spicy` — Seedance 2.6 Flash
- `seedance-2.5-spicy`
- `seedance-2.6-spicy` — 高质量
- `happywan-spicy`

---

需要 HotAPI Key 请前往：https://hotapi.ai
