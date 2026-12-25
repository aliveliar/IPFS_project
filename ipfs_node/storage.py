import hashlib, json, re
from pathlib import Path

CHUNK_SIZE = 256 * 1024

def cid(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def valid_cid(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def manifest_cid(manifest: dict) -> str:
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return cid(raw)

def split_file(data: bytes):
    blocks, chunks = {}, []
    for offset in range(0, len(data), CHUNK_SIZE):
        chunk = data[offset:offset + CHUNK_SIZE]
        key = cid(chunk)
        blocks[key] = chunk
        chunks.append(key)
    return blocks, {"chunks": chunks}

def assemble_file(manifest: dict, get_block):
    return b"".join(get_block(key) for key in manifest["chunks"])

def verified(kind: str, key: str, value) -> bool:
    if not valid_cid(key): return False
    if kind == "blocks": return isinstance(value, bytes) and cid(value) == key
    return (kind == "manifests" and isinstance(value, dict) and set(value) == {"chunks"}
            and isinstance(value["chunks"], list) and all(valid_cid(x) for x in value["chunks"])
            and manifest_cid(value) == key)

class FileStorage:
    def __init__(self, root: str):
        self.root = Path(root)
        self.blocks = self.root / "blocks"
        self.manifests = self.root / "manifests"
        self.blocks.mkdir(parents=True, exist_ok=True)
        self.manifests.mkdir(parents=True, exist_ok=True)

    def put_block(self, key, data):
        if not verified("blocks", key, data): raise ValueError("Block CID mismatch")
        (self.blocks / key).write_bytes(data)

    def get_block(self, key):
        path = self.blocks / key
        return path.read_bytes() if path.is_file() else None

    def put_manifest(self, key, manifest):
        if not verified("manifests", key, manifest): raise ValueError("Manifest CID mismatch")
        (self.manifests / (key + ".json")).write_text(json.dumps(manifest), encoding="utf-8")

    def get_manifest(self, key):
        path = self.manifests / (key + ".json")
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save_file(self, blocks, key, manifest):
        for block_id, data in blocks.items(): self.put_block(block_id, data)
        self.put_manifest(key, manifest)
