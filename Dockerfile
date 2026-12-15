# Prepare wheelhouse with pip download for the target Linux architecture.
FROM python:3.12-slim
COPY wheelhouse/ /tmp/wheels/
RUN pip install --no-cache-dir --no-index --find-links=/tmp/wheels runloom-audit && useradd -m recorder
USER recorder
WORKDIR /home/recorder
ENTRYPOINT ["runloom"]
CMD ["doctor"]
