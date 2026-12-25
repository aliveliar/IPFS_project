import os, subprocess, time
from pathlib import Path
from uuid import uuid4
import pytest, requests

ROOT = Path(__file__).resolve().parents[1]

def wait_ready(url):
    for _ in range(40):
        try:
            if requests.get(f"{url}/files/invalid", timeout=2).status_code == 400:
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    pytest.fail(f"Нода не запустилась: {url}")

@pytest.mark.integration
def test_replication_after_first_node_stops():
    project = f"mini-ipfs-test-{uuid4().hex[:8]}"
    def compose(*args):
        return subprocess.check_output(
            ["docker", "compose", "-p", project, "-f", "compose.yaml", *args],
            cwd=ROOT, text=True
        ).strip()
    try:
        compose("up", "--build", "-d", "ipfs-node-1", "ipfs-node-2")
        first, second = "http://localhost:8001", "http://localhost:8002"
        wait_ready(first); wait_ready(second)
        original = os.urandom(600_000)
        result = requests.put(first + "/files", files={"file": ("sample.bin", original)}, timeout=30)
        assert result.status_code == 201, result.text
        file_id = result.json()["cid"]
        compose("stop", "ipfs-node-1")
        downloaded = requests.get(f"{second}/files/{file_id}", timeout=30)
        assert downloaded.status_code == 200
        assert downloaded.content == original
    finally:
        subprocess.run(["docker", "compose", "-p", project, "-f", "compose.yaml", "down", "-v"],
                       cwd=ROOT, check=False, capture_output=True, text=True)
