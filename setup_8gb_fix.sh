#!/bin/bash

# Schema-to-Service: Quick Fix Script for 8GB VRAM
# This script applies all necessary optimizations for RTX 4060

set -e  # Exit on any error

echo "=============================================================================="
echo "🔧 SCHEMA-TO-SERVICE: Applying 8GB VRAM Optimizations"
echo "=============================================================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored messages
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if we're in the right directory
if [ ! -f "main.py" ]; then
    print_error "main.py not found. Please run this script from the project root."
    exit 1
fi

print_status "Found project files"

# Backup originals
echo ""
echo "📦 Creating backups of original files..."
cp vision_processor.py vision_processor.py.backup 2>/dev/null || print_warning "vision_processor.py not found to backup"
cp main.py main.py.backup 2>/dev/null || print_warning "main.py not found to backup"
cp requirements.txt requirements.txt.backup 2>/dev/null || print_warning "requirements.txt not found to backup"
print_status "Backups created (*.backup)"

# Apply optimized files
echo ""
echo "🔄 Applying optimized files..."

# Note: You'll need to copy the optimized files from the artifacts I created
# For now, this script assumes they're in the current directory
echo ""
print_warning "Manual step required:"
echo "   1. Copy vision_processor_optimized.py → vision_processor.py"
echo "   2. Copy main_optimized.py → main.py"
echo "   3. Copy requirements_optimized.txt → requirements.txt"
echo ""
echo "Would you like me to do this automatically? (y/n)"
read -r response

if [ "$response" = "y" ]; then
    if [ -f "vision_processor_optimized.py" ]; then
        cp vision_processor_optimized.py vision_processor.py
        print_status "Updated vision_processor.py"
    else
        print_error "vision_processor_optimized.py not found"
    fi
    
    if [ -f "main_optimized.py" ]; then
        cp main_optimized.py main.py
        print_status "Updated main.py"
    else
        print_error "main_optimized.py not found"
    fi
    
    if [ -f "requirements_optimized.txt" ]; then
        cp requirements_optimized.txt requirements.txt
        print_status "Updated requirements.txt"
    else
        print_error "requirements_optimized.txt not found"
    fi
else
    print_warning "Skipping automatic file updates"
fi

# Check GPU
echo ""
echo "🔍 Checking GPU..."
if command -v nvidia-smi &> /dev/null; then
    echo ""
    nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free --format=csv
    echo ""
    
    # Check if memory is free
    USED_MEM=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
    if [ "$USED_MEM" -gt 1000 ]; then
        print_warning "GPU is using ${USED_MEM}MB. Recommended: <500MB"
        echo ""
        echo "💡 To free up VRAM, close these applications:"
        echo "   - Web browsers (Chrome, Firefox)"
        echo "   - Discord"
        echo "   - OBS Studio"
        echo "   - Other Python/AI processes"
        echo ""
        echo "Run: pkill chrome && pkill discord"
    else
        print_status "GPU has sufficient free memory"
    fi
else
    print_warning "nvidia-smi not found. Cannot check GPU status."
fi

# Check Python version
echo ""
echo "🐍 Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '\d+\.\d+')
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" = "$REQUIRED_VERSION" ]; then
    print_status "Python $PYTHON_VERSION is compatible"
else
    print_error "Python $PYTHON_VERSION is too old. Requires Python ≥3.10"
    exit 1
fi

# Check if virtual environment exists
echo ""
if [ -d ".venv" ] || [ -d "venv" ]; then
    print_status "Virtual environment detected"
    echo "   Activate it with: source .venv/bin/activate  (or venv/bin/activate)"
else
    print_warning "No virtual environment found"
    echo "   Create one with: python3 -m venv .venv && source .venv/bin/activate"
fi

# Install dependencies
echo ""
echo "📦 Ready to install dependencies?"
echo "   This will run: pip install -r requirements.txt"
echo "   Continue? (y/n)"
read -r install_deps

if [ "$install_deps" = "y" ]; then
    echo ""
    echo "Installing dependencies..."
    pip install -r requirements.txt
    print_status "Dependencies installed"
else
    print_warning "Skipped dependency installation"
    echo "   Run manually: pip install -r requirements.txt"
fi

# Final instructions
echo ""
echo "=============================================================================="
echo "✅ SETUP COMPLETE"
echo "=============================================================================="
echo ""
echo "🚀 To run your optimized Schema-to-Service:"
echo ""
echo "   1. Activate virtual environment:"
echo "      source .venv/bin/activate"
echo ""
echo "   2. Close GPU applications:"
echo "      pkill chrome && pkill discord"
echo ""
echo "   3. Run with recommended settings:"
echo "      python main.py /path/to/image.jpg \\"
echo "         --model Qwen/Qwen2-VL-2B-Instruct \\"
echo "         --output my_project"
echo ""
echo "   Alternative models for 8GB VRAM:"
echo "      • Qwen/Qwen2-VL-2B-Instruct (Recommended, fastest)"
echo "      • microsoft/Phi-3.5-vision-instruct (Good quality)"
echo ""
echo "📖 For troubleshooting, see: VRAM_TROUBLESHOOTING.md"
echo ""
echo "=============================================================================="
