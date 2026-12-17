# Development image for this repository.
# The source tree is mounted at /work by docker-compose.yml, so this image
# only installs Python dependencies. It does not copy data or start a pipeline.
FROM python:3.12-slim

WORKDIR /work

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

CMD ["sleep", "infinity"]
