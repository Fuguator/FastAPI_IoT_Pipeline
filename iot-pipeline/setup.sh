#!/bin/bash

# IoT Pipeline Setup Script
# Automated installation and project configuration

set -e  # Exit on error

echo "================================"
echo "IoT Pipeline Setup"
echo "================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}→ $1${NC}"
}

# Check if Docker is installed
print_info "Checking Docker installation..."
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi
print_success "Docker is installed"

# Check if Docker Compose is installed
print_info "Checking Docker Compose installation..."
if ! command -v docker compose &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi
print_success "Docker Compose is installed"

# Check if Python is installed
print_info "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3 first."
    exit 1
fi
print_success "Python 3 is installed"

# Create project structure
print_info "Creating project structure..."
mkdir -p mosquitto/config mosquitto/data mosquitto/log
mkdir -p esp32-emulator
mkdir -p telegraf
mkdir -p postgres
mkdir -p grafana/dashboards grafana/datasources
print_success "Project structure created"

# Set permissions for mosquitto directories
print_info "Setting permissions..."
chmod -R 777 mosquitto/data mosquitto/log
print_success "Permissions set"

# Start Docker containers
print_info "Starting Docker containers..."
# Ensure project is clean before starting to avoid port/name conflicts
docker compose down --remove-orphans >/dev/null 2>&1 || true
docker compose up -d
print_success "Docker containers started"

# Wait for services to be ready
print_info "Waiting for services to be ready..."
sleep 10

# Check PostgreSQL
print_info "Checking PostgreSQL..."
POSTGRES_CONTAINER=$(docker compose ps -q postgres)
until docker exec "$POSTGRES_CONTAINER" pg_isready -U "${POSTGRES_USER:-iot_user}" > /dev/null 2>&1; do
    echo "Waiting for PostgreSQL..."
    sleep 2
done
print_success "PostgreSQL is ready"

# Install Python dependencies
print_info "Installing Python dependencies..."
cd esp32-emulator
if [ -d "venv" ]; then
    rm -rf venv
fi
python3 -m venv venv
source venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
deactivate
cd ..
print_success "Python dependencies installed"

# Display service URLs
echo ""
echo "================================"
echo "Services are ready!"
echo "================================"
echo ""
echo "MQTT Broker:     localhost:1883"
echo "PostgreSQL:      localhost:5432"
echo "Grafana:         http://localhost:3000"
echo "  Username:      admin"
echo "  Password:      admin"
echo ""
echo "================================"
echo "Next steps:"
echo "================================"
echo ""
echo "1. Start ESP32 simulator:"
echo "   cd esp32-emulator"
echo "   source venv/bin/activate (Linux/Mac) or venv\\Scripts\\activate (Windows)"
echo "   python esp32_simulator.py"
echo ""
echo "2. Open Grafana at http://localhost:3000"
echo ""
echo "3. Check logs:"
echo "   docker compose logs -f"
echo ""
echo "4. View data in PostgreSQL:"
echo "   docker exec -it postgres psql -U iot_user -d iot_data"
echo ""
print_success "Setup complete!"