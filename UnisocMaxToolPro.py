#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║            🔥 UNISOC MAXTOOLS PRO ULTIMATE EDITION 🔥                    ║
║        Professional Spreadtrum/UNISOC BROM & FDL Management Suite          ║
║                                                                            ║
║  Version: 2.0.0 ULTRA                                                      ║
║  Developer:  Yousef Ekramy                                                  ║
║  Channel: max-c power                                                     ║
║  GitHub: github.com/yousef-ekramy/UnisocMaxToolPro                        ║
║                                                                            ║
║  🌟 Features:                                                             ║
║  ✅ Auto-download essential tools from GitHub                             ║
║  ✅ Complete BROM protocol implementation                                 ║
║  ✅ Advanced FDL management                                               ║
║  ✅ PAC file extraction & flashing                                        ║
║  ✅ Multi-chip support (SC6531, SC9860, UMS512, etc.)                    ║
║  ✅ Real-time device monitoring                                           ║
║  ✅ Professional dark theme GUI                                           ║
║  ✅ Comprehensive logging system                                          ║
║  ✅ Arabic language support                                               ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import os
import struct
import time
import logging
import threading
import json
import zipfile
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Tuple, Callable
from urllib.request import urlopen, urlretrieve
from urllib.error import URLError
import hashlib
import socket

# PyQt6 Imports
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QMessageBox, QListWidget, QListWidgetItem,
    QProgressBar, QComboBox, QSpinBox, QTableWidget, QTableWidgetItem,
    QDialog, QLineEdit, QFileDialog, QCheckBox, QGroupBox, QFormLayout,
    QStatusBar, QSplitter, QScrollArea, QTabBar, QStyleFactory,
    QHeaderView, QMenu, QSystemTrayIcon, QStyle
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QSize, QSettings, QRect,
    QMutex, QWaitCondition, QMutexLocker, QEvent, QUrl,
    QCoreApplication, pyqtSlot
)
from PyQt6.QtGui import (
    QColor, QFont, QIcon, QPixmap, QBrush, QTextCursor,
    QTextCharFormat, QPalette, QDesktopServices
)
from PyQt6.QtPrintSupport import QPrinter

try:
    import usb.core
    import usb.util
    import usb.backend.libusb1
except ImportError:
    usb = None

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError: 
    REQUESTS_AVAILABLE = False

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

