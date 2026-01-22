# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# --- NEW STEP: Install system dependencies needed for compiling ---
# We update the package list and install the 'build-essential' package, which contains gcc.
# We then clean up the apt cache to keep the final image size smaller.
RUN apt-get update && apt-get install -y build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy the dependencies file to the working directory
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
# Now this step will succeed because gcc is available
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application's code to the working directory
COPY . .

# Command to run the application
CMD ["python", "app.py"]