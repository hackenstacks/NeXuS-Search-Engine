#!/bin/sh
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ⚡ NeXuS-Search-Engine — One-line Installer
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#
# PHILOSOPHY: Sane • Simple • Secure • Stealthy • Beautiful
# LICENSE: AGPL v3 — Source code required, improvements shared
# AUTHOR: hackenstacks (hackenstacks@gmail.com)
# MARK: NeXuS Ecosystem — Together everyone achieves MORE
#
# From 0 to hero in one command:
#   sh -c "$(curl -fsSL https://raw.githubusercontent.com/hackenstacks/NeXuS-Search-Engine/main/install.sh)"
#
# Local build (generate your own binary):
#   See: BUILD.md in repository
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

set -e

REPO_URL="https://github.com/hackenstacks/NeXuS-Search-Engine.git"
INSTALL_DIR="$HOME/.local/share/nexus-search"
BIN_DIR="$HOME/.local/bin"

echo "⚡ NeXuS-Search-Engine Installer"
echo "═══════════════════════════════════════════════════════════════"

# 1. Check Python
echo "✓ Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Installing..."
    if command -v apk &> /dev/null; then
        sudo apk add python3 py3-pip
    elif command -v apt &> /dev/null; then
        sudo apt install -y python3 python3-pip
    elif command -v dnf &> /dev/null; then
        sudo dnf install -y python3 python3-pip
    elif command -v brew &> /dev/null; then
        brew install python3
    else
        echo "❌ Could not auto-install Python. Install manually: https://python.org"
        exit 1
    fi
fi
PYTHON_VERSION=$(python3 --version)
echo "  $PYTHON_VERSION"

# 2. Check ripgrep
echo "✓ Checking ripgrep..."
if ! command -v rg &> /dev/null; then
    echo "  Installing ripgrep..."
    if command -v apk &> /dev/null; then
        sudo apk add ripgrep
    elif command -v apt &> /dev/null; then
        sudo apt install -y ripgrep
    elif command -v dnf &> /dev/null; then
        sudo dnf install -y ripgrep
    elif command -v brew &> /dev/null; then
        brew install ripgrep
    else
        echo "❌ Could not auto-install ripgrep. Install manually: https://github.com/BurntSushi/ripgrep"
        exit 1
    fi
fi
echo "  ripgrep installed"

# 3. Install Python dependencies
echo "✓ Installing Python dependencies..."
python3 -m pip install --user --quiet flask flask-cors 2>/dev/null || pip3 install --user --quiet flask flask-cors

# 4. Clone repository
echo "✓ Setting up NeXuS-Search..."
mkdir -p "$INSTALL_DIR"
if [ -d "$INSTALL_DIR/.git" ]; then
    cd "$INSTALL_DIR"
    git pull origin main --quiet
else
    git clone "$REPO_URL" "$INSTALL_DIR" --quiet
    cd "$INSTALL_DIR"
fi

# 5. Make CLI executable
chmod +x cli/nxs-search-cli
chmod +x nexus-search-setup.sh

# 6. Create symlinks for easy access
mkdir -p "$BIN_DIR"
ln -sf "$INSTALL_DIR/cli/nxs-search-cli" "$BIN_DIR/nxs-search-cli" 2>/dev/null || true
ln -sf "$INSTALL_DIR/backend/app.py" "$BIN_DIR/nxs-search-web-server" 2>/dev/null || true

# 7. Run setup verification
echo "✓ Verifying installation..."
"$INSTALL_DIR/nexus-search-setup.sh" 2>/dev/null || true

# 8. Success
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "✅ NeXuS-Search-Engine installed!"
echo ""
echo "🚀 Quick Start:"
echo "  nxs-search-cli        # Start CLI search"
echo "  nxs-search-web        # Start web server (http://127.0.0.1:5000)"
echo ""
echo "📚 Documentation:"
echo "  $INSTALL_DIR/README.md"
echo ""
echo "🔐 Philosophy: Sane • Simple • Secure • Stealthy • Beautiful"
echo "═══════════════════════════════════════════════════════════════"
