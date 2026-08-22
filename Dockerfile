FROM python:3.11-slim

# Instalar Node.js 20, npm, git, procps (ps) y dependencias del sistema
RUN apt-get update && apt-get install -y \
    curl \
    git \
    build-essential \
    procps \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar archivos de dependencias
COPY package*.json ./
COPY backend/requirements.txt backend/pyproject* ./backend/

# Instalar dependencias Node.js, Python y uv
RUN npm install
RUN pip install --no-cache-dir uv redis -r backend/requirements.txt

# Copiar el resto del código del proyecto
COPY . .

EXPOSE 5000 5173

# Script de arranque por defecto (Backend + Frontend)
CMD ["npm", "run", "dev"]