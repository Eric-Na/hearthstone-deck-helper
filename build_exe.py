#!/usr/bin/env python3
"""
Build script for creating Windows executable using PyInstaller.

This script packages the Hearthstone Deck Helper into a standalone .exe
that can run on Windows without requiring Python installation.

Usage:
    python build_exe.py
    
Output:
    dist/HearthstoneDeckHelper.exe (single file executable)
    dist/HearthstoneDeckHelper/ (directory with dependencies)
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def check_dependencies():
    """Check if PyInstaller is installed."""
    try:
        import PyInstaller
        print(f"✓ PyInstaller {PyInstaller.__version__} found")
        return True
    except ImportError:
        print("❌ PyInstaller not found")
        print("Install with: pip install pyinstaller")
        return False


def clean_build_dirs():
    """Remove old build artifacts."""
    print("\n📁 Cleaning old build directories...")
    
    dirs_to_clean = ['build', 'dist', '__pycache__']
    for dir_name in dirs_to_clean:
        if Path(dir_name).exists():
            shutil.rmtree(dir_name)
            print(f"  Removed: {dir_name}/")
    
    # Remove .spec files
    for spec_file in Path('.').glob('*.spec'):
        spec_file.unlink()
        print(f"  Removed: {spec_file}")


def create_icon():
    """Create application icon (placeholder)."""
    print("\n🎨 Icon setup...")
    
    icon_path = Path("assets/icon.ico")
    if icon_path.exists():
        print(f"  ✓ Using icon: {icon_path}")
        return str(icon_path)
    else:
        print("  ⚠ No icon found, using default")
        return None


def build_onefile():
    """Build single-file executable."""
    print("\n🔨 Building single-file executable...")
    
    icon_arg = create_icon()
    
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",  # No console window
        "--name=HearthstoneDeckHelper",
        "--add-data=data;data",  # Include data directory
        "--add-data=config.py;.",
        "--hidden-import=PyQt6",
        "--hidden-import=cv2",
        "--hidden-import=pytesseract",
        "--hidden-import=keyboard",
        "--collect-all=PyQt6",
    ]
    
    if icon_arg:
        cmd.append(f"--icon={icon_arg}")
    
    cmd.append("main.py")
    
    print(f"  Command: {' '.join(cmd)}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("  ✓ Build successful!")
        return True
    else:
        print("  ❌ Build failed!")
        print(result.stderr)
        return False


def build_onedir():
    """Build directory-based executable (faster startup)."""
    print("\n🔨 Building directory executable...")
    
    icon_arg = create_icon()
    
    cmd = [
        "pyinstaller",
        "--onedir",
        "--windowed",
        "--name=HearthstoneDeckHelper",
        "--add-data=data;data",
        "--add-data=config.py;.",
        "--hidden-import=PyQt6",
        "--hidden-import=cv2",
        "--hidden-import=pytesseract",
        "--hidden-import=keyboard",
        "--collect-all=PyQt6",
    ]
    
    if icon_arg:
        cmd.append(f"--icon={icon_arg}")
    
    cmd.append("main.py")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("  ✓ Build successful!")
        return True
    else:
        print("  ❌ Build failed!")
        print(result.stderr)
        return False


def create_installer():
    """Create Windows installer using NSIS (if available)."""
    print("\n📦 Creating installer...")
    
    # Check if NSIS is available
    nsis_path = shutil.which("makensis")
    if not nsis_path:
        print("  ⚠ NSIS not found, skipping installer creation")
        print("  Install from: https://nsis.sourceforge.io/")
        return False
    
    # Create NSIS script
    nsi_content = """
    !define APP_NAME "Hearthstone Deck Helper"
    !define COMP_NAME "Your Name"
    !define VERSION "1.0.0"
    !define INSTALLER_NAME "HearthstoneDeckHelper-Setup.exe"
    
    OutFile "${INSTALLER_NAME}"
    InstallDir "$PROGRAMFILES\\${APP_NAME}"
    
    Page directory
    Page instfiles
    
    Section "Install"
        SetOutPath "$INSTDIR"
        File /r "dist\\HearthstoneDeckHelper\\*.*"
        CreateShortcut "$DESKTOP\\${APP_NAME}.lnk" "$INSTDIR\\HearthstoneDeckHelper.exe"
        WriteUninstaller "$INSTDIR\\Uninstall.exe"
    SectionEnd
    
    Section "Uninstall"
        Delete "$DESKTOP\\${APP_NAME}.lnk"
        RMDir /r "$INSTDIR"
    SectionEnd
    """
    
    nsi_file = Path("installer.nsi")
    nsi_file.write_text(nsi_content)
    
    result = subprocess.run(["makensis", str(nsi_file)], capture_output=True)
    
    if result.returncode == 0:
        print("  ✓ Installer created!")
        return True
    else:
        print("  ❌ Installer creation failed")
        return False


def show_results():
    """Display build results and file sizes."""
    print("\n" + "="*60)
    print("📊 BUILD RESULTS")
    print("="*60)
    
    dist_path = Path("dist")
    if not dist_path.exists():
        print("❌ No build output found")
        return
    
    for item in dist_path.iterdir():
        if item.is_file():
            size_mb = item.stat().st_size / (1024 * 1024)
            print(f"  📄 {item.name}: {size_mb:.2f} MB")
        elif item.is_dir():
            total_size = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
            size_mb = total_size / (1024 * 1024)
            print(f"  📁 {item.name}/: {size_mb:.2f} MB")
    
    print("\n✅ Executables ready to distribute!")
    print(f"   Location: {dist_path.absolute()}")


def create_readme_for_dist():
    """Create a README for the distribution package."""
    readme_content = """# Hearthstone Deck Helper - Portable Version

