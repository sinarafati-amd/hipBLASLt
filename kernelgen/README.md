# hipBLASLt KernelGen

This directory contains tools and configurations for generating and optimizing hipBLASLt kernels for agentic kernel-to-kernel optimization workflows.

## Overview

The hipBLASLt KernelGen system is designed to:
1. Analyze hipBLASLt operation implementations (GEMM, grouped GEMM, extended operations)
2. Provide YAML configuration files for each operation type
3. Enable kernel-level performance analysis and optimization
4. Support incremental compilation with ccache for rapid iteration

## Background

hipBLASLt is a BLAS-like library that provides highly optimized General Matrix Multiply (GEMM) operations for AMD GPUs. It uses the Tensile library as its backend for kernel generation and is optimized for modern MI-series accelerators.

### Key Differences from rocBLAS/rocSOLVER

- **Tensile-based**: Unlike rocBLAS which has hand-written kernels, hipBLASLt primarily uses Tensile for kernel generation
- **Focused Scope**: Concentrates on GEMM and GEMM-like operations rather than the full BLAS API
- **Extended Operations**: Includes specialized operations like AMax, LayerNorm, and Softmax
- **Python Generators**: Uses Python generators for extended operations

## Directory Structure

```
kernelgen/
├── README.md                              # This file
├── tools/                                 # Kernel generation tools
│   ├── generate_yaml_configs.py          # YAML generator for all operations
│   ├── validate_yaml_configs.py          # YAML validation script
│   └── analyze_yaml_configs.py           # Configuration analysis tool
├── setup.sh                              # Dependency setup and build script
└── *.yaml                                # Operation YAML configs (8 total)
    ├── hipblaslt_matmul.yaml             # Basic GEMM operation
    ├── hipblaslt_matmul_bias.yaml        # GEMM with bias
    ├── hipblaslt_matmul_gelu.yaml        # GEMM with GELU activation
    ├── hipblaslt_matmul_batched.yaml     # Batched GEMM
    ├── hipblaslt_grouped_gemm.yaml       # Grouped GEMM (variable sizes)
    ├── hipblaslt_extop_amax.yaml         # AMax extended operation
    ├── hipblaslt_extop_layernorm.yaml    # LayerNorm extended operation
    └── hipblaslt_extop_softmax.yaml      # Softmax extended operation
```

## YAML Configuration Format

Each YAML file contains:

```yaml
source_file_path:          # List of source files to analyze
  - tensilelite/Tensile/Source/lib/source/ContractionSolution.cpp
  - tensilelite/Tensile/Source/lib/source/ContractionProblem.cpp
  - ...
gen_file_path:             # Files to generate (usually same as source)
target_kernel_functions:   # List of kernel functions to optimize
  - matmul_kernel
  - ContractionSolution_invoke
  - gemm_kernel
compile_command:          # Build command
  - ./install.sh -a gfx942 -c --build-clients --build-dir build
correctness_command:      # Test command
  - build/release/clients/staging/hipblaslt-test --gtest_filter="*matmul*"
performance_command:      # Benchmark command with profiling
  - rocprof-compute profile -n kernelgen --path rocprof_compute_profile --no-roof --join-type kernel -b SQ -b TCP -b TCC -- build/release/clients/staging/hipblaslt-bench -f matmul -m 3000 -n 3000 -k 3000 --iters 10
  - rocprof-compute analyze --path rocprof_compute_profile -b 2
```

## Operation Categories

### GEMM Operations (4 configs)
- **matmul**: Basic matrix multiplication (C = αAB + βC)
- **matmul_bias**: GEMM with bias vector addition
- **matmul_gelu**: GEMM with GELU activation function
- **matmul_batched**: Batched GEMM for multiple matrices

### Grouped Operations (1 config)
- **grouped_gemm**: Multiple GEMMs with different sizes in a single call

### Extended Operations (3 configs)
- **extop_amax**: Absolute maximum value reduction
- **extop_layernorm**: Layer normalization (forward/backward)
- **extop_softmax**: Softmax activation (forward/backward)

## Usage

### 1. Setup and Initial Build

Run the setup script to install dependencies and perform the first build:

```bash
cd /root/Sina/Lamini/KernelGen/kernel-agentic/hipBLASLt
bash kernelgen/setup.sh
```

This will:
- Install Python dependencies (PyYAML)
- Enable ccache for fast incremental compilation
- Perform the initial full build
- Validate all YAML configurations

### 2. Generate YAML Configurations

To regenerate or update YAML configs:

```bash
cd /root/Sina/Lamini/KernelGen/kernel-agentic/hipBLASLt
python3 kernelgen/tools/generate_yaml_configs.py
```

### 3. Validate Configurations

To check if all YAML files are valid:

```bash
cd /root/Sina/Lamini/KernelGen/kernel-agentic/hipBLASLt
python3 kernelgen/tools/validate_yaml_configs.py
```

This will verify:
- Required fields are present
- Field types are correct
- Commands reference proper executables
- Test filters are specified

### 4. Analyze Configurations

To get statistics about your configurations:

```bash
cd /root/Sina/Lamini/KernelGen/kernel-agentic/hipBLASLt
python3 kernelgen/tools/analyze_yaml_configs.py
```

This provides:
- Total number of configurations
- Kernels per operation
- Most common kernels across operations
- Operation category breakdown
- Source file statistics

