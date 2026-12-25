# One small image for the PLC, the HMI and the intruder laptop. Standard library only, nothing to install.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY otlab ./otlab
RUN useradd --system --uid 10001 lab
USER lab
