FROM rocm/pytorch:rocm10.0_ubuntu26.04_py3.14_pytorch_release_2.13.0

WORKDIR /app

COPY app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --no-deps transformers tokenizers safetensors huggingface_hub \
    && pip install --no-cache-dir beautifulsoup4 httpx soupsieve anyio httpcore h11 certifi idna \
       typer click filelock fsspec hf-xet httpx2 httpcore2 packaging pyyaml regex tqdm typing-extensions numpy

COPY app/ /app/
RUN mkdir -p /app/output /app/corpus /models

CMD ["python3", "/app/daemon.py"]
