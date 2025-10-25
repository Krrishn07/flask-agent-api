# 1. Base Image: Start with an official Python image
# We choose a specific version for consistency and a slim variant for smaller size
FROM python:3.11-slim

# 2. Set Working Directory: Define where our code will live inside the container
WORKDIR /app

# 3. Copy Requirements File: Copy *only* the requirements file first
# This allows Docker to cache the installed libraries unless the requirements change
COPY requirements.txt requirements.txt

# 4. Install Dependencies: Run pip install inside the container
# --no-cache-dir reduces image size
# --upgrade pip ensures we have the latest pip
RUN pip install --no-cache-dir --upgrade pip -r requirements.txt

# 5. Copy Application Code: Copy the rest of your application files into the container
# This includes api_server.py, support_agent.py, faq.txt, sales_data.csv, and .env
COPY . .

# 6. Expose Port: Tell Docker that the container will listen on port 5000
EXPOSE 5000

# 7. Command: Specify the command to run when the container starts
# This executes your Flask server, making it accessible outside localhost
CMD ["python", "api_server.py"]
