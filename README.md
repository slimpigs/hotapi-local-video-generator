# HotAPI 本地生成器 · MIL-SPEC

本地局域网可用的 HotAPI 生成工具，支持文生视频、图生视频、文生图、图生图。

UI 采用 phosphor-green 黑客终端风格（MIL-SPEC），带 CRT 扫描线、数字雨、glitch 标题和启动序列。

## 功能

- **视频**：文生视频 / 图生视频（Wan 3.0、Seedance 系列、HappyWan）
- **图像**：文生图 / 图生图（Z-Image、Seedream 5.0 Flash / Lite）
- Seedance 图生视频自动不传 `ratio`（修复 unknown field 错误）
- 图生图使用正确的 `aspect_ratio` 字段（可选，auto 时不传）
- API Key 本地保存（config.json 或环境变量）
- 自动轮询任务状态，完成后直接播放视频或显示图片
- 同一局域网设备可访问

## 安装与运行

```bash
pip install -r requirements.txt

# 推荐设置环境变量
export HOTAPI_API_KEY="hk_live_你的密钥"   # macOS / Linux
# Windows PowerShell: $env:HOTAPI_API_KEY="hk_live_..."

python app.py
```

启动后会显示本机和局域网地址，例如：

```
LAN  →  http://192.168.1.100:5000
LOCAL →  http://127.0.0.1:5000
```

同一 WiFi 下的手机、平板、其他电脑可直接访问。

## 注意事项

1. 费用按成功任务计费，请先确认余额。
2. 生成结果在 CDN 上保留 **7 天**，请及时下载。
3. 上传的参考图片 24 小时后自动删除。
4. 不要分享 `config.json`。
5. 图生视频时，Wan 推荐用 Adaptive ratio 以减少人物漂移。

## 支持的模型

### 视频
- w3.0-spicy (Wan 3.0)
- seedance-2.6-flash-spicy
- seedance-2.5-spicy
- seedance-2.6-spicy
- happywan-spicy

### 图像
- z-image-spicy
- seedream-5.0-flash-spicy
- seedream-5.0-lite-spicy

---

需要 API Key：https://hotapi.ai
