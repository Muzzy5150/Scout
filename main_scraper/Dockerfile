# Start from official Python slim image
# 'slim' means it's a minimal version of Debian with Python — smaller and faster than full
FROM python:3.14-slim

# Set the working directory inside the container
# All subsequent commands run from /app
WORKDIR /app

# Force stdout/stderr to be unbuffered so print() output appears in `docker logs`
# in real time. Without this, Python block-buffers stdout when it's a pipe (which
# is how Docker attaches it), so print() lines only flush on exit.
ENV PYTHONUNBUFFERED=1

# Install system libraries required by headless Firefox. Selenium Manager
# downloads the Firefox binary at runtime, but the binary depends on these
# shared libraries which are not in the slim base image. Without them Firefox
# exits with status 255 immediately on launch.
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget bzip2 libxtst6 libgtk-3-0 libx11-xcb-dev libdbus-glib-1-2 libxt6 libpci-dev \
    libasound2t64 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements FIRST before copying your code
# This is intentional — Docker caches each step (called a layer)
# If you copy code first, every code change rebuilds the pip install step
# By copying requirements first, pip install only re-runs when requirements.txt changes
COPY requirements.txt .

# Install dependencies
# --no-cache-dir means don't store the pip cache inside the image (keeps image smaller)
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the rest of your scraper code into the container
COPY . .

# Document that this container listens on port 8000
EXPOSE 8000

# Command to start the app when container runs
# --host 0.0.0.0 is critical — without it uvicorn only listens on localhost
# inside the container, which means nothing outside can reach it
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]