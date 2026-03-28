# Use an official Python runtime as a parent image
FROM python:3.9-slim-bullseye

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Create a non-root user and group
RUN groupadd -r deallens && useradd -r -g deallens deallens

# Set work directory
WORKDIR /app

# Install dependencies (do this as root)
COPY backend/requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files from backend/app to /app/app
COPY backend/app /app/app

# Change ownership of the application directory to the non-root user
RUN chown -R deallens:deallens /app

# Switch to non-root user
USER deallens

# Expose port (Railway injects $PORT dynamically)
EXPOSE 8000

# Run the FastAPI application — use $PORT if set (Railway), else 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
