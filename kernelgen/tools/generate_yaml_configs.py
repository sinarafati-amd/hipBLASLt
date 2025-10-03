#!/usr/bin/env python3
"""
Script to generate YAML configuration files for hipBLASLt operations
based on the rocBLAS/rocSOLVER kernelgen system
"""

import os
import yaml
from pathlib import Path
from typing import List, Dict

# hipBLASLt operations to generate configs for
HIPBLASLT_OPERATIONS = {
    'matmul': {
        'test_filter': '*matmul*',
        'bench_args': '-f matmul -m 3000 -n 3000 -k 3000 --iters 10',
        'kernels': ['matmul_kernel', 'ContractionSolution_invoke', 'gemm_kernel']
    },
    'grouped_gemm': {
        'test_filter': '*grouped*gemm*',
        'bench_args': '--grouped_gemm -m 1024,2048,512 -n 1024,2048,512 -k 1024,2048,512 --iters 10',
        'kernels': ['grouped_gemm_kernel', 'ContractionSolution_invoke', 'gemm_kernel']
    },
    'matmul_bias': {
        'test_filter': '*matmul*bias*',
        'bench_args': '-f matmul --bias-vector -m 3000 -n 3000 -k 3000 --iters 10',
        'kernels': ['matmul_bias_kernel', 'gemm_bias_kernel', 'ContractionSolution_invoke']
    },
    'matmul_gelu': {
        'test_filter': '*matmul*gelu*',
        'bench_args': '-f matmul --activation-type gelu -m 3000 -n 3000 -k 3000 --iters 10',
        'kernels': ['matmul_gelu_kernel', 'gemm_gelu_kernel', 'ContractionSolution_invoke', 'activation_gelu']
    },
    'matmul_batched': {
        'test_filter': '*batched*gemm*',
        'bench_args': '-f matmul -m 1024 -n 1024 -k 1024 --batch 32 --iters 10',
        'kernels': ['batched_gemm_kernel', 'ContractionSolution_invoke', 'gemm_kernel']
    },
    'extop_amax': {
        'test_filter': '*amax*',
        'bench_args': '--api-method c -f matmul --amax -m 3000 -n 3000 -k 3000 --iters 10',
        'kernels': ['amax_kernel', 'amax_reduce_kernel', 'ContractionSolution_invoke'],
        'sources': ['tensilelite/AMaxGenerator.py']
    },
    'extop_layernorm': {
        'test_filter': '*layernorm*',
        'bench_args': '--api-method c -f layernorm -m 3000 -n 3000 --iters 10',
        'kernels': ['layernorm_kernel', 'layernorm_forward_kernel', 'layernorm_backward_kernel', 'ContractionSolution_invoke'],
        'sources': ['tensilelite/LayerNormGenerator.py']
    },
    'extop_softmax': {
        'test_filter': '*softmax*',
        'bench_args': '--api-method c -f softmax -m 3000 -n 3000 --iters 10',
        'kernels': ['softmax_kernel', 'softmax_forward_kernel', 'softmax_backward_kernel', 'ContractionSolution_invoke'],
        'sources': ['tensilelite/SoftmaxGenerator.py']
    },
}

# Core Tensile source files that are common across operations
CORE_TENSILE_FILES = [
    'tensilelite/Tensile/Source/lib/source/ContractionSolution.cpp',
    'tensilelite/Tensile/Source/lib/source/ContractionProblem.cpp',
    'tensilelite/Tensile/Source/lib/source/Tensile.cpp',
    'tensilelite/Tensile/Source/lib/include/Tensile/ContractionSolution.hpp',
    'tensilelite/Tensile/Source/lib/include/Tensile/ContractionProblem.hpp',
]

def generate_yaml_config(operation_name: str, operation_info: Dict) -> Dict:
    """
    Generate YAML configuration for a specific hipBLASLt operation.
    
    Args:
        operation_name: Name of the operation (e.g., 'matmul', 'grouped_gemm')
        operation_info: Dictionary containing operation details
    
    Returns:
        Dictionary representing the YAML configuration
    """
    # Determine source files
    if 'sources' in operation_info:
        source_files = operation_info['sources'] + CORE_TENSILE_FILES
    else:
        source_files = CORE_TENSILE_FILES.copy()
    
    # Add activation header for GELU operations
    if 'gelu' in operation_name:
        source_files.append('tensilelite/Tensile/Source/lib/include/Tensile/Activation.hpp')
    
    config = {
        'source_file_path': source_files,
        'gen_file_path': source_files,
        'target_kernel_functions': operation_info['kernels'],
        'compile_command': [
            './install.sh -a gfx942 -c -k'
        ],
        'correctness_command': [
            f'build/release/clients/staging/hipblaslt-test --gtest_filter="{operation_info["test_filter"]}"'
        ],
        'performance_command': [
            f'rocprof-compute profile -n kernelgen --path rocprof_compute_profile --no-roof --join-type kernel -b SQ -b TCP -b TCC -- build/release/clients/staging/hipblaslt-bench {operation_info["bench_args"]}',
            'rocprof-compute analyze --path rocprof_compute_profile -b 2'
        ]
    }
    
    return config

def main():
    # Output directory
    output_dir = Path(__file__).parent.parent
    
    print(f"Generating YAML configurations for hipBLASLt operations...")
    print(f"Output directory: {output_dir}")
    
    generated_count = 0
    
    for operation_name, operation_info in HIPBLASLT_OPERATIONS.items():
        output_file = output_dir / f"hipblaslt_{operation_name}.yaml"
        
        print(f"\nGenerating config for {operation_name}...")
        config = generate_yaml_config(operation_name, operation_info)
        
        # Write YAML file with custom formatting
        with open(output_file, 'w') as f:
            # Write with anchor for source_file_path and gen_file_path
            f.write("source_file_path: &id001\n")
            for source in config['source_file_path']:
                f.write(f"- {source}\n")
            f.write("gen_file_path: *id001\n")
            f.write("target_kernel_functions:\n")
            for kernel in config['target_kernel_functions']:
                f.write(f"- {kernel}\n")
            f.write("compile_command:\n")
            for cmd in config['compile_command']:
                f.write(f"- {cmd}\n")
            f.write("correctness_command:\n")
            for cmd in config['correctness_command']:
                f.write(f"- {cmd}\n")
            f.write("performance_command:\n")
            for cmd in config['performance_command']:
                f.write(f"- {cmd}\n")
        
        print(f"Generated: {output_file}")
        generated_count += 1
    
    print(f"\nSummary:")
    print(f"  Generated {generated_count} YAML configuration files")
    print(f"  Location: {output_dir}")

if __name__ == "__main__":
    main()

