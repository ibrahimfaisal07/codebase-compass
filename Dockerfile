# Instructions
FROM python:3.13-slim

# CD to app directory
WORKDIR /app

# Download Dependencies
COPY pyproject.toml README.md ./
RUN pip install --no-cache-dir .

# Copy code into image
COPY . .

# Expose the port so our computer can access it
EXPOSE 8000

# Run the app
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]