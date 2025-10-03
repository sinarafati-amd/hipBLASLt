#!/bin/bash

################################################################################
# hipBLASLt KernelGen Setup Script
#
# This script:
# 1. Installs required Python dependencies
# 2. Configures ccache for fast incremental compilation
# 3. Performs the initial build of hipBLASLt
# 4. Validates YAML configurations
#
# Usage:
#   bash kernelgen/setup.sh [--skip-build] [--skip-validation]
#
# Options:
#   --skip-build        Skip the initial build (only setup dependencies)
#   --skip-validation   Skip YAML validation
#   --help              Show this help message
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "${SCRIPT_DIR}/.." && pwd )"

# Default options
SKIP_BUILD=0
SKIP_VALIDATION=0
ARCHITECTURE="gfx942"  # Default to MI300 series

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-build)
            SKIP_BUILD=1
            shift
            ;;
        --skip-validation)
            SKIP_VALIDATION=1
            shift
            ;;
        --arch)
            ARCHITECTURE="$2"
            shift 2
            ;;
        --help)
            head -n 20 "$0" | tail -n 16
            exit 0
            ;;
        *)
            echo -e "${RED}Error: Unknown option $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}hipBLASLt KernelGen Setup${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo "Project root: ${PROJECT_ROOT}"
echo "Architecture: ${ARCHITECTURE}"
echo ""

# Step 1: Check Python installation
echo -e "${YELLOW}[1/6] Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo -e "${GREEN}✓ ${PYTHON_VERSION}${NC}"
echo ""

# Step 2: Install Python dependencies
echo -e "${YELLOW}[2/6] Installing Python dependencies...${NC}"
if ! python3 -c "import yaml" 2>/dev/null; then
    echo "Installing PyYAML..."
    pip3 install --user PyYAML || {
        echo -e "${RED}Error: Failed to install PyYAML${NC}"
        echo "Try: pip3 install --user PyYAML"
        exit 1
    }
    echo -e "${GREEN}✓ PyYAML installed${NC}"
else
    echo -e "${GREEN}✓ PyYAML already installed${NC}"
fi
echo ""

# Step 3: Check and configure ccache
echo -e "${YELLOW}[3/6] Configuring ccache for fast builds...${NC}"
if ! command -v ccache &> /dev/null; then
    echo -e "${YELLOW}Warning: ccache is not installed${NC}"
    echo "Incremental builds will be slower without ccache"
    echo "To install: sudo apt-get install ccache (Ubuntu/Debian)"
    echo "           sudo yum install ccache (RHEL/CentOS)"
else
    CCACHE_VERSION=$(ccache --version | head -n 1)
    echo -e "${GREEN}✓ ${CCACHE_VERSION}${NC}"
    
    # Configure ccache
    export CCACHE_DIR="${HOME}/.ccache"
    export CCACHE_MAXSIZE="20G"
    export CMAKE_CXX_COMPILER_LAUNCHER=ccache
    export CMAKE_C_COMPILER_LAUNCHER=ccache
    
    # Set ccache options
    ccache --set-config=max_size=20G
    ccache --set-config=compression=true
    ccache --set-config=compression_level=6
    
    echo "  Cache directory: ${CCACHE_DIR}"
    echo "  Max cache size: 20GB"
    
    # Show current cache statistics
    echo ""
    echo "Current ccache statistics:"
    ccache -s | grep -E "(cache size|cache hit rate|files in cache)"
fi
echo ""

# Step 4: Check ROCm installation
echo -e "${YELLOW}[4/6] Checking ROCm installation...${NC}"
if ! command -v rocminfo &> /dev/null; then
    echo -e "${RED}Error: ROCm is not installed or not in PATH${NC}"
    exit 1
fi
ROCM_VERSION=$(rocminfo | grep "Runtime Version" | head -n 1 | awk '{print $3}')
echo -e "${GREEN}✓ ROCm Version: ${ROCM_VERSION}${NC}"

# Check GPU availability
if ! rocminfo | grep -q "Device Type.*GPU"; then
    echo -e "${YELLOW}Warning: No AMD GPU detected${NC}"
    echo "Build will proceed but testing may not work"
else
    GPU_NAME=$(rocminfo | grep "Marketing Name" | head -n 1 | awk -F: '{print $2}' | xargs)
    echo -e "${GREEN}✓ GPU detected: ${GPU_NAME}${NC}"
fi
echo ""

# Step 5: Perform initial build (unless skipped)
if [ $SKIP_BUILD -eq 0 ]; then
    echo -e "${YELLOW}[5/6] Performing initial build...${NC}"
    echo "This may take 15-30 minutes for the first build"
    echo "Subsequent builds will be much faster with ccache"
    echo ""
    
    cd "${PROJECT_ROOT}"
    
    # Run install script with appropriate flags
    # -a: architecture (gfx942 for MI300)
    # -c: build clients (tests and benchmarks)
    # -k: RelWithDebInfo build type
    if [ -n "${CMAKE_CXX_COMPILER_LAUNCHER}" ]; then
        echo "Building with ccache enabled..."
        CMAKE_CXX_COMPILER_LAUNCHER=ccache CMAKE_C_COMPILER_LAUNCHER=ccache \
            ./install.sh -a "${ARCHITECTURE}" -c -k
    else
        echo "Building without ccache..."
        ./install.sh -a "${ARCHITECTURE}" -c -k
    fi
    
    if [ $? -eq 0 ]; then
        echo ""
        echo -e "${GREEN}✓ Build completed successfully${NC}"
    else
        echo ""
        echo -e "${RED}Error: Build failed${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}[5/6] Skipping initial build (--skip-build specified)${NC}"
fi
echo ""

# Step 6: Validate YAML configurations (unless skipped)
if [ $SKIP_VALIDATION -eq 0 ]; then
    echo -e "${YELLOW}[6/6] Validating YAML configurations...${NC}"
    cd "${PROJECT_ROOT}"
    python3 kernelgen/tools/validate_yaml_configs.py
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ All YAML configurations are valid${NC}"
    else
        echo -e "${RED}Error: YAML validation failed${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}[6/6] Skipping YAML validation (--skip-validation specified)${NC}"
fi
echo ""

# Summary
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Setup Complete!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo "Next steps:"
echo "  1. Review YAML configs: ls kernelgen/*.yaml"
echo "  2. Run analysis: python3 kernelgen/tools/analyze_yaml_configs.py"
echo "  3. Test an operation:"
echo "     build/release/clients/staging/hipblaslt-test --gtest_filter=\"*matmul*\""
echo "  4. Benchmark an operation:"
echo "     build/release/clients/staging/hipblaslt-bench -f matmul -m 3000 -n 3000 -k 3000"
echo ""
echo -e "${GREEN}Happy optimizing!${NC}"

