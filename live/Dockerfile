FROM python:3.11-slim-bookworm
ENV HF_HUB_DISABLE_XET=1 HF_HUB_DOWNLOAD_TIMEOUT=240 HF_HOME=/home/user/.cache/huggingface PYTHONUNBUFFERED=1 CMAKE_BUILD_PARALLEL_LEVEL=2 CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_CUDA=OFF"
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m -u 1000 user
WORKDIR /app
COPY live/requirements.txt /tmp/live-requirements.txt
RUN pip install --no-cache-dir -r /tmp/live-requirements.txt --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
COPY . .
USER user
EXPOSE 7860
CMD ["uvicorn", "live.app:app", "--host", "0.0.0.0", "--port", "7860"]
