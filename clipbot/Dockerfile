# Clipbot server: the app, the campaign radar and the clip maker in one container.
# The official Playwright image brings Python 3.12 and the Chromium build that matches
# the pinned playwright==1.63.0, with all its system libraries.
ARG BASE=mcr.microsoft.com/playwright/python:v1.63.0-noble
FROM ${BASE}

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/opt/models \
    DATA_DIR=/data

# ffmpeg cuts and renders the clips; DejaVu Sans is the subtitle font.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml ./
COPY clipbot ./clipbot
RUN pip install ".[radar,clips,server]"
# Fail the build, not the start, if any module is missing from the image.
RUN python3 -c "import clipbot.cli, clipbot.server, clipbot.worker, clipbot.materials, clipbot.clips.pipeline"

# Bake the speech model into the image so the first clip job doesn't wait for a download.
ARG WHISPER_MODEL=small
ENV WHISPER_MODEL=${WHISPER_MODEL}
RUN if [ -n "$WHISPER_MODEL" ]; then \
      python3 -c "import os; from faster_whisper import WhisperModel; WhisperModel(os.environ['WHISPER_MODEL'], device='cpu', compute_type='int8')"; \
    fi

EXPOSE 8000
CMD ["clipbot", "servidor"]
