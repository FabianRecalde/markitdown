# Build from the repository root:
#   docker build -f packages/markitdown-web/Dockerfile -t markitdown-web .
FROM python:3.13-slim-trixie

ENV ORT_DISABLE_TELEMETRY=1
ENV PYTHONUNBUFFERED=1

COPY packages/markitdown /src/markitdown
COPY packages/markitdown-web /src/markitdown-web
RUN pip install --no-cache-dir \
        "/src/markitdown[docx,outlook,pdf,pptx,xls,xlsx]" \
        /src/markitdown-web \
    && rm -rf /src

USER nobody:nogroup

EXPOSE 8080

# Set MARKITDOWN_WEB_PASSWORD when running the container, never in the image.
ENTRYPOINT ["markitdown-web", "--host", "0.0.0.0"]
