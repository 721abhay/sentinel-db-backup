#!/bin/bash
# Quick Start Script for Database Backup Utility (Linux/macOS)

echo "============================================================"
echo "Database Backup Utility - Quick Start"
echo "============================================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "[1/4] Python found"
python3 --version

# Create virtual environment (optional but recommended)
echo ""
echo "[2/4] Setting up virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Virtual environment created"
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo ""
echo "[3/4] Installing dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo ""
echo "[4/4] Creating directories..."
mkdir -p logs backups test_data test_backups

echo ""
echo "============================================================"
echo "Setup Complete!"
echo "============================================================"
echo ""
echo "Next steps:"
echo "  1. Copy .env.example to .env and configure your credentials"
echo "  2. Run the test suite: python test_backup.py"
echo "  3. Try your first backup: python dbbackup.py --help"
echo ""
echo "For detailed usage, see USAGE_GUIDE.md"
echo ""
