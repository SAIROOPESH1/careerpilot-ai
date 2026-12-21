FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 HF_HOME=/app/models UV_TORCH_BACKEND=cpu APP_ENV=demo
COPY requirements-frontend.txt requirements-backend.txt ./
RUN pip install --no-cache-dir uv && uv pip install --system --no-cache --torch-backend cpu -r requirements-frontend.txt -r requirements-backend.txt
COPY scripts/download_model.py scripts/
RUN python scripts/download_model.py
COPY backend backend
COPY agents agents
COPY rag rag
COPY ml ml
COPY frontend frontend
COPY migrations migrations
COPY alembic.ini .
COPY scripts/run_app.sh scripts/
COPY .streamlit .streamlit
RUN mkdir -p /app/.storage && chown -R 10001 /app/.storage /app/models && chmod +x scripts/run_app.sh
USER 10001
ENV HOME=/tmp
EXPOSE 7860
HEALTHCHECK --start-period=90s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://localhost:'+os.getenv('PORT','7860')+'/_stcore/health')"
CMD ["sh", "scripts/run_app.sh"]
