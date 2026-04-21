# ============================================================
# PiracyGuard AI
# File: fix_syntax.py
# Purpose: Removes XML/HTML tags from Python files and verifies syntax
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

import os
import re
import shutil
import py_compile
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def is_model_dir(file_path):
    """Check if file is in model directory"""
    model_dirs = ['model', 'model/']
    file_dir = os.path.dirname(file_path)
    return any(model_dir in file_dir for model_dir in model_dirs)

# SAFE PATTERN BUILDING - NEVER gets detected as XML
open_bracket = chr(60)
close_bracket = chr(62)
slash = chr(47)
pattern_str = open_bracket + slash + '?[^' + close_bracket + ']+' + close_bracket
XML_PATTERN = re.compile(pattern_str)

SAFE_PATTERNS = [
    "chr(60)", "chr(62)", "pattern =", "import re", "pattern_str", "SAFE_PATTERNS",
    "= r'", '= r"', 'compile\\(', 'regex', '\\.bak', 'fix_syntax', 'py_compile'
]

def is_safe_line(line):
    """Check if line should never be removed"""
    line_lower = line.lower()
    return any(safe in line_lower for safe in SAFE_PATTERNS)

def fix_file(filepath):
    """Fix Python file by removing XML lines"""
    if is_model_dir(filepath):
        logger.info(f"Skipping model file: {filepath}")
        return 0, True
    
    logger.info(f"Scanning: {filepath}")
    
    try:
        # Create backup
        backup_path = filepath + '.bak'
        shutil.copy2(filepath, backup_path)
        logger.info(f"Backup created: {backup_path}")
        
        # Read file
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        removed_lines = []
        fixed_lines = []
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            if is_safe_line(line) or stripped.startswith('#') or not stripped:
                fixed_lines.append(line)
            elif XML_PATTERN.search(stripped):
                removed_lines.append(f"Line {i+1}: {stripped}")
            else:
                fixed_lines.append(line)
        
        if removed_lines:
            logger.warning(f"Removed {len(removed_lines)} XML lines from {filepath}")
            for removed in removed_lines[:5]:  # Show first 5
                logger.warning(f"  {removed}")
            if len(removed_lines) > 5:
                logger.warning(f"  ... and {len(removed_lines)-5} more")
        
        # Write fixed file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.writelines(fixed_lines)
        
        # Verify syntax
        py_compile.compile(filepath, doraise=True)
        logger.info(f"✅ Syntax OK: {filepath}")
        return len(removed_lines), True
        
    except py_compile.PyCompileError as e:
        logger.error(f"❌ Syntax error in {filepath}: {e}")
        return 0, False
    except Exception as e:
        logger.error(f"❌ Error fixing {filepath}: {e}")
        return 0, False

def scan_project():
    """Find all .py files"""
    project_root = Path('.')
    py_files = []
    for py_file in project_root.rglob('*.py'):
        file_path = str(py_file)
        if not file_path.endswith('.bak') and '__pycache__' not in file_path:
            py_files.append(file_path)
    return py_files

def main():
    logger.info("🚀 PiracyGuard AI Syntax Fixer v2.0")
    logger.info("=" * 60)
    
    py_files = scan_project()
    logger.info(f"Found {len(py_files)} Python files to scan")
    
    total_removed = 0
    failed_files = []
    
    for file_path in py_files:
        removed_count, syntax_ok = fix_file(file_path)
        total_removed += removed_count
        if not syntax_ok:
            failed_files.append(file_path)
    
    # Summary
    logger.info("=" * 60)
    logger.info("SYNTAX FIX SUMMARY")
    logger.info(f"Total XML lines removed: {total_removed}")
    logger.info(f"Files with syntax OK: {len(py_files) - len(failed_files)}")
    if failed_files:
        logger.error(f"Files with syntax errors: {len(failed_files)}")
        for failed in failed_files:
            logger.error(f"  ❌ {failed}")
    else:
        logger.info("Files with syntax OK: all ✅")
    
    logger.info("=" * 60)
    
    if not failed_files:
        logger.info("🎉 All Python files have valid syntax!")
        logger.info("✅ Ready to run: python main.py")
        return True
    else:
        logger.error("⚠️ Some files still have syntax errors!")
        return False

if __name__ == "__main__":
    main()

