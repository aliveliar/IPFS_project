import json, os
from flask import Flask, Response, abort, request
from ipfs_node.replication import fetch, replicate
from ipfs_node.storage import FileStorage, assemble_file, manifest_cid, split_file, valid_cid, verified

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024
storage = FileStorage(os.getenv("DATA_DIR", "./data"))

def internal():
    return request.headers.get("X-Replication") == "true"

def load(kind, key):
    if not valid_cid(key): abort(400, description="Invalid CID")
    value = storage.get_block(key) if kind == "blocks" else storage.get_manifest(key)
    if value is not None:
        if not verified(kind, key, value): abort(500, description="Stored content failed verification")
        return value
    if internal(): abort(404)
    value = fetch(kind, key)
    if value is None: abort(404)
    if kind == "blocks": storage.put_block(key, value)
    else: storage.put_manifest(key, value)
    return value

@app.put("/files")
def upload():
    if "file" not in request.files: return {"error": "Expected multipart field 'file'"}, 400
    data = request.files["file"].read()
    blocks, manifest = split_file(data)
    key = manifest_cid(manifest)
    if not replicate(blocks, key, manifest):
        return {"error": "Peer did not confirm replication", "cid": key}, 503
    storage.save_file(blocks, key, manifest)
    return {"cid": key, "size": len(data), "chunks": len(manifest["chunks"])}, 201

@app.put("/internal/files")
def receive_replica():
    if not internal(): abort(403)
    key = request.headers.get("X-Manifest-CID", "")
    if not valid_cid(key) or "manifest" not in request.files:
        return {"error": "Manifest and X-Manifest-CID are required"}, 400
    try: manifest = json.load(request.files["manifest"])
    except (ValueError, UnicodeDecodeError): return {"error": "Invalid manifest"}, 400
    if not verified("manifests", key, manifest): return {"error": "Manifest CID mismatch"}, 400
    expected, blocks = set(manifest["chunks"]), {}
    for field, uploaded in request.files.items():
        if field == "manifest": continue
        data = uploaded.read()
        if field not in expected or not verified("blocks", field, data):
            return {"error": f"Invalid block: {field}"}, 400
        blocks[field] = data
    if set(blocks) != expected: return {"error": "Replica must contain all chunks"}, 400
    storage.save_file(blocks, key, manifest)
    return {"cid": key}, 201

@app.get("/files/<key>")
def download(key):
    manifest = load("manifests", key)
    return Response(assemble_file(manifest, lambda block: load("blocks", block)),
                    mimetype="application/octet-stream")

@app.get("/manifests/<key>")
def get_manifest(key): return load("manifests", key)

@app.get("/blocks/<key>")
def get_block(key): return Response(load("blocks", key), mimetype="application/octet-stream")

@app.get("/openapi.yaml")
def openapi():
    return Response(open("docs/ipfs_node.yaml", encoding="utf-8").read(), mimetype="text/yaml")

@app.get("/docs")
def swagger():
    html = '''<!doctype html><html><head><title>IPFS Node API</title>
<link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist/swagger-ui.css"></head>
<body><div id="swagger-ui"></div><script src="https://unpkg.com/swagger-ui-dist/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({url:"/openapi.yaml",dom_id:"#swagger-ui"});</script></body></html>'''
    return Response(html, mimetype="text/html")

if __name__ == "__main__": app.run(host="0.0.0.0", port=5000)
