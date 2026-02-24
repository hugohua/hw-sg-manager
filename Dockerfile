FROM python:3.12-alpine

# Set working directory
WORKDIR /app

# Copy dependencies list
COPY requirements.txt .

# Install dependencies 
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY manage_sg.py app.py ./

# Expose port
EXPOSE 30032

# Run the API via gunicorn with threading enabled for the auto-off timer
CMD ["gunicorn", "--bind", "0.0.0.0:30032", "--threads", "4", "app:app"]
