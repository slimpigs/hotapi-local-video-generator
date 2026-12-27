import os
import json
import requests
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 15 * 1024 * 1024  # 15MB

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

# 模型配置：同时支持文生视频和图生视频
MODELS = {
    "w3.0-spicy": {
        "name": "Wan 3.0 Spicy (便宜)",
        "resolutions": ["480p", "720p", "1080p"],
        "durations": list(range(2, 31)),
        "default_res": "480p",
        "t2v": "w3.0-spicy/text-to-video",
        "i2v": "w3.0-spicy/image-to-video",
    },
    "seedance-2.6-flash-spicy": {
        "name": "Seedance 2.6 Flash (性价比)",
        "resolutions": ["480p", "720p", "1080p"],
        "durations": list(range(4, 31)),
        "default_res": "480p",
        "t2v": "seedance-2.6-flash-spicy/text-to-video",
        "i2v": "seedance-2.6-flash-spicy/image-to-video",
    },
    "seedance-2.5-spicy": {
        "name": "Seedance 2.5 Spicy",
        "resolutions": ["480p", "720p", "1080p", "4k"],
        "durations": list(range(4, 31)),
        "default_res": "720p",
        "t2v": "seedance-2.5-spicy/text-to-video",
        "i2v": "seedance-2.5-spicy/image-to-video",
    },
    "seedance-2.6-spicy": {
        "name": "Seedance 2.6 Spicy (高质量)",
        "resolutions": ["720p", "1080p", "4k"],
        "durations": list(range(4, 31)),
        "default_res": "720p",
        "t2v": "seedance-2.6-spicy/text-to-video",
        "i2v": "seedance-2.6-spicy/image-to-video",
    },
    "happywan-spicy": {
        "name": "HappyWan Spicy",
        "resolutions": ["480p", "720p", "1080p"],
        "durations": list(range(2, 46)),
        "default_res": "480p",
        "t2v": "happywan-spicy/text-to-video",
        "i2v": "happywan-spicy/image-to-video",
    },
}

def upload_to_hotapi(file_storage, api_key):
    """上传本地图片到 HotAPI，返回 HTTPS URL"""
    url = f"{HOTAPI_BASE}/uploads"
    headers = {"Authorization": f"Bearer {api_key}"}
    files = {"file": (secure_filename(file_storage.filename) or "image.jpg", file_storage.stream, file_storage.content_type or "image/jpeg")}
    resp = requests.post(url, headers=headers, files=files, timeout=60)
    if resp.status_code != 200:
        raise Exception(f"图片上传失败 ({resp.status_code}): {resp.text}")
    data = resp.json()
    return data["url"]

@app.route("/")
def index():
    return render_template("index.html", models=MODELS, has_key=bool(config.get("api_key")))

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

    # 支持 JSON 和 multipart
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form.to_dict()
        image_file = request.files.get("image")
    else:
        data = request.json or {}
        image_file = None

    mode = data.get("mode", "t2v")  # t2v 或 i2v
    model_key = data.get("model", "w3.0-spicy")
    prompt = data.get("prompt", "").strip()
    duration = int(data.get("duration_seconds", 5))
    resolution = data.get("resolution", "480p")
    ratio = data.get("ratio", "16:9")
    generate_audio = str(data.get("generate_audio", "true")).lower() in ("true", "1", "on")
    seed = data.get("seed")
    image_url_input = data.get("image_url", "").strip()  # 可选直接贴 URL

    if model_key not in MODELS:
        return jsonify({"error": "不支持的模型"}), 400

    model_info = MODELS[model_key]
    endpoint = model_info["i2v"] if mode == "i2v" else model_info["t2v"]

    payload = {
        "duration_seconds": duration,
        "resolution": resolution,
        "ratio": ratio,
        "generate_audio": generate_audio,
    }
    if prompt:
        payload["prompt"] = prompt
    if seed is not None and str(seed).strip():
        try:
            payload["seed"] = int(seed)
        except:
            pass

    # 处理图生视频的图片
    if mode == "i2v":
        final_image_url = None
        if image_file and image_file.filename:
            try:
                final_image_url = upload_to_hotapi(image_file, config["api_key"])
            except Exception as e:
                return jsonify({"error": str(e)}), 400
        elif image_url_input:
            final_image_url = image_url_input
        else:
            return jsonify({"error": "图生视频需要上传图片或填写图片 URL"}), 400

        payload["image_url"] = final_image_url
    else:
        if not prompt:
            return jsonify({"error": "文生视频需要填写提示词"}), 400

    url = f"{HOTAPI_BASE}/{endpoint}"
    headers = {
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json",
    }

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
            "video_url": None,
            "actual_credits": task.get("actual_credits_cost"),
        }

        if task.get("status") == "succeeded":
            assets = task.get("output", {}).get("assets", [])
            for a in assets:
                url_val = a.get("url", "")
                if a.get("type") == "video" or url_val.endswith((".mp4", ".mov")):
                    result["video_url"] = url_val
                    break
            if not result["video_url"] and assets:
                result["video_url"] = assets[0].get("url")

        if task.get("status") == "failed":
            err = task.get("error", {})
            result["error"] = err.get("message", "生成失败")

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("=" * 50)
    print("HotAPI 本地视频生成器 (文生 + 图生) 已启动")
    print("同一局域网设备可通过以下地址访问：")
    import socket
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print(f"  http://{local_ip}:5000")
    except:
        print("  http://你的电脑IP:5000")
    print("本机访问：http://127.0.0.1:5000")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=False)
