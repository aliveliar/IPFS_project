FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ipfs_node ./ipfs_node
COPY uploader ./uploader
COPY docs ./docs
CMD ["python", "-m", "ipfs_node.app"]
