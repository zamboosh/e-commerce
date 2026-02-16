#!/bin/bash

# E-Commerce Data Pipeline Setup Script
# This script sets up the development environment and initializes the project

set -e  # Exit on any error

echo "🚀 Setting up E-Commerce Data Pipeline..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python 3.13 is available
check_python() {
    print_status "Checking Python version..."
    
    if command -v python3.13 &> /dev/null; then
        PYTHON_CMD="python3.13"
    elif command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
        if [[ $PYTHON_VERSION == 3.13* ]]; then
            PYTHON_CMD="python3"
        else
            print_warning "Python 3.13 not found. Current version: $PYTHON_VERSION"
            print_status "Please install Python 3.13 for optimal compatibility"
            PYTHON_CMD="python3"
        fi
    else
        print_error "Python 3 not found. Please install Python 3.13+"
        exit 1
    fi
    
    print_success "Using Python: $($PYTHON_CMD --version)"
}

# Check if uv is installed
check_uv() {
    print_status "Checking uv package manager..."
    
    if ! command -v uv &> /dev/null; then
        print_status "uv not found. Installing uv..."
        curl -LsSf https://astral.sh/uv/install.sh | sh
        
        # Source the shell configuration to make uv available
        if [ -f "$HOME/.bashrc" ]; then
            source "$HOME/.bashrc"
        elif [ -f "$HOME/.zshrc" ]; then
            source "$HOME/.zshrc"
        fi
        
        # Check if uv is now available
        if ! command -v uv &> /dev/null; then
            print_warning "uv installation may require shell restart. Please run: source ~/.bashrc"
            print_status "Or restart your terminal and run this script again."
            export PATH="$HOME/.cargo/bin:$PATH"
        fi
    fi
    
    if command -v uv &> /dev/null; then
        print_success "uv is available: $(uv --version)"
    else
        print_error "Failed to install or find uv. Please install manually: https://docs.astral.sh/uv/"
        exit 1
    fi
}

# Create virtual environment and install dependencies
setup_environment() {
    print_status "Setting up virtual environment..."
    
    # Sync dependencies with uv
    uv sync --frozen
    
    print_success "Dependencies installed successfully"
}

# Create necessary directories
create_directories() {
    print_status "Creating project directories..."
    
    # Create data directories
    mkdir -p data/{raw,processed,sample}
    mkdir -p logs
    mkdir -p infrastructure/{terraform,cloudformation}
    
    # Create __init__.py files
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    
    print_success "Project directories created"
}

# Generate sample data
generate_sample_data() {
    print_status "Generating sample data..."
    
    # Activate virtual environment and generate sample data
    if uv run python scripts/generate_sample_data.py --transactions 1000 --output-dir data/sample; then
        print_success "Sample data generated successfully"
    else
        print_warning "Failed to generate sample data. You can generate it manually later."
    fi
}

# Run tests to verify setup
run_tests() {
    print_status "Running tests to verify setup..."
    
    if uv run pytest tests/ -v --tb=short; then
        print_success "All tests passed! Setup is complete."
    else
        print_warning "Some tests failed. Setup is mostly complete, but you may need to fix issues."
    fi
}

# Create .env file if it doesn't exist
create_env_file() {
    if [ ! -f ".env" ]; then
        print_status "Creating .env file..."
        
        cat > .env << EOL
# Application Settings
DEBUG=true
LOG_LEVEL=INFO
BATCH_SIZE=1000
MAX_WORKERS=4

# Database Configuration (optional - uses in-memory by default)
# DATABASE_URL=postgresql://user:pass@localhost:5432/ecommerce
# DB_POOL_SIZE=5

# AWS Configuration (for cloud deployment)
# AWS_ACCESS_KEY_ID=your_access_key
# AWS_SECRET_ACCESS_KEY=your_secret_key
# AWS_REGION=us-east-1
# S3_BUCKET=your-data-bucket

# Streamlit Configuration  
STREAMLIT_HOST=localhost
STREAMLIT_PORT=8501

# Business Rules
SUPPORTED_CURRENCIES=USD,EUR,GBP,JPY,CAD,AUD
MAX_TRANSACTION_AMOUNT=100000.0
CHARGEBACK_THRESHOLD_DAYS=180

# Fraud Detection
FRAUD_DETECTION_ENABLED=true
HIGH_RISK_THRESHOLD=0.7
VELOCITY_CHECK_MINUTES=60
EOL
        
        print_success ".env file created with default settings"
    else
        print_status ".env file already exists"
    fi
}

# Display next steps
show_next_steps() {
    print_success "🎉 Setup complete!"
    echo
    echo "Next steps:"
    echo "1. Activate the virtual environment:"
    echo "   source .venv/bin/activate"
    echo
    echo "2. Run the Streamlit dashboard:"
    echo "   streamlit run streamlit_app/main.py"
    echo
    echo "3. Or use the pipeline programmatically:"
    echo "   uv run python -c \"from ecommerce_pipeline import get_settings; print(get_settings())\""
    echo
    echo "4. Run tests:"
    echo "   uv run pytest"
    echo
    echo "5. Generate more sample data:"
    echo "   uv run python scripts/generate_sample_data.py --transactions 5000"
    echo
    echo "📁 Project structure:"
    echo "   - data/sample/     : Sample data files"
    echo "   - streamlit_app/   : Interactive dashboard"
    echo "   - src/             : Main pipeline code"
    echo "   - tests/           : Test suite"
    echo "   - docs/            : Documentation"
    echo
    echo "📖 Documentation:"
    echo "   - README.md        : Project overview"
    echo "   - docs/architecture.md : AWS architecture guide"
    echo
    echo "Happy coding! 🚀"
}

# Main execution
main() {
    echo "==============================================="
    echo "E-Commerce Data Pipeline Setup"
    echo "==============================================="
    echo
    
    check_python
    check_uv
    setup_environment
    create_directories
    create_env_file
    generate_sample_data
    
    # Ask if user wants to run tests
    echo
    read -p "Would you like to run tests to verify the setup? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        run_tests
    else
        print_status "Skipping tests. You can run them later with: uv run pytest"
    fi
    
    echo
    show_next_steps
}

# Run main function
main "$@"