from ipfs_node.storage import CHUNK_SIZE, FileStorage, assemble_file, cid, manifest_cid, split_file, verified

def test_split_file_and_cid():
    data = b"a" * CHUNK_SIZE + b"tail"
    blocks, manifest = split_file(data)
    assert manifest["chunks"] == [cid(b"a" * CHUNK_SIZE), cid(b"tail")]
    assert len(blocks) == 2
    assert all(verified("blocks", key, value) for key, value in blocks.items())
    assert verified("manifests", manifest_cid(manifest), manifest)

def test_assemble_file():
    blocks = {"a": b"Hello", "b": b"!"}
    assert assemble_file({"chunks": ["b", "a", "b"]}, blocks.get) == b"!Hello!"

def test_empty_file():
    blocks, manifest = split_file(b"")
    assert blocks == {} and manifest == {"chunks": []}
    assert verified("manifests", manifest_cid(manifest), manifest)

def test_filesystem_storage_persists(tmp_path):
    blocks, manifest = split_file(b"persistent data")
    key = manifest_cid(manifest)
    FileStorage(str(tmp_path)).save_file(blocks, key, manifest)
    reopened = FileStorage(str(tmp_path))
    assert reopened.get_manifest(key) == manifest
    assert reopened.get_block(manifest["chunks"][0]) == b"persistent data"
