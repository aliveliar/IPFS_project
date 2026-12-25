import base64, os, uuid
from datetime import datetime, timezone
import requests
from flask import Flask, Response, jsonify, request

app = Flask(__name__)
NODE = os.getenv("IPFS_NODE", "http://localhost:8001")

@app.get("/")
def index():
    html = '''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Uploader</title>
<h1>Uploader</h1><p>Создание файла и отправка на IPFS-ноду.</p>
<button id="generate">Сгенерировать и загрузить файл</button><pre id="result"></pre>
<h2>Загрузить свой файл</h2><form id="upload"><input type="file" name="file" required><button>Загрузить</button></form>
<script>
const out=document.querySelector('#result');
document.querySelector('#generate').onclick=async()=>{let r=await fetch('/generate',{method:'POST'});out.textContent=JSON.stringify(await r.json(),null,2)};
document.querySelector('#upload').onsubmit=async e=>{e.preventDefault();let r=await fetch('/files',{method:'PUT',body:new FormData(e.target)});out.textContent=JSON.stringify(await r.json(),null,2)};
</script></html>'''
    return Response(html, mimetype="text/html")

@app.post("/generate")
def generate():
    content = ("Учебный файл, созданный сервисом uploader.\\n"
               f"Время UTC: {datetime.now(timezone.utc).isoformat()}\\n"
               f"Идентификатор: {uuid.uuid4()}\\n").encode()
    try:
        r = requests.put(f"{NODE}/files", files={"file": ("generated.txt", content, "text/plain")}, timeout=30)
        r.raise_for_status()
        result = r.json()
        result.update(filename="generated.txt", content_base64=base64.b64encode(content).decode())
        return jsonify(result), 201
    except requests.RequestException:
        return {"error": "Не удалось загрузить файл на IPFS-ноду"}, 502

@app.put("/files")
def upload():
    if "file" not in request.files: return {"error": "Expected multipart field 'file'"}, 400
    f = request.files["file"]
    try:
        r = requests.put(f"{NODE}/files", files={"file": (f.filename or "upload.bin", f.stream)}, timeout=60)
        return Response(r.content, status=r.status_code, content_type=r.headers.get("Content-Type", "application/json"))
    except requests.RequestException:
        return {"error": "Не удалось связаться с IPFS-нодой"}, 502

@app.get("/files/<key>")
def download(key):
    try:
        r = requests.get(f"{NODE}/files/{key}", timeout=60)
        return Response(r.content, status=r.status_code, content_type=r.headers.get("Content-Type", "application/octet-stream"))
    except requests.RequestException:
        return {"error": "Не удалось связаться с IPFS-нодой"}, 502

@app.get("/openapi.yaml")
def openapi():
    return Response(open("docs/uploader.yaml", encoding="utf-8").read(), mimetype="text/yaml")

@app.get("/docs")
def swagger():
    html = '''<!doctype html><html><head><title>Uploader API</title>
<link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist/swagger-ui.css"></head>
<body><div id="swagger-ui"></div><script src="https://unpkg.com/swagger-ui-dist/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({url:"/openapi.yaml",dom_id:"#swagger-ui"});</script></body></html>'''
    return Response(html, mimetype="text/html")

if __name__ == "__main__": app.run(host="0.0.0.0", port=5001)
