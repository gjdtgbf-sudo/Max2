#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Installation script for UNISOC MaxTool Pro
"""

import sys
import subprocess
from pathlib import Path

def install_dependencies():
    """Install required dependencies"""
    print("🔧 Installing dependencies...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "-r", "requirements.txt"
        ])
        print("✅ Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError: 
        print("❌ Failed to install dependencies")
        return False

def create_directories():
    """Create necessary directories"""
    print("📁 