#!/usr/bin/env python3
"""
Test Runner Script for Pharmacy Backend System

This script provides easy execution of different test categories.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{'='*60}")
    print(f"🧪 {description}")
    print(f"{'='*60}")
    print(f"Running: {command}")
    print("-" * 60)
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=False)
        print(f"\n✅ {description} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ {description} failed with exit code {e.returncode}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Pharmacy Backend Test Runner')
    parser.add_argument('--category', choices=['unit', 'integration', 'api', 'flows', 'security', 'performance', 'all'], 
                       default='unit', help='Test category to run')
    parser.add_argument('--coverage', action='store_true', help='Generate coverage report')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    parser.add_argument('--fast', action='store_true', help='Run only fast tests')
    parser.add_argument('--slow', action='store_true', help='Run only slow tests')
    
    args = parser.parse_args()
    
    # Base pytest command
    base_cmd = "python -m pytest"
    
    if args.verbose:
        base_cmd += " -v"
    
    if args.coverage:
        base_cmd += " --cov=. --cov-report=html --cov-report=term-missing"
    
    # Test category commands
    test_commands = {
        'unit': f"{base_cmd} tests/unit/ -m unit",
        'integration': f"{base_cmd} tests/integration/ -m integration",
        'api': f"{base_cmd} tests/api/ -m api",
        'flows': f"{base_cmd} tests/flows/ -m flows",
        'security': f"{base_cmd} tests/security/ -m security",
        'performance': f"{base_cmd} tests/performance/ -m performance",
        'all': f"{base_cmd} tests/ -m 'not slow'"
    }
    
    # Speed filters
    if args.fast:
        base_cmd += " -m fast"
    elif args.slow:
        base_cmd += " -m slow"
    
    # Run tests
    if args.category == 'all':
        print("🚀 Running all tests...")
        success = True
        for category, command in test_commands.items():
            if category != 'all':
                if not run_command(command, f"Running {category} tests"):
                    success = False
    else:
        command = test_commands[args.category]
        success = run_command(command, f"Running {args.category} tests")
    
    # Summary
    print(f"\n{'='*60}")
    if success:
        print("🎉 All tests completed successfully!")
    else:
        print("💥 Some tests failed!")
        sys.exit(1)
    
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
