#!/usr/bin/env python3
"""
Script to analyze YAML configuration files for hipBLASLt operations
Provides statistics and insights about the configurations
"""

import os
import yaml
from pathlib import Path
from typing import List, Dict
from collections import Counter

def analyze_yaml_files(yaml_dir: Path) -> Dict:
    """
    Analyze all YAML files in the directory and generate statistics.
    
    Args:
        yaml_dir: Directory containing YAML files
    
    Returns:
        Dictionary containing analysis results
    """
    yaml_files = list(yaml_dir.glob("hipblaslt_*.yaml"))
    
    if not yaml_files:
        return {'error': 'No YAML files found'}
    
    analysis = {
        'total_configs': len(yaml_files),
        'operations': [],
        'total_kernels': 0,
        'kernels_per_operation': {},
        'common_kernels': Counter(),
        'source_files': set(),
        'operation_categories': Counter()
    }
    
    for yaml_file in yaml_files:
        try:
            with open(yaml_file, 'r') as f:
                config = yaml.safe_load(f)
            
            operation_name = yaml_file.stem.replace('hipblaslt_', '')
            analysis['operations'].append(operation_name)
            
            # Count kernels
            if 'target_kernel_functions' in config:
                num_kernels = len(config['target_kernel_functions'])
                analysis['total_kernels'] += num_kernels
                analysis['kernels_per_operation'][operation_name] = num_kernels
                
                # Track common kernels
                for kernel in config['target_kernel_functions']:
                    analysis['common_kernels'][kernel] += 1
            
            # Track source files
            if 'source_file_path' in config:
                for source in config['source_file_path']:
                    analysis['source_files'].add(source)
            
            # Categorize operations
            if 'extop' in operation_name:
                analysis['operation_categories']['Extended Operations'] += 1
            elif 'grouped' in operation_name:
                analysis['operation_categories']['Grouped Operations'] += 1
            elif 'batched' in operation_name:
                analysis['operation_categories']['Batched Operations'] += 1
            elif 'matmul' in operation_name:
                analysis['operation_categories']['GEMM Operations'] += 1
            else:
                analysis['operation_categories']['Other'] += 1
                
        except Exception as e:
            print(f"Error analyzing {yaml_file}: {e}")
    
    return analysis

def print_analysis(analysis: Dict):
    """Print analysis results in a readable format."""
    
    if 'error' in analysis:
        print(f"Error: {analysis['error']}")
        return
    
    print("=" * 70)
    print("hipBLASLt KernelGen Configuration Analysis")
    print("=" * 70)
    
    print(f"\n📊 Overall Statistics:")
    print(f"  Total configurations: {analysis['total_configs']}")
    print(f"  Total unique kernels: {analysis['total_kernels']}")
    print(f"  Unique source files: {len(analysis['source_files'])}")
    
    print(f"\n🎯 Operation Categories:")
    for category, count in analysis['operation_categories'].most_common():
        print(f"  {category}: {count}")
    
    print(f"\n📝 Operations:")
    for operation in sorted(analysis['operations']):
        num_kernels = analysis['kernels_per_operation'].get(operation, 0)
        print(f"  - {operation}: {num_kernels} kernel(s)")
    
    print(f"\n🔥 Most Common Kernels:")
    for kernel, count in analysis['common_kernels'].most_common(10):
        print(f"  {kernel}: appears in {count} operation(s)")
    
    print(f"\n📁 Core Source Files:")
    tensile_files = [f for f in analysis['source_files'] if 'Tensile' in f]
    extop_files = [f for f in analysis['source_files'] if 'Generator.py' in f]
    
    print(f"  Tensile source files: {len(tensile_files)}")
    print(f"  Extended operation generators: {len(extop_files)}")
    
    print("\n" + "=" * 70)

def main():
    kernelgen_dir = Path(__file__).parent.parent
    
    print(f"Analyzing YAML configurations in: {kernelgen_dir}\n")
    
    analysis = analyze_yaml_files(kernelgen_dir)
    print_analysis(analysis)

if __name__ == "__main__":
    main()

