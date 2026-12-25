FROM python:3.12-slim

WORKDIR /app

COPY dashboard.py /app/dashboard.py
COPY dashboard/__init__.py /app/dashboard/__init__.py
COPY dashboard/parser.py /app/dashboard/parser.py
COPY dashboard/static /app/dashboard/static

EXPOSE 8090

ENTRYPOINT ["python", "dashboard.py", "--lan", "--no-open", "--data-dir", "/data"]
