#!/bin/bash

# AEGIS Swarm Bootstrapper
# This script automates the installation and deployment of the AEGIS C4ISR Swarm.

set -e

echo "---------------------------------------------------"
echo "  AEGIS C4ISR SWARM - AUTOMATED DEPLOYMENT TOOL    "
echo "---------------------------------------------------"

# 1. Check for Docker
if ! [ -x "$(command -v docker)" ]; then
  echo 'Error: docker is not installed. Please install Docker and try again.' >&2
  exit 1
fi

# 2. Check for Docker Compose
if ! [ -x "$(command -v docker-compose)" ] && ! docker compose version >/dev/null 2>&1; then
  echo 'Error: docker-compose is not installed. Please install Docker Compose and try again.' >&2
  exit 1
fi

# 3. Environment Setup
if [ ! -f .env ]; then
  echo "Creating .env file from .env.example..."
  cp .env.example .env
  
  if [ -z "$GEMINI_API_KEY" ]; then
    echo "Please enter your GEMINI_API_KEY (Leave blank to set later in .env):"
    read -r key
    if [ -n "$key" ]; then
      sed -i "s/GEMINI_API_KEY=.*/GEMINI_API_KEY=$key/" .env
    fi
  fi
fi

# 4. Build and Launch
echo "Initializing Swarm containers..."
docker-compose up --build -d

echo ""
echo "---------------------------------------------------"
echo "  DEPLOYMENT SUCCESSFUL                           "
echo "  Command Center: http://localhost:3000           "
echo "---------------------------------------------------"
echo "To view swarm telemetry: docker logs -f aegis_swarm"
