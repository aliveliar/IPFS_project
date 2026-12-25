import json, os, requests
from ipfs_node.storage import verified

IPFS_PEER = os.getenv("IPFS_PEER", "").rstrip("/")
HEADERS = {"X-Replication": "true"}

def replicate(blocks, key, manifest):
    if not IPFS_PEER: return True
    files = {"manifest": ("manifest.json", json.dumps(manifest).encode())}
    files.update({block_id: ("block.bin", data) for block_id, data in blocks.items()})
    try:
        r = requests.put(f"{IPFS_PEER}/internal/files", files=files,
                         headers={"X-Manifest-CID": key, "X-Replication": "true"}, timeout=15)
        return r.status_code == 201 and r.json().get("cid") == key
    except (requests.RequestException, ValueError):
        return False

def fetch(kind, key):
    if not IPFS_PEER: return None
    try:
        r = requests.get(f"{IPFS_PEER}/{kind}/{key}", headers=HEADERS, timeout=8)
        if r.status_code != 200: return None
        value = r.content if kind == "blocks" else r.json()
        return value if verified(kind, key, value) else None
    except (requests.RequestException, ValueError):
        return None
