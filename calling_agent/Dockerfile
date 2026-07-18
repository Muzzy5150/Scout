FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5002

# For Flask, you just run the python file directly
# Make sure app.py has:  if __name__ == '__main__': app.run(host='0.0.0.0', port=5002)
CMD ["python", "app.py"]