# 1. Start with a lightweight, official Python Linux operating system
FROM python:3.12-slim

# 2. Create a folder inside the container called /app and move inside it
WORKDIR /app

# 3. Copy our grocery list into the container
COPY requirements.txt .

# 4. Install all our Python libraries
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy all of our actual Python code and scenarios into the container
COPY . .

# 6. Punch holes in the container's firewall so our ports can broadcast
EXPOSE 8080
EXPOSE 10110/tcp
EXPOSE 10110/udp

# 7. The exact command to run when the container turns on
CMD ["python", "main.py", "scenarios/thames_collision.json"]