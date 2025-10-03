#!/usr/bin/env python3
"""
Script to validate YAML configuration files for hipBLASLt operations
"""

import os
import sys
import yaml
from pathlib import Path
from typing import List, Dict

def validate_yaml_file(yaml_path: Path) -> tuple[bool, List[str]]:
    """
    Validate a single YAML configuration file.
    
    Args:
        yaml_path: Path to the YAML file
    
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    # Check if file exists
    if not yaml_path.exists():
        return False, [f"File does not exist: {yaml_path}"]
    
    try:
        # Load YAML
        with open(yaml_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Required fields
        required_fields = [
            'source_file_path',
            'gen_file_path',
            'target_kernel_functions',
            'compile_command',
            'correctness_command',
            'performance_command'
        ]
        
        # Check required fields
        for field in required_fields:
            if field not in config:
                errors.append(f"Missing required field: {field}")
            elif not config[field]:
                errors.append(f"Empty field: {field}")
        
        # Validate field types
        if 'source_file_path' in config and not isinstance(config['source_file_path'], list):
            errors.append("source_file_path must be a list")
        
        if 'gen_file_path' in config and not isinstance(config['gen_file_path'], list):
            errors.append("gen_file_path must be a list")
        
        if 'target_kernel_functions' in config and not isinstance(config['target_kernel_functions'], list):
            errors.append("target_kernel_functions must be a list")
        
        if 'compile_command' in config and not isinstance(config['compile_command'], list):
            errors.append("compile_command must be a list")
        
        if 'correctness_command' in config and not isinstance(config['correctness_command'], list):
            errors.append("correctness_command must be a list")
        
        if 'performance_command' in config and not isinstance(config['performance_command'], list):
            errors.append("performance_command must be a list")
        
        # Check if at least one kernel function is specified
        if 'target_kernel_functions' in config and len(config['target_kernel_functions']) == 0:
            errors.append("At least one target kernel function must be specified")
        
        # Check if compile command is reasonable
        if 'compile_command' in config:
            compile_cmd = ' '.join(config['compile_command'])
            if 'install.sh' not in compile_cmd:
                errors.append("Compile command should include install.sh")
        
        # Check if correctness command includes test binary
        if 'correctness_command' in config:
            correctness_cmd = ' '.join(config['correctness_command'])
            if 'hipblaslt-test' not in correctness_cmd:
                errors.append("Correctness command should include hipblaslt-test")
        
        # Check if performance command includes profiling
        if 'performance_command' in config:
            perf_cmd = ' '.join(config['performance_command'])
            if 'rocprof' not in perf_cmd:
                errors.append("Performance command should include rocprof profiling")
            if 'hipblaslt-bench' not in perf_cmd:
                errors.append("Performance command should include hipblaslt-bench")
        
    except yaml.YAMLError as e:
        return False, [f"YAML parsing error: {e}"]
    except Exception as e:
        return False, [f"Unexpected error: {e}"]
    
    return len(errors) == 0, errors

def main():
    # Find all YAML files in the kernelgen directory
    kernelgen_dir = Path(__file__).parent.parent
    yaml_files = list(kernelgen_dir.glob("hipblaslt_*.yaml"))
    
    if not yaml_files:
        print("No YAML configuration files found.")
        return 1
    
    print(f"Validating {len(yaml_files)} YAML configuration files...")
    print(f"Directory: {kernelgen_dir}\n")
    
    total_files = len(yaml_files)
    valid_files = 0
    invalid_files = 0
    
    for yaml_file in sorted(yaml_files):
        is_valid, errors = validate_yaml_file(yaml_file)
        
        if is_valid:
            print(f"✓ {yaml_file.name} - VALID")
            valid_files += 1
        else:
            print(f"✗ {yaml_file.name} - INVALID")
            for error in errors:
                print(f"  - {error}")
            invalid_files += 1
    
    print(f"\nSummary:")
    print(f"  Total files: {total_files}")
    print(f"  Valid files: {valid_files}")
    print(f"  Invalid files: {invalid_files}")
    
    if invalid_files > 0:
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

