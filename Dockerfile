FROM python:3.12-slim

WORKDIR /app

# installerer pakker først, så Docker kan genbruge laget
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
