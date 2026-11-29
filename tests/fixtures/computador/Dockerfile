# A imagem pequena dos testes do computador (ADR-0096, o plano do M28, §10): o Python da receita e
# o git, e nada mais. A imagem cheia sai da receita (tools/computador); esta só prova o adaptador do
# Docker, a rede e a oficina, no Mac e no CI.
FROM python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604
RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*