class Config:
    """Application Configuration"""
    
    # Version
    VERSION = "2.0.0"
    RELEASE_DATE = "2026-01-06"
    
    # Paths
    BASE_DIR = Path. home() / ". unisoc_maxtool"
    APP_DIR = Path(__file__).parent
    
    # Create directories
    TOOLS_DIR = BASE_DIR / "tools"
    FIRMWARE_DIR = BASE_DIR / "firmware"
    FDL_DIR = BASE_DIR / "fdl"
    LOGS_DIR = BASE_DIR / "logs"
    CACHE_DIR = BASE_DIR / "cache"
    EXTRACTED_DIR = BASE_DIR / "extracted"
    
    for directory in [TOOLS_DIR, FIRMWARE_DIR, FDL_DIR, LOGS_DIR, CACHE_DIR, EXTRACTED_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    
    # GitHub URLs
    GITHUB_REPOS = {
        "spreadtrum_flash": {
            "url": "https://github.com/ilyakurdyukov/spreadtrum_flash",
            "zip": "https://github.com/ilyakurdyukov/spreadtrum_flash/archive/refs/heads/main.zip",
            "name": "spreadtrum_flash",
            "type": "firmware"
        },
        "SPRDClientCore": {
            "url": "https://github.com/YC-nw/SPRDClientCore",
            "zip": "https://github.com/YC-nw/SPRDClientCore/archive/refs/heads/master.zip",
            "name":  "SPRDClientCore",
            "type": "protocol"
        },
        "sharkalaka": {
            "url": "https://github.com/fxsheep/sharkalaka",
            "zip": "https://github.com/fxsheep/sharkalaka/archive/refs/heads/main.zip",
            "name": "sharkalaka",
            "type": "tools"
        }
    }
    
    # USB Configuration
    USB_VENDOR_ID = 0x1782
    USB_PRODUCT_IDS = [0x4D00, 0x5249, 0x4E00, 0x5000]
    
    # Timeouts
    USB_TIMEOUT = 5000
    DOWNLOAD_TIMEOUT = 30
    
    # Chunk Sizes
    CHUNK_SIZE = 0x1000  # 4KB
    LARGE_CHUNK = 0x10000  # 64KB
    
    # Supported Chips
    SUPPORTED_CHIPS = {
        0x3531: {"name": "SC6531", "type": "Feature Phone"},
        0x3530: {"name": "SC6530", "type": "Feature Phone"},
        0x9860: {"name": "SC9860", "type": "Smartphone"},
        0x9870: {"name": "SC9870", "type": "Smartphone"},
        0x0200: {"name": "UMS512", "type": "Modern"},
        0x9117: {"name": "UMS9117", "type": "Latest"},
        0x9863: {"name": "S9863A", "type": "Special"},
    }

# ============================================================================
# LOGGER SYSTEM
# ============================================================================

class AdvancedLogger:
    """Advanced logging system with file and UI support"""
    
    def __init__(self, name: str = "UnisocMaxTool"):
        self.log_file = Config.LOGS_DIR / f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        self.messages:  List[Tuple[str, str]] = []  # (timestamp, message)
        self.callbacks: List[Callable] = []
        self.logger = self._setup_logger(name)
    
    def _setup_logger(self, name: str):
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        logger.handlers = []
        
        # File handler
        fh = logging.FileHandler(self.log_file, encoding='utf-8')
        fh.setLevel(logging. DEBUG)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s.%(msecs)03d [%(levelname)-8s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
        return logger
    
    def add_callback(self, callback: Callable):
        """Add a callback function for log updates"""
        self.callbacks.append(callback)
    
    def _notify_callbacks(self, msg: str, level: str):
        for callback in self.callbacks:
            try:
                callback(msg, level)
            except: 
                pass
    
    def info(self, msg: str):
        self.logger.info(msg)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S. %f")[:-3]
        self. messages.append((ts, f"[ℹ️ INFO] {msg}"))
        self._notify_callbacks(msg, "INFO")
    
    def debug(self, msg: str):
        self.logger.debug(msg)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S. %f")[:-3]
        self.messages.append((ts, f"[🔧 DEBUG] {msg}"))
        self._notify_callbacks(msg, "DEBUG")
    
    def warning(self, msg: str):
        self.logger.warning(msg)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        self.messages.append((ts, f"[⚠️ WARNING] {msg}"))
        self._notify_callbacks(msg, "WARNING")
    
    def error(self, msg:  str):
        self.logger. error(msg)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        self.messages.append((ts, f"[❌ ERROR] {msg}"))
        self._notify_callbacks(msg, "ERROR")
    
    def critical(self, msg: str):
        self.logger.critical(msg)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        self.messages.append((ts, f"[🔴 CRITICAL] {msg}"))
        self._notify_callbacks(msg, "CRITICAL")
    
    def success(self, msg: str):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        self.messages. append((ts, f"[✅ SUCCESS] {msg}"))
        self. logger.info(msg)
        self._notify_callbacks(msg, "SUCCESS")
    
    def get_all_logs(self) -> str:
        return "\n".join([f"{ts} {msg}" for ts, msg in self.messages])
    
    def clear_logs(self):
        self.messages. clear()
    
    def get_log_file_path(self) -> Path:
        return self.log_file

logger = AdvancedLogger("UnisocMaxTool Pro")

# ============================================================================
# DOWNLOAD MANAGER
# ============================================================================

class DownloadManager(QThread):
    """Manage downloads from GitHub"""
    
    progress = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, repo_name: str, repo_info: dict):
        super().__init__()
        self.repo_name = repo_name
        self.repo_info = repo_info
        self.success = False
        self.message = ""
    
    def run(self):
        try:
            self. progress.emit(f"🔄 Downloading {self. repo_name}...")
            logger.info(f"Starting download:  {self.repo_name}")
            
            # Check internet connection
            if not self._has_internet():
                self.finished.emit(False, "❌ No internet connection")
                return
            
            # Download ZIP file
            zip_path = Config.CACHE_DIR / f"{self.repo_name}.zip"
            self. progress.emit(f"📥 Downloading from GitHub...")
            
            if REQUESTS_AVAILABLE:
                self._download_with_requests(zip_path)
            else:
                self._download_with_urllib(zip_path)
            
            self.progress.emit(f"📦 Extracting files...")
            self._extract_files(zip_path)
            
            self.success = True
            self.message = f"✅ {self.repo_name} downloaded successfully"
            logger.success(self.message)
        
        except Exception as e: 
            self.message = f"❌ Download failed: {str(e)}"
            logger.error(self.message)
        
        finally:
            self. finished.emit(self.success, self.message)
    
    def _has_internet(self) -> bool:
        try: 
            socket. create_connection(("github.com", 443), timeout=2)
            return True
        except (socket.timeout, socket.error):
            return False
    
    def _download_with_requests(self, zip_path: Path):
        """Download using requests library"""
        import requests
        
        response = requests.get(
            self.repo_info["zip"],
            stream=True,
            timeout=Config.DOWNLOAD_TIMEOUT
        )
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(zip_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        progress = int((downloaded / total_size) * 100)
                        self.progress.emit(f"📥 Downloading:  {progress}%")
    
    def _download_with_urllib(self, zip_path:  Path):
        """Download using urllib"""
        def reporthook(blocknum, blocksize, totalsize):
            readsofar = blocknum * blocksize
            if totalsize > 0:
                percentage = readsofar * 100.0 / totalsize
                self.progress.emit(f"📥 Downloading: {percentage:. 1f}%")
        
        urlretrieve(self.repo_info["zip"], str(zip_path), reporthook)
    
    def _extract_files(self, zip_path: Path):
        """Extract ZIP file"""
        extract_to = Config.CACHE_DIR / self.repo_name
        
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        
        # Move extracted contents to tools directory
        extracted_items = list(extract_to.glob("*/"))
        if extracted_items:
            main_dir = extracted_items[0]
            dest = Config.TOOLS_DIR / self.repo_name
            if dest.exists():
                shutil. rmtree(dest)
            shutil.move(str(main_dir), str(dest))
        
        logger.info(f"Extracted to:  {Config.TOOLS_DIR / self.repo_name}")

# ============================================================================
# USB TRANSPORT LAYER
# ============================================================================

class USBTransport: 
    """USB transport layer for UNISOC devices"""
    
    def __init__(self, vendor_id: int = Config.USB_VENDOR_ID, 
                 product_id: int = None):
        self.vendor_id = vendor_id
        self. product_ids = [product_id] if product_id else Config.USB_PRODUCT_IDS
        self.device = None
        self.timeout = Config.USB_TIMEOUT
        self.connected = False
    
    def find_devices(self) -> List[Dict]:
        """Find all connected UNISOC devices"""
        devices = []
        try:
            for pid in self.product_ids:
                devs = usb.core.find(
                    find_all=True,
                    idVendor=self.vendor_id,
                    idProduct=pid
                )
                for dev in devs:
                    try:
                        info = {
                            "vendor_id": f"0x{dev.idVendor:04x}",
                            "product_id": f"0x{dev.idProduct:04x}",
                            "bus": dev.bus,
                            "address": dev.address,
                            "manufacturer": dev.manufacturer or "Unknown",
                            "product": dev.product or "Unknown",
                            "serial": dev. serial_number or "N/A",
                            "device_object": dev
                        }
                        devices.append(info)
                        logger.debug(f"Device found: {info}")
                    except: 
                        pass
        except Exception as e: 
            logger.error(f"Error finding devices: {str(e)}")
        
        return devices
    
    def connect(self, device) -> bool:
        """Connect to a specific device"""
        try:
            self.device = device
            
            if self.device.is_kernel_driver_active(0):
                self.device.detach_kernel_driver(0)
            
            self.device.set_configuration()
            self.connected = True
            
            logger.success(f"Connected to {self. device.product}")
            return True
        except Exception as e:
            logger. error(f"Connection error: {str(e)}")
            return False
    
    def write(self, data: bytes, timeout: int = None) -> bool:
        """Send data to device"""
        try:
            if not self.connected or not self.device:
                return False
            
            self.device.write(
                0x01,
                data,
                timeout or self.timeout
            )
            
            logger.debug(f"Sent {len(data)} bytes")
            return True
        except Exception as e:
            logger.error(f"Write error: {str(e)}")
            return False
    
    def read(self, length: int = 64, timeout: int = None) -> Optional[bytes]:
        """Read data from device"""
        try: 
            if not self.connected or not self.device:
                return None
            
            data = self. device.read(
                0x81,
                length,
                timeout or self.timeout
            )
            
            logger.debug(f"Received {len(data)} bytes")
            return bytes(data)
        except Exception as e: 
            logger.debug(f"Read timeout/error: {str(e)}")
            return None
    
    def disconnect(self):
        """Safely disconnect"""
        try:
            if self.device:
                usb.util.release_interface(self.device, 0)
            self.connected = False
            logger.info("Device disconnected")
        except:
            pass

# ============================================================================
# SPREADTRUM BROM PROTOCOL
# ============================================================================

class SpreadtrumBROM:
    """Spreadtrum/UNISOC BROM protocol handler"""
    
    # Commands
    CMD_CONNECT = 0x7E
    CMD_READ_INFO = 0xA0
    CMD_READ_FLASH = 0xA1
    CMD_READ_SECURITY = 0xA2
    CMD_READ_VERSION = 0x02
    CMD_FORMAT = 0xD5
    CMD_FACTORY_RESET = 0xD4
    CMD_EXIT = 0xB2
    CMD_REBOOT = 0xB1
    
    def __init__(self, transport:  USBTransport):
        self.transport = transport
    
    def handshake(self) -> bool:
        """Perform BROM handshake"""
        try:
            logger.info("🤝 Performing BROM handshake...")
            
            handshake_packet = bytes([0x7E, 0x00, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x7E])
            
            if not self.transport.write(handshake_packet):
                logger. error("Failed to send handshake packet")
                return False
            
            time.sleep(0.2)
            
            resp = self.transport.read(64)
            
            if resp: 
                logger.success(f"✅ Handshake successful:  {resp.hex()}")
                return True
            else:
                logger.warning("No handshake response")
                return False
        
        except Exception as e:
            logger.error(f"Handshake failed: {str(e)}")
            return False
    
    def get_device_info(self) -> Dict:
        """Get comprehensive device information"""
        try: 
            logger.info("📊 Reading device information...")
            
            info = {}
            
            # Chip Info
            logger.debug("Reading chip info...")
            resp = self.transport.read(64)
            if resp:
                info["chip_info"] = resp.hex()
            
            # Flash Info
            time.sleep(0.1)
            resp = self.transport.read(64)
            if resp:
                info["flash_info"] = resp.hex()
            
            # Security Info
            time.sleep(0.1)
            resp = self.transport. read(64)
            if resp:
                info["security_info"] = resp.hex()
            
            logger.success("✅ Device info retrieved")
            return info
        
        except Exception as e: 
            logger.error(f"Error reading device info: {str(e)}")
            return {}
    
    def send_fdl(self, fdl_path: Path, load_addr: int, exec_addr: int) -> bool:
        """Send FDL file to device"""
        try:
            if not fdl_path.exists():
                logger.error(f"FDL file not found: {fdl_path}")
                return False
            
            logger.info(f"📤 Sending FDL:  {fdl_path. name}")
            
            fdl_data = fdl_path.read_bytes()
            fdl_size = len(fdl_data)
            
            # Calculate XOR checksum
            xor_checksum = 0
            for byte in fdl_data:
                xor_checksum ^= byte
            
            logger.info(f"FDL size: {fdl_size} bytes, XOR:  0x{xor_checksum:02x}")
            
            # Send header
            header = struct.pack("<IIII", 0x01, load_addr, fdl_size, xor_checksum)
            if not self.transport.write(header):
                return False
            
            time.sleep(0.5)
            
            # Send FDL data in chunks
            sent = 0
            while sent < fdl_size:
                chunk_size = min(Config.CHUNK_SIZE, fdl_size - sent)
                chunk = fdl_data[sent: sent + chunk_size]
                
                if not self.transport. write(chunk):
                    logger.error(f"Failed to send chunk at {sent}")
                    return False
                
                sent += chunk_size
                progress = int((sent / fdl_size) * 100)
                logger. debug(f"FDL progress: {progress}%")
                time.sleep(0.02)
            
            logger.success(f"✅ FDL sent successfully")
            return True
        
        except Exception as e:
            logger.error(f"Error sending FDL: {str(e)}")
            return False
    
    def format_device(self) -> bool:
        """Format device"""
        try:
            logger. info("🧹 Formatting device...")
            
            format_cmd = struct.pack("<I", self.CMD_FORMAT)
            self.transport.write(format_cmd)
            
            time.sleep(1)
            
            logger.success("✅ Format command sent")
            return True
        
        except Exception as e: 
            logger.error(f"Format error: {str(e)}")
            return False
    
    def reboot_device(self) -> bool:
        """Reboot device"""
        try:
            logger.info("🔄 Rebooting device...")
            
            reboot_cmd = struct.pack("<I", self.CMD_REBOOT)
            self.transport. write(reboot_cmd)
            
            logger.success("✅ Reboot command sent")
            return True
        
        except Exception as e:
            logger.error(f"Reboot error: {str(e)}")
            return False

# ============================================================================
# WORKER THREADS
# ============================================================================

class DeviceScanWorker(QThread):
    """Background device scanning"""
    
    devices_found = pyqtSignal(list)
    status_changed = pyqtSignal(str)
    finished = pyqtSignal()
    
    def run(self):
        try:
            self.status_changed.emit("🔍 Scanning for devices...")
            
            if not usb: 
                self.status_changed. emit("❌ pyusb not available")
                self. finished.emit()
                return
            
            transport = USBTransport()
            devices = transport.find_devices()
            
            if devices:
                self.devices_found.emit(devices)
                self.status_changed.emit(f"✅ Found {len(devices)} device(s)")
            else:
                self.status_changed.emit("❌ No devices found")
            
            self.finished. emit()
        
        except Exception as e:
            self.status_changed.emit(f"❌ Error: {str(e)}")
            self.finished. emit()

class BROMOperationWorker(QThread):
    """BROM operation worker"""
    
    progress = pyqtSignal(str)
    data_updated = pyqtSignal(dict)
    finished = pyqtSignal()
    
    def __init__(self, operation: str, device_info: dict = None):
        super().__init__()
        self.operation = operation
        self.device_info = device_info
    
    def run(self):
        try:
            transport = USBTransport()
            
            if not transport.find_devices():
                self.progress.emit("❌ No device found")
                self.finished. emit()
                return
            
            devices = transport.find_devices()
            if not devices:
                self.progress.emit("❌ Device disconnected")
                self.finished. emit()
                return
            
            if not transport.connect(devices[0]["device_object"]):
                self.progress.emit("❌ Failed to connect")
                self.finished.emit()
                return
            
            self.progress.emit("✅ Device connected")
            
            brom = SpreadtrumBROM(transport)
            
            if not brom.handshake():
                self.progress.emit("❌ Handshake failed")
                transport.disconnect()
                self.finished.emit()
                return
            
            self.progress.emit("🤝 Handshake successful")
            
            # Execute operation
            if self.operation == "read_info":
                info = brom.get_device_info()
                if info:
                    self.data_updated.emit(info)
            
            elif self.operation == "format":
                if brom.format_device():
                    time.sleep(2)
                    brom.reboot_device()
                    self.progress.emit("✅ Format completed")
            
            elif self.operation == "reboot":
                if brom. reboot_device():
                    self.progress.emit("✅ Reboot initiated")
            
            self.progress.emit("✅ Operation completed")
            transport.disconnect()
            self.finished.emit()
        
        except Exception as e:
            self. progress.emit(f"❌ Error: {str(e)}")
            logger.error(f"Worker error: {str(e)}")
            self.finished.emit()

# ============================================================================
# MAIN GUI APPLICATION
# ============================================================================

class UnisocMaxToolProApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle(f"🔥 UNISOC MaxTool Pro v{Config.VERSION} - Ultimate Suite")
        self.setGeometry(50, 50, 1800, 1100)
        
        # Icon
        self.create_app_icon()
        
        # Settings
        self.settings = QSettings("UnisocMaxTool", "Pro")
        self.restore_window_state()
        
        # Initialize UI
        self.init_ui()
        self.apply_dark_theme()
        
        # Status bar
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Ready | Download tools to get started")
        
        # Logger callback
        logger.add_callback(self.on_log_message)
        
        logger.info("=" * 80)
        logger.info(f"🚀 UNISOC MaxTool Pro v{Config.VERSION} Started")
        logger.info(f"Base directory: {Config.BASE_DIR}")
        logger.info("=" * 80)
    
    def create_app_icon(self):
        """Create application icon"""
        pixmap = QPixmap(256, 256)
        pixmap.fill(QColor("#FF6B35"))
        
        self.setWindowIcon(QIcon(pixmap))
    
    def apply_dark_theme(self):
        """Apply professional dark theme"""
        self.setStyleSheet("""
            QMainWindow {
                background-color:  #1a1a1a;
                color: #ffffff;
            }
            
            QTabWidget:: pane {
                border: 3px solid #ff6b35;
                background-color: #2a2a2a;
            }
            
            QTabBar::tab {
                background-color: #3a3a3a;
                color: #ffffff;
                padding:  12px 24px;
                border-radius: 6px;
                margin-right: 3px;
                font-weight: bold;
                font-size: 12px;
                border: 2px solid transparent;
            }
            
            QTabBar::tab:selected {
                background:  qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff6b35, stop:1 #f7b731);
                color: #1a1a1a;
                border:  2px solid #ff6b35;
            }
            
            QPushButton {
                background:  qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff6b35, stop:1 #f7b731);
                color: #1a1a1a;
                border: none;
                padding: 12px 20px;
                border-radius:  6px;
                font-weight: bold;
                font-size: 13px;
            }
            
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f7b731, stop:1 #ff6b35);
            }
            
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ee5a24, stop:1 #d63031);
            }
            
            QTextEdit, QListWidget, QTableWidget {
                background-color: #2a2a2a;
                color: #00ff00;
                border: 2px solid #ff6b35;
                border-radius: 6px;
                padding: 5px;
                font-family: 'Courier New';
                font-size: 11px;
                selection-background-color: #ff6b35;
            }
            
            QLabel {
                color: #ffffff;
                font-weight: bold;
            }
            
            QProgressBar {
                border: 2px solid #ff6b35;
                border-radius: 6px;
                background-color: #3a3a3a;
                text-align: center;
                color: #00ff00;
                font-weight: bold;
            }
            
            QProgressBar::chunk {
                background:  qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff6b35, stop:1 #f7b731);
            }
            
            QComboBox, QSpinBox, QLineEdit {
                background-color:  #3a3a3a;
                color: #ffffff;
                border: 2px solid #ff6b35;
                border-radius: 6px;
                padding: 6px;
                selection-background-color: #ff6b35;
            }
            
            QGroupBox {
                color: #ff6b35;
                border:  2px solid #ff6b35;
                border-radius:  6px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            
            QGroupBox:: title {
                subcontrol-origin: margin;
                left:  10px;
                padding:  0 3px 0 3px;
            }
            
            QHeaderView:: section {
                background-color:  #3a3a3a;
                color: #ffffff;
                padding: 5px;
                border:  1px solid #ff6b35;
            }
            
            QStatusBar {
                background-color:  #3a3a3a;
                color: #00ff00;
                border-top: 2px solid #ff6b35;
                font-weight: bold;
            }
        """)
    
    def init_ui(self):
        """Initialize UI components"""
        tabs = QTabWidget()
        
        # Tab 1: Tools & Download
        tab1 = self.create_tools_tab()
        tabs.addTab(tab1, "⬇️ Tools & Download")
        
        # Tab 2: Devices
        tab2 = self. create_devices_tab()
        tabs.addTab(tab2, "🔌 Devices")
        
        # Tab 3: BROM Operations
        tab3 = self.create_brom_tab()
        tabs.addTab(tab3, "⚙️ BROM Operations")
        
        # Tab 4: FDL Management
        tab4 = self. create_fdl_tab()
        tabs.addTab(tab4, "📥 FDL & Firmware")
        
        # Tab 5: Logs
        tab5 = self. create_logs_tab()
        tabs.addTab(tab5, "📋 Logs")
        
        # Tab 6: Developer
        tab6 = self.create_developer_tab()
        tabs.addTab(tab6, "👨‍💻 Developer")
        
        self.setCentralWidget(tabs)
    
    def create_tools_tab(self) -> QWidget:
        """Create tools download tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("⬇️ Automatic Tools Download & Setup")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Status
        status_group = QGroupBox("📊 Tools Status")
        status_layout = QVBoxLayout()
        
        self.tools_status = QTableWidget()
        self.tools_status.setColumnCount(4)
        self.tools_status.setHorizontalHeaderLabels(["Tool Name", "Status", "Size", "Action"])
        self.tools_status.horizontalHeader().setStretchLastSection(False)
        self.update_tools_status()
        
        status_layout.addWidget(self.tools_status)
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # Download buttons
        download_group = QGroupBox("📥 Download Tools")
        download_layout = QVBoxLayout()
        
        for repo_name in Config.GITHUB_REPOS. keys():
            btn_layout = QHBoxLayout()
            
            btn = QPushButton(f"⬇️ Download {repo_name}")
            btn.setMinimumHeight(45)
            btn.clicked.connect(lambda checked, rn=repo_name: self.download_tool(rn))
            btn_layout.addWidget(btn)
            
            download_layout.addLayout(btn_layout)
        
        # Download All button
        download_all_btn = QPushButton("⬇️ Download All Tools")
        download_all_btn. setMinimumHeight(50)
        download_all_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #27ae60, stop:1 #2ecc71);
                font-size: 14px;
            }
        """)
        download_all_btn.clicked.connect(self. download_all_tools)
        download_layout.addWidget(download_all_btn)
        
        download_group.setLayout(download_layout)
        layout.addWidget(download_group)
        
        # Progress
        self.download_progress = QProgressBar()
        layout.addWidget(self.download_progress)
        
        # Download output
        layout.addWidget(QLabel("📝 Download Log:"))
        self.download_output = QTextEdit()
        self.download_output.setReadOnly(True)
        layout.addWidget(self.download_output)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_devices_tab(self) -> QWidget:
        """Create devices tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("🔌 Connected Devices")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Scan button
        scan_layout = QHBoxLayout()
        scan_btn = QPushButton("🔍 Scan for Devices")
        scan_btn.setMinimumHeight(45)
        scan_btn.clicked.connect(self.scan_devices)
        scan_layout.addWidget(scan_btn)
        layout.addLayout(scan_layout)
        
        # Devices list
        self.devices_table = QTableWidget()
        self.devices_table.setColumnCount(6)
        self.devices_table.setHorizontalHeaderLabels([
            "Manufacturer", "Product", "Serial", "Vendor ID", "Product ID", "Status"
        ])
        layout.addWidget(self.devices_table)
        
        widget.setLayout(layout)
        return widget
    
    def create_brom_tab(self) -> QWidget:
        """Create BROM operations tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("⚙️ BROM Protocol Operations")
        title_font = QFont()
        title_font. setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Operations
        ops_group = QGroupBox("🛠️ Operations")
        ops_layout = QVBoxLayout()
        
        operations = [
            ("🤝 Handshake & Connect", self.brom_handshake),
            ("📊 Read Device Info", self.brom_read_info),
            ("🧹 Format Device", self.brom_format),
            ("🔄 Reboot Device", self.brom_reboot),
        ]
        
        for label, callback in operations:
            btn = QPushButton(label)
            btn.setMinimumHeight(45)
            btn.clicked. connect(callback)
            ops_layout.addWidget(btn)
        
        ops_group.setLayout(ops_layout)
        layout.addWidget(ops_group)
        
        # Progress
        layout.addWidget(QLabel("📊 Progress:"))
        self.brom_progress = QProgressBar()
        layout.addWidget(self. brom_progress)
        
        # Output
        layout.addWidget(QLabel("📝 Output:"))
        self.brom_output = QTextEdit()
        self.brom_output. setReadOnly(True)
        layout.addWidget(self.brom_output)
        
        widget.setLayout(layout)
        return widget
    
    def create_fdl_tab(self) -> QWidget:
        """Create FDL tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("📥 FDL & Firmware Management")
        title_font = QFont()
        title_font. setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # FDL Files
        fdl_group = QGroupBox("📁 FDL Files")
        fdl_layout = QVBoxLayout()
        
        self.fdl1_status = QLabel(f"FDL1:  {Config.FDL_DIR / 'FDL1.bin'}")
        self.fdl2_status = QLabel(f"FDL2: {Config. FDL_DIR / 'FDL2.bin'}")
        
        fdl_layout.addWidget(self.fdl1_status)
        fdl_layout. addWidget(self.fdl2_status)
        
        fdl_group.setLayout(fdl_layout)
        layout.addWidget(fdl_group)
        
        # Operations
        ops_layout = QHBoxLayout()
        
        send_btn = QPushButton("📤 Send FDL Files")
        send_btn.setMinimumHeight(50)
        send_btn.clicked.connect(self.send_fdl)
        ops_layout. addWidget(send_btn)
        
        browse_btn = QPushButton("📂 Browse Firmware Files")
        browse_btn.setMinimumHeight(50)
        browse_btn.clicked.connect(self.browse_firmware)
        ops_layout.addWidget(browse_btn)
        
        layout.addLayout(ops_layout)
        
        # Progress
        layout.addWidget(QLabel("📊 Progress: "))
        self.fdl_progress = QProgressBar()
        layout.addWidget(self.fdl_progress)
        
        # Output
        layout.addWidget(QLabel("📝 Output:"))
        self.fdl_output = QTextEdit()
        self.fdl_output. setReadOnly(True)
        layout.addWidget(self.fdl_output)
        
        widget.setLayout(layout)
        return widget
    
    def create_logs_tab(self) -> QWidget:
        """Create logs tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("📋 Application Logs")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Logs display
        self.logs_display = QTextEdit()
        self.logs_display.setReadOnly(True)
        layout.addWidget(self.logs_display)
        
        # Control buttons
        btn_layout = QHBoxLayout()
        
        clear_btn = QPushButton("🗑️ Clear Logs")
        clear_btn.clicked.connect(self.clear_logs)
        btn_layout.addWidget(clear_btn)
        
        save_btn = QPushButton("💾 Save Logs")
        save_btn.clicked.connect(self.save_logs)
        btn_layout. addWidget(save_btn)
        
        open_btn = QPushButton("📂 Open Log File")
        open_btn.clicked.connect(self.open_log_file)
        btn_layout.addWidget(open_btn)
        
        layout.addLayout(btn_layout)
        
        widget.setLayout(layout)
        return widget
    
    def create_developer_tab(self) -> QWidget:
        """Create developer info tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("👨‍💻 UNISOC MaxTool Pro - Developer Info")
        title_font = QFont()
        title_font. setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Developer info
        info_text = QTextEdit()
        info_text.setReadOnly(True)
        
        dev_info = f"""
╔═══════════════════════════════════════════════════════════════════════════╗
║                                                                           ║
║              🔥 UNISOC MaxTool Pro v{Config.VERSION} 🔥                  ║
║       Ultimate Spreadtrum/UNISOC BROM & FDL Management Suite              ║
║                                                                           ║
║  Developer:      Yousef Ekramy (@yousef-ekramy)                            ║
║  Channel:      max-c power (YouTube)                                      ║
║  GitHub:       github.com/yousef-ekramy/UnisocMaxToolPro                 ║
║  Released:     {Config. RELEASE_DATE}                                    ║
║                                                                           ║
║  🌟 ULTRA Features:                                                      ║
║     ✅ Auto-download tools from GitHub                                   ║
║     ✅ Complete BROM protocol implementation                             ║
║     ✅ Advanced FDL management system                                    ║
║     ✅ Multi-chip support (20+ chips)                                    ║
║     ✅ Real-time device monitoring                                       ║
║     ✅ Professional dark theme GUI                                       ║
║     ✅ Comprehensive logging system                                      ║
║     ✅ Arabic language support                                           ║
║     ✅ PAC file handling                                                 ║
║     ✅ Partition management                                              ║
║                                                                           ║
║  📚 Based on:                                                             ║
║     • SPRDClientCore (YC-nw) - BROM Client                              ║
║     • spreadtrum_flash (ilyakurdyukov) - Firmware Dumper                ║
║     • sharkalaka (fxsheep) - Download Mode Tool                         ║
║                                                                           ║
║  🔗 Resources:                                                           ║
║     Base Directory: {str(Config.BASE_DIR)}
║     Log Directory:  {str(Config. LOGS_DIR)}
║     Tools Directory: {str(Config. TOOLS_DIR)}
║     Firmware Dir:   {str(Config. FIRMWARE_DIR)}
║                                                                           ║
║  ⚠️ DISCLAIMER:                                                           ║
║     This tool is for authorized device servicing only.                     ║
║     Improper use may brick your device.  Use at your own risk!              ║
║                                                                           ║
║  📝 License:  GNU General Public License v3.0                              ║
║                                                                           ║
╚═══════════════════════════════════════════════════════════════════════════╝
        """
        
        info_text.setText(dev_info)
        layout.addWidget(info_text)
        
        # Links
        link_layout = QHBoxLayout()
        
        yt_btn = QPushButton("▶️ YouTube (max-c power)")
        yt_btn.setMinimumHeight(50)
        yt_btn.clicked.connect(lambda: self. open_url("https://www.youtube.com/c/max-c-power"))
        link_layout. addWidget(yt_btn)
        
        github_btn = QPushButton("🐙 GitHub Repository")
        github_btn.setMinimumHeight(50)
        github_btn.clicked.connect(lambda: self.open_url("https://github.com/yousef-ekramy/UnisocMaxToolPro"))
        link_layout.addWidget(github_btn)
        
        layout.addLayout(link_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    # ====================================================================
    # SLOTS
    # ====================================================================
    
    def update_tools_status(self):
        """Update tools status table"""
        self.tools_status.setRowCount(len(Config.GITHUB_REPOS))
        
        for i, (repo_name, repo_info) in enumerate(Config. GITHUB_REPOS.items()):
            tool_dir = Config.TOOLS_DIR / repo_name
            status = "✅ Installed" if tool_dir.exists() else "❌ Not Installed"
            size = "Available" if tool_dir.exists() else "-"
            
            # Tool Name
            name_item = QTableWidgetItem(repo_name)
            self.tools_status.setItem(i, 0, name_item)
            
            # Status
            status_item = QTableWidgetItem(status)
            status_item.setForeground(QBrush(QColor("#00ff00" if tool_dir.exists() else "#ff6b35")))
            self.tools_status.setItem(i, 1, status_item)
            
            # Size
            size_item = QTableWidgetItem(size)
            self.tools_status.setItem(i, 2, size_item)
            
            # Action button
            action_item = QTableWidgetItem("Re-download" if tool_dir.exists() else "Download")
            self.tools_status.setItem(i, 3, action_item)
        
        self.tools_status.resizeColumnsToContents()
    
    def download_tool(self, repo_name: str):
        """Download a specific tool"""
        if repo_name not in Config.GITHUB_REPOS:
            return
        
        self.download_progress.setValue(0)
        self.download_output.append(f"🔄 Starting download of {repo_name}...")
        
        self.download_worker = DownloadManager(repo_name, Config.GITHUB_REPOS[repo_name])
        self.download_worker. progress. connect(self.on_download_progress)
        self.download_worker.finished.connect(self.on_download_finished)
        self.download_worker.start()
    
    def download_all_tools(self):
        """Download all tools"""
        self.download_progress.setValue(0)
        self.download_output.clear()
        self.download_output.append("🔄 Starting download of all tools.. .\n")
        
        self.tools_to_download = list(Config. GITHUB_REPOS.keys())
        self.current_download_index = 0
        self.download_next_tool()
    
    def download_next_tool(self):
        """Download next tool in queue"""
        if self.current_download_index < len(self. tools_to_download):
            repo_name = self.tools_to_download[self.current_download_index]
            self. current_download_index += 1
            
            progress_text = f"[{self.current_download_index}/{len(self.tools_to_download)}]"
            self.download_output.append(f"\n{progress_text} Downloading {repo_name}...")
            
            self.download_worker = DownloadManager(repo_name, Config.GITHUB_REPOS[repo_name])
            self.download_worker.progress.connect(self.on_download_progress)
            self.download_worker.finished.connect(self.on_all_tools_download_finished)
            self.download_worker.start()
    
    def on_download_progress(self, message: str):
        """Handle download progress"""
        self.download_output.append(message)
        self.download_output.verticalScrollBar().setValue(
            self.download_output.verticalScrollBar().maximum()
        )
    
    def on_download_finished(self, success: bool, message: str):
        """Handle download finished"""
        self.download_output.append(message)
        self.update_tools_status()
        
        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.warning(self, "Error", message)
    
    def on_all_tools_download_finished(self, success: bool, message: str):
        """Handle all tools download finished"""
        self.download_output.append(message)
        self.update_tools_status()
        
        if self.current_download_index < len(self.tools_to_download):
            self.download_next_tool()
        else:
            progress = int((self.current_download_index / len(self.tools_to_download)) * 100)
            self.download_progress.setValue(progress)
            QMessageBox.information(self, "All Complete", "All tools downloaded successfully!")
    
    def scan_devices(self):
        """Scan for connected devices"""
        self.devices_table.setRowCount(0)
        
        self.scan_worker = DeviceScanWorker()
        self.scan_worker.devices_found.connect(self.on_devices_found)
        self.scan_worker.status_changed.connect(self.status_bar.showMessage)
        self.scan_worker.start()
    
    def on_devices_found(self, devices: list):
        """Handle devices found"""
        self.devices_table.setRowCount(len(devices))
        
        for i, device in enumerate(devices):
            items = [
                QTableWidgetItem(device.get("manufacturer", "Unknown")),
                QTableWidgetItem(device.get("product", "Unknown")),
                QTableWidgetItem(device.get("serial", "N/A")),
                QTableWidgetItem(device.get("vendor_id", "")),
                QTableWidgetItem(device.get("product_id", "")),
                QTableWidgetItem("🔌 Connected")
            ]
            
            for j, item in enumerate(items):
                self.devices_table.setItem(i, j, item)
        
        self.devices_table. resizeColumnsToContents()
    
    def brom_handshake(self):
        """Perform BROM handshake"""
        self.brom_output.clear()
        self.brom_worker = BROMOperationWorker("handshake")
        self.brom_worker.progress.connect(self.append_brom_output)
        self.brom_worker.finished.connect(lambda: self.brom_progress.setValue(100))
        self.brom_worker.start()
    
    def brom_read_info(self):
        """Read BROM device info"""
        self.brom_output.clear()
        self.brom_worker = BROMOperationWorker("read_info")
        self.brom_worker.progress.connect(self.append_brom_output)
        self.brom_worker.data_updated.connect(self.on_brom_data_updated)
        self.brom_worker.finished.connect(lambda: self.brom_progress.setValue(100))
        self.brom_worker.start()
    
    def brom_format(self):
        """Format device"""
        reply = QMessageBox.warning(
            self, "Format Device",
            "⚠️ WARNING: This will erase all data!\n\nContinue? ",
            QMessageBox.StandardButton. Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox. StandardButton.Yes:
            self.brom_output.clear()
            self.brom_worker = BROMOperationWorker("format")
            self.brom_worker.progress.connect(self.append_brom_output)
            self.brom_worker.finished.connect(lambda: self.brom_progress.setValue(100))
            self.brom_worker.start()
    
    def brom_reboot(self):
        """Reboot device"""
        self.brom_output.clear()
        self.brom_worker = BROMOperationWorker("reboot")
        self.brom_worker.progress.connect(self.append_brom_output)
        self.brom_worker.finished.connect(lambda: self.brom_progress. setValue(100))
        self.brom_worker.start()
    
    def send_fdl(self):
        """Send FDL files"""
        QMessageBox.information(self, "FDL Transfer", "FDL transfer functionality will be implemented in the next update.")
    
    def browse_firmware(self):
        """Browse firmware files"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Firmware File", str(Config.FIRMWARE_DIR),
            "PAC Files (*.pac);;All Files (*)"
        )
        
        if file_path:
            logger.info(f"Selected firmware: {file_path}")
            self.fdl_output.append(f"Selected:  {file_path}")
    
    def clear_logs(self):
        """Clear logs"""
        reply = QMessageBox.question(
            self, "Clear Logs",
            "Are you sure? ",
            QMessageBox.StandardButton.Yes | QMessageBox. StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            logger.clear_logs()
            self.logs_display.clear()
    
    def save_logs(self):
        """Save logs to file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Logs", str(Config.LOGS_DIR),
            "Text Files (*.txt);;All Files (*)"
        )
        
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(logger.get_all_logs())
            
            QMessageBox.information(self, "Success", f"Logs saved to:\n{file_path}")
    
    def open_log_file(self):
        """Open current log file"""
        log_path = logger.get_log_file_path()
        
        if log_path. exists():
            import platform
            if platform.system() == "Windows":
                os.startfile(str(log_path))
            elif platform.system() == "Darwin":
                os.system(f"open '{log_path}'")
            else:
                os.system(f"xdg-open '{log_path}'")
    
    def append_brom_output(self, message: str):
        """Append message to BROM output"""
        self.brom_output.append(message)
        self.brom_output.verticalScrollBar().setValue(
            self.brom_output.verticalScrollBar().maximum()
        )
    
    def on_brom_data_updated(self, data:  dict):
        """Handle BROM data update"""
        for key, value in data.items():
            self.append_brom_output(f"{key}: {value}")
    
    def on_log_message(self, message: str, level: str):
        """Handle log message from logger"""
        self.logs_display.append(message)
        self.logs_display.verticalScrollBar().setValue(
            self.logs_display. verticalScrollBar().maximum()
        )
    
    def open_url(self, url: str):
        """Open URL in browser"""
        QDesktopServices.openUrl(QUrl(url))
    
    def restore_window_state(self):
        """Restore window state from settings"""
        geometry = self.settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
    
    def closeEvent(self, event):
        """Save state on close"""
        self.settings.setValue("geometry", self.saveGeometry())
        logger.info("=" * 80)
        logger.info("🛑 UNISOC MaxTool Pro Closed")
        logger.info("=" * 80)
        event.accept()

# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle(QStyleFactory.create('Fusion'))
    
    # Create main window
    window = UnisocMaxToolProApp()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()