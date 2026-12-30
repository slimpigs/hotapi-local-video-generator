import os
import json
import requests
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20MB

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"api_key": os.getenv("HOTAPI_API_KEY", "")}

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

config = load_config()

HOTAPI_BASE = "https://api.hotapi.ai/v1"

# 视频模型
VIDEO_MODELS = {
    "w3.0-spicy": {
        "name": "Wan 3.0 Spicy",
        "resolutions": ["480p", "720p", "1080p"],
        "durations": list(range(2, 31)),
        "default_res": "480p",
        "t2v": "w3.0-spicy/text-to-video",
        "i2v": "w3.0-spicy/image-to-video",
        "no_ratio_on_i2v": False,
    },
    "seedance-2.6-flash-spicy": {
        "name": "Seedance 2.6 Flash",
        "resolutions": ["480p", "720p", "1080p"],
        "durations": list(range(4, 31)),
        "default_res": "480p",
        "t2v": "seedance-2.6-flash-spicy/text-to-video",
        "i2v": "seedance-2.6-flash-spicy/image-to-video",
        "no_ratio_on_i2v": True,
    },
    "seedance-2.5-spicy": {
        "name": "Seedance 2.5 Spicy",
        "resolutions": ["480p", "720p", "1080p", "4k"],
        "durations": list(range(4, 31)),
        "default_res": "720p",
        "t2v": "seedance-2.5-spicy/text-to-video",
        "i2v": "seedance-2.5-spicy/image-to-video",
        "no_ratio_on_i2v": False,
    },
    "seedance-2.6-spicy": {
        "name": "Seedance 2.6 Spicy",
        "resolutions": ["720p", "1080p", "4k"],
        "durations": list(range(4, 31)),
        "default_res": "720p",
        "t2v": "seedance-2.6-spicy/text-to-video",
        "i2v": "seedance-2.6-spicy/image-to-video",
        "no_ratio_on_i2v": True,
    },
    "happywan-spicy": {
        "name": "HappyWan Spicy",
        "resolutions": ["480p", "720p", "1080p"],
        "durations": list(range(2, 46)),
        "default_res": "480p",
        "t2v": "happywan-spicy/text-to-video",
        "i2v": "happywan-spicy/image-to-video",
        "no_ratio_on_i2v": False,
    },
}

# 图像模型
IMAGE_MODELS = {
    "z-image-spicy": {
        "name": "Z-Image Spicy ($0.026) · T2I",
        "t2i": "z-image-spicy",
        "i2i": None,
        "sizes": ["1024x1536", "1024x1024", "1536x1024", "768x1024"],
        "default_size": "1024x1536",
    },
    "seedream-5.0-flash-spicy": {
        "name": "Seedream 5.0 Flash ($0.024) · T2I/I2I",
        "t2i": "seedream-5.0-flash-spicy/text-to-image",
        "i2i": "seedream-5.0-flash-spicy/image-edit",
        "sizes": ["1K", "1.5K", "2K"],
        "default_size": "2K",
    },
    "seedream-5.0-lite-spicy": {
        "name": "Seedream 5.0 Lite ($0.06) · T2I/I2I",
        "t2i": "seedream-5.0-lite-spicy/text-to-image",
        "i2i": "seedream-5.0-lite-spicy/image-edit",
        "sizes": ["2K", "3K", "4K"],
        "default_size": "2K",
    },
    "seedream-5.0-pro-spicy": {
        "name": "Seedream 5.0 Pro ($0.12) · T2I/I2I",
        "t2i": "seedream-5.0-pro-spicy/text-to-image",
        "i2i": "seedream-5.0-pro-spicy/image-edit",
        "sizes": ["2K", "3K", "4K"],
        "default_size": "2K",
    },
    "seedream-5.5-spicy": {
        "name": "Seedream 5.5 ($0.035+) · T2I/I2I",
        "t2i": "seedream-5.5-spicy/text-to-image",
        "i2i": "seedream-5.5-spicy/image-edit",
        "sizes": ["1K", "1.5K", "2K", "4K"],
        "default_size": "2K",
    },
    "qwen-image-edit-spicy": {
        "name": "Qwen Image Edit ($0.08) · I2I only",
        "t2i": None,
        "i2i": "qwen-image-edit-spicy",
        "sizes": ["auto"],
        "default_size": "auto",
    },
    "qwen-image-3.0-spicy": {
        "name": "Qwen Image 3.0 ($0.045+) · T2I/I2I",
        "t2i": "qwen-image-3.0-spicy/text-to-image",
        "i2i": "qwen-image-3.0-spicy/image-edit",
        "sizes": ["1K", "2K"],
        "default_size": "1K",
    },
    "qwen-image-3.0-pro-spicy": {
        "name": "Qwen Image 3.0 Pro ($0.06+) · T2I/I2I",
        "t2i": "qwen-image-3.0-pro-spicy/text-to-image",
        "i2i": "qwen-image-3.0-pro-spicy/image-edit",
        "sizes": ["1K", "2K"],
        "default_size": "1K",
    },
}

