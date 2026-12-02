FROM python:3.11-slim

WORKDIR /home/src

RUN apt-get update && apt-get install -y --no-install-recommends build-essential git && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "duckdb>=1.1.0" "pandas>=2.1.0,<3.0.0" "mage-ai>=0.9.73" "dbt-core>=1.8.0" "dbt-duckdb>=1.8.0"

EXPOSE 6789
