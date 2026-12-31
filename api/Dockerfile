# base: shared by test and production
FROM python:3.12-slim AS base
WORKDIR /code
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# Copy requirements first: if only the code changes, Docker reuses the installed packages (fast build)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

# test: runs with `docker build --target test`. Test fails = build fails = pipeline stops.
FROM base AS test
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
RUN python -m pytest -v

# production: no pytest inside, and it does not run as root
FROM base AS production
RUN useradd --no-create-home appuser
USER appuser
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