### 5. Build and Test

To build hipBLASLt with optimizations:

```bash
cd /root/Sina/Lamini/KernelGen/kernel-agentic/hipBLASLt
./install.sh -a gfx942 -c --build-clients --build-dir build
```

To run tests for a specific operation:

```bash
# Example: Test matmul operation
build/release/clients/staging/hipblaslt-test --gtest_filter="*matmul*"
```

### 6. Performance Profiling

To profile performance with rocprof-compute:

```bash
# Example: Profile matmul
rocprof-compute profile -n kernelgen --path rocprof_compute_profile --no-roof --join-type kernel -b SQ -b TCP -b TCC -- build/release/clients/staging/hipblaslt-bench -f matmul -m 3000 -n 3000 -k 3000 --iters 10

# Analyze results
rocprof-compute analyze --path rocprof_compute_profile -b 2
```

## Incremental Compilation Strategy

hipBLASLt uses ccache to enable rapid iteration:

1. **First Build**: Full compilation takes 15-30 minutes
2. **Subsequent Builds**: Only changed files recompile (30 seconds - 2 minutes)
3. **Cache Location**: `~/.ccache/` (configurable)

This makes kernel optimization feasible in an iterative loop with LLM-based code generation.

## Tensile Backend

hipBLASLt kernels are generated by the Tensile library, which:
- Generates optimized assembly kernels for AMD GPUs
- Uses auto-tuning to find optimal parameters
- Supports various data types and layouts
- Provides a solution library for different problem sizes

Key Tensile files in configs:
- `ContractionSolution.cpp`: Core kernel solution logic
- `ContractionProblem.cpp`: Problem specification and dispatch
- `Tensile.cpp`: Main Tensile API

## Extended Operations

Extended operations use Python generators:
- `AMaxGenerator.py`: Generates absolute max reduction kernels
- `LayerNormGenerator.py`: Generates layer normalization kernels
- `SoftmaxGenerator.py`: Generates softmax activation kernels

These are distinct from Tensile-generated GEMM kernels and can be optimized independently.

## Benchmarking Notes

### Matrix Sizes
- Small: 512×512, 1024×1024
- Medium: 2048×2048, 3000×3000
- Large: 4096×4096, 8192×8192

### Common Benchmark Flags
- `-m, -n, -k`: Matrix dimensions (M×K) × (K×N) = (M×N)
- `--iters`: Number of iterations for averaging
- `--batch`: Batch count for batched operations
- `--api-method`: API method (c for C API, cpp for C++)
- `--activation-type`: Activation function (none, relu, gelu)
- `--bias-vector`: Enable bias addition

## Dependencies

### Required
- ROCm 6.0+ with hipBLAS and rocBLAS
- Python 3.8+
- CMake 3.16+
- ccache (for fast incremental builds)

### Python Packages
- PyYAML (for YAML parsing)

### Optional (for profiling)
- rocprof-compute (AMD GPU profiler)

## Integration with Agentic Workflow

These configurations are designed for use with LLM-based kernel optimization:

1. **Code Context**: `source_file_path` provides relevant source files to LLM
2. **Target Functions**: `target_kernel_functions` specifies optimization targets
3. **Verification**: `correctness_command` ensures correctness after changes
4. **Performance**: `performance_command` measures optimization impact

The workflow:
1. LLM reads source files and identifies optimization opportunities
2. LLM generates optimized kernel code
3. System writes to `gen_file_path` and rebuilds (fast with ccache)
4. System runs correctness tests
5. System profiles performance and provides feedback to LLM
6. Iterate until performance targets are met

## Troubleshooting

### Build Issues
- Ensure ROCm is properly installed and in PATH
- Check that `gfx942` (or your GPU architecture) is supported
- Clear build directory: `rm -rf build/`

### ccache Not Working
- Verify ccache is installed: `which ccache`
- Check cache directory: `ccache -s`
- Clear cache if needed: `ccache -C`

### Test Failures
- Ensure correct GPU architecture flag: `-a gfx942`
- Check GPU is available: `rocminfo`
- Run with verbose output: `GTEST_VERBOSE=1 hipblaslt-test`

### Performance Issues
- Verify rocprof-compute is installed
- Ensure GPU is not throttled: `rocm-smi`
- Check for other processes using GPU

## Contributing

When adding new operations:
1. Add operation to `HIPBLASLT_OPERATIONS` in `generate_yaml_configs.py`
2. Specify test filter and benchmark arguments
3. List target kernel functions
4. Run `generate_yaml_configs.py` to create YAML
5. Validate with `validate_yaml_configs.py`
6. Test build and correctness

## References

- [hipBLASLt Documentation](https://rocm.docs.amd.com/projects/hipBLASLt/en/latest/)
- [Tensile Documentation](https://github.com/ROCm/Tensile)
- [ROCm Documentation](https://rocm.docs.amd.com/)
- [rocprof-compute Guide](https://rocm.docs.amd.com/projects/rocprofiler-compute/en/latest/)

## License

Follows hipBLASLt license (MIT License)

## Notes

- YAML files are generated automatically but can be manually customized
- Benchmark parameters should be tuned for your specific GPU and use case
- Extended operations may have different performance characteristics than GEMM
- Always validate correctness before trusting performance improvements

