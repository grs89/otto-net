# Stage 1: Build
FROM python:3.12-slim AS builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.12-slim

WORKDIR /app
COPY --from=builder /install /usr/local
COPY . .

# Create non-root user
RUN useradd -m otto && chown -R otto:otto /app
USER otto

# NetFlow Port
EXPOSE 2055/udp
# Prometheus Port
EXPOSE 9090

CMD ["python", "-m", "app.main"]