## Quick Start

1. Extract this folder to any location on your PC
2. Double-click `HearthstoneDeckHelper.exe` to launch
3. On first run, the application will:
   - Create a database
   - Download card images (~500MB)
   - This may take 5-10 minutes

## Requirements

- Windows 10 or 11
- Tesseract OCR (for collection scanning)
  Download: https://github.com/UB-Mannheim/tesseract/wiki

## Hotkeys

- Ctrl+Shift+H - Toggle overlay visibility
- Ctrl+Shift+R - Refresh recommendations
- Ctrl+Shift+Q - Quit application

## Troubleshooting

### Overlay not appearing
- Run as Administrator
- Ensure Hearthstone is in borderless windowed mode

### Antivirus warnings
- This is a false positive (common with PyInstaller)
- Add exception in your antivirus software

### Application won't start
- Check logs in: logs/hearthstone_deck_helper.log
- Ensure all Visual C++ redistributables are installed

## Support

Report issues at: https://github.com/yourusername/hearthstone-deck-helper/issues

---

**Made with ❤️ for the Hearthstone community**
"""
    
    dist_readme = Path("dist/README.txt")
    dist_readme.write_text(readme_content)
    print("  ✓ Created README.txt for distribution")


def main():
    """Main build process."""
    print("=" * 60)
    print("🎮 HEARTHSTONE DECK HELPER - BUILD SCRIPT")
    print("=" * 60)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Clean old builds
    clean_build_dirs()
    
    # Choose build type
    print("\n📋 Build Options:")
    print("  1. Single-file executable (slower startup, easier distribution)")
    print("  2. Directory-based (faster startup, larger size)")
    print("  3. Both")
    
    choice = input("\nChoose option (1/2/3) [default: 1]: ").strip() or "1"
    
    success = False
    
    if choice in ["1", "3"]:
        success = build_onefile()
    
    if choice in ["2", "3"]:
        success = build_onedir()
    
    if not success:
        print("\n❌ Build failed!")
        sys.exit(1)
    
    # Create distribution README
    create_readme_for_dist()
    
    # Optional: Create installer
    create_installer()
    
    # Show results
    show_results()
    
    print("\n" + "="*60)
    print("✅ BUILD COMPLETE!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Test the executable: dist/HearthstoneDeckHelper.exe")
    print("  2. Verify all features work")
    print("  3. Create release package (zip dist/ folder)")
    print("  4. Upload to GitHub releases")


if __name__ == "__main__":
    main()