def upload_to_hotapi(file_storage, api_key):
    url = f"{HOTAPI_BASE}/uploads"
    headers = {"Authorization": f"Bearer {api_key}"}
    files = {"file": (secure_filename(file_storage.filename) or "image.jpg", file_storage.stream, file_storage.content_type or "image/jpeg")}
    resp = requests.post(url, headers=headers, files=files, timeout=60)
    if resp.status_code != 200:
        raise Exception(f"图片上传失败 ({resp.status_code}): {resp.text}")
    return resp.json()["url"]

@app.route("/")
def index():
    return render_template(
        "index.html",
        video_models=VIDEO_MODELS,
        image_models=IMAGE_MODELS,
        has_key=bool(config.get("api_key"))
    )

@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    global config
    if request.method == "POST":
        data = request.json or {}
        key = data.get("api_key", "").strip()
        if key:
            config["api_key"] = key
            save_config(config)
        return jsonify({"ok": True, "has_key": bool(config.get("api_key"))})
    return jsonify({"has_key": bool(config.get("api_key"))})

@app.route("/api/generate", methods=["POST"])
def generate():
    if not config.get("api_key"):
        return jsonify({"error": "请先设置 HotAPI API Key"}), 400

    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form.to_dict()
        image_file = request.files.get("image")
    else:
        data = request.json or {}
        image_file = None

    mode = data.get("mode", "t2v")  # t2v / i2v / t2i / i2i
    model_key = data.get("model", "w3.0-spicy")
    prompt = data.get("prompt", "").strip()
    seed = data.get("seed")

    headers = {
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json",
    }

    payload = {}
    endpoint = ""

    # ---------- 视频 ----------
    if mode in ("t2v", "i2v"):
        if model_key not in VIDEO_MODELS:
            return jsonify({"error": "不支持的视频模型"}), 400
        info = VIDEO_MODELS[model_key]
        endpoint = info["i2v"] if mode == "i2v" else info["t2v"]

        duration = int(data.get("duration_seconds", 5))
        resolution = data.get("resolution", info["default_res"])
        ratio = data.get("ratio", "16:9")
        generate_audio = str(data.get("generate_audio", "true")).lower() in ("true", "1", "on")

        payload = {
            "duration_seconds": duration,
            "resolution": resolution,
            "generate_audio": generate_audio,
        }
        # Seedance 图生视频不接受 ratio
        if not (mode == "i2v" and info.get("no_ratio_on_i2v")):
            if ratio and ratio != "adaptive":
                payload["ratio"] = ratio

        if prompt:
            payload["prompt"] = prompt
        if seed and str(seed).strip():
            try:
                payload["seed"] = int(seed)
            except:
                pass

        if mode == "i2v":
            final_image_url = None
            if image_file and image_file.filename:
                try:
                    final_image_url = upload_to_hotapi(image_file, config["api_key"])
                except Exception as e:
                    return jsonify({"error": str(e)}), 400
            elif data.get("image_url", "").strip():
                final_image_url = data["image_url"].strip()
            else:
                return jsonify({"error": "图生视频需要上传图片或填写图片 URL"}), 400
            payload["image_url"] = final_image_url
        else:
            if not prompt:
                return jsonify({"error": "文生视频需要填写提示词"}), 400

    # ---------- 图像 ----------
    elif mode in ("t2i", "i2i"):
        if model_key not in IMAGE_MODELS:
            return jsonify({"error": "不支持的图像模型"}), 400
        info = IMAGE_MODELS[model_key]
        endpoint = info["i2i"] if mode == "i2i" else info["t2i"]
        if mode == "i2i" and not endpoint:
            return jsonify({"error": "该模型不支持图生图"}), 400

        size = data.get("size", info.get("default_size", ""))
        aspect_ratio = data.get("aspect_ratio", "")

        if "z-image" in model_key:
            # Z-Image 用 width/height
            if "x" in str(size):
                w, h = size.split("x")
                payload["width"] = int(w)
                payload["height"] = int(h)
            else:
                payload["width"] = 1024
                payload["height"] = 1536
        elif model_key == "qwen-image-edit-spicy":
            # Qwen Image Edit 不需要 size / aspect_ratio，输出跟源图走
            pass
        else:
            if size and size != "auto":
                payload["size"] = size
            if aspect_ratio and aspect_ratio != "auto":
                payload["aspect_ratio"] = aspect_ratio

        if prompt:
            payload["prompt"] = prompt
        if seed and str(seed).strip():
            try:
                payload["seed"] = int(seed)
            except:
                pass

        if mode == "i2i":
            final_image_url = None
            if image_file and image_file.filename:
                try:
                    final_image_url = upload_to_hotapi(image_file, config["api_key"])
                except Exception as e:
                    return jsonify({"error": str(e)}), 400
            elif data.get("image_url", "").strip():
                final_image_url = data["image_url"].strip()
            else:
                return jsonify({"error": "图生图需要上传图片或填写图片 URL"}), 400
            payload["image"] = final_image_url
        else:
            if not prompt:
                return jsonify({"error": "文生图需要填写提示词"}), 400

    else:
        return jsonify({"error": "未知模式"}), 400

    url = f"{HOTAPI_BASE}/{endpoint}"
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=90)
        if resp.status_code not in (200, 202):
            try:
                err = resp.json()
                msg = err.get("error", {}).get("message", resp.text)
            except:
                msg = resp.text
            return jsonify({"error": f"提交失败 ({resp.status_code}): {msg}"}), 400

        task = resp.json()
        return jsonify({
            "task_id": task.get("id"),
            "status": task.get("status"),
            "estimated_credits": task.get("estimated_credits_cost"),
            "mode": mode,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/status/<task_id>")
def status(task_id):
    if not config.get("api_key"):
        return jsonify({"error": "未设置 API Key"}), 400

    url = f"{HOTAPI_BASE}/tasks/{task_id}"
    headers = {"Authorization": f"Bearer {config['api_key']}"}

    try:
        resp = requests.get(url, headers=headers, timeout=30)
        if resp.status_code != 200:
            return jsonify({"error": f"查询失败: {resp.text}"}), 400

        task = resp.json()
        result = {
            "status": task.get("status"),
            "error": None,
            "media_url": None,
            "media_type": None,
            "actual_credits": task.get("actual_credits_cost"),
        }

        if task.get("status") == "succeeded":
            assets = task.get("output", {}).get("assets", [])
            for a in assets:
                url_val = a.get("url", "")
                typ = a.get("type", "")
                if typ == "video" or url_val.endswith((".mp4", ".mov")):
                    result["media_url"] = url_val
                    result["media_type"] = "video"
                    break
                if typ == "image" or url_val.endswith((".png", ".jpg", ".jpeg", ".webp")):
                    result["media_url"] = url_val
                    result["media_type"] = "image"
                    break
            if not result["media_url"] and assets:
                result["media_url"] = assets[0].get("url")
                result["media_type"] = "image"

        if task.get("status") == "failed":
            err = task.get("error", {})
            result["error"] = err.get("message", "生成失败")

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("=" * 56)
    print("  HOTAPI // LOCAL GENERATOR  ·  MIL-SPEC")
    print("=" * 56)
    print("同一局域网设备可通过以下地址访问：")
    import socket
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print(f"  LAN  →  http://{local_ip}:5000")
    except:
        print("  LAN  →  http://你的电脑IP:5000")
    print("  LOCAL →  http://127.0.0.1:5000")
    print("=" * 56)
    app.run(host="0.0.0.0", port=5000, debug=False)
