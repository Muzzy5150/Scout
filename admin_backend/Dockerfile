FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8001

# Change port to 8001 and make sure 'main:app' matches your filename
# If your file is called app.py with FastAPI instance named 'app', use 'app:app'
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]