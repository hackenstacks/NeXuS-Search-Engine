#!/usr/bin/env python3
"""
🚀 NeXuS CLI ARSENAL WEB INTERFACE
Auto-scanning application launcher with working buttons
Sane • Simple • Secure NeXuS - Because everyone together achieves MORE!
"""

import os
import subprocess
import json
import time
import asyncio
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nexus-app-inventory")

app = FastAPI(title="NeXuS CLI Arsenal", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global cache for scanned apps
app_cache = {
    "apps": {},
    "last_scan": 0,
    "scan_in_progress": False
}

# Storage files
CONFIG_DIR = Path(os.path.expanduser("~/.config/nexus"))
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
NOTES_FILE = CONFIG_DIR / "app_notes.json"
CUSTOM_APPS_FILE = CONFIG_DIR / "custom_apps.json"
DATABASE_FILE = CONFIG_DIR / "app_inventory.db"


# ============================================================================
# DATABASE FUNCTIONS
# ============================================================================

def init_database():
    """Initialize SQLite database for app inventory"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apps (
            name TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            executable INTEGER DEFAULT 1,
            version TEXT,
            description TEXT,
            man_page INTEGER DEFAULT 0,
            help_available INTEGER DEFAULT 0,
            tldr_available INTEGER DEFAULT 0,
            webpage TEXT,
            size TEXT,
            icon TEXT,
            desktop_name TEXT,
            desktop_file TEXT,
            terminal INTEGER DEFAULT 0,
            from_desktop INTEGER DEFAULT 0,
            from_man INTEGER DEFAULT 0,
            custom INTEGER DEFAULT 0,
            last_scanned REAL,
            created_at REAL DEFAULT (strftime('%s', 'now'))
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scan_meta (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')

    conn.commit()
    conn.close()
    logger.info(f"Database initialized: {DATABASE_FILE}")


def db_save_app(app_name: str, category: str, app_info: Dict):
    """Save or update a single app in the database"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    cursor.execute('''
        INSERT OR REPLACE INTO apps
        (name, category, executable, version, description, man_page, help_available,
         tldr_available, webpage, size, icon, desktop_name, desktop_file, terminal,
         from_desktop, from_man, custom, last_scanned)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        app_name,
        category,
        1 if app_info.get('executable', True) else 0,
        app_info.get('version'),
        app_info.get('description'),
        1 if app_info.get('man_page') else 0,
        1 if app_info.get('help_available') else 0,
        1 if app_info.get('tldr_available') else 0,
        app_info.get('webpage'),
        app_info.get('size'),
        app_info.get('icon'),
        app_info.get('desktop_name'),
        app_info.get('desktop_file'),
        1 if app_info.get('terminal') else 0,
        1 if app_info.get('from_desktop') else 0,
        1 if app_info.get('from_man') else 0,
        1 if app_info.get('custom') else 0,
        time.time()
    ))

    conn.commit()
    conn.close()


def db_save_apps_batch(apps_dict: Dict[str, Dict]):
    """Save multiple apps to database efficiently"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    now = time.time()
    batch = []

    for category, apps in apps_dict.items():
        for app_name, app_info in apps.items():
            batch.append((
                app_name,
                category,
                1 if app_info.get('executable', True) else 0,
                app_info.get('version'),
                app_info.get('description'),
                1 if app_info.get('man_page') else 0,
                1 if app_info.get('help_available') else 0,
                1 if app_info.get('tldr_available') else 0,
                app_info.get('webpage'),
                app_info.get('size'),
                app_info.get('icon'),
                app_info.get('desktop_name'),
                app_info.get('desktop_file'),
                1 if app_info.get('terminal') else 0,
                1 if app_info.get('from_desktop') else 0,
                1 if app_info.get('from_man') else 0,
                1 if app_info.get('custom') else 0,
                now
            ))

    cursor.executemany('''
        INSERT OR REPLACE INTO apps
        (name, category, executable, version, description, man_page, help_available,
         tldr_available, webpage, size, icon, desktop_name, desktop_file, terminal,
         from_desktop, from_man, custom, last_scanned)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', batch)

    # Update last scan time
    cursor.execute('''
        INSERT OR REPLACE INTO scan_meta (key, value) VALUES ('last_full_scan', ?)
    ''', (str(now),))

    conn.commit()
    conn.close()
    logger.info(f"Saved {len(batch)} apps to database")


def db_load_apps() -> Dict[str, Dict]:
    """Load all apps from database"""
    if not DATABASE_FILE.exists():
        return {}

    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        cursor.execute('SELECT * FROM apps ORDER BY category, name')
        rows = cursor.fetchall()
    except sqlite3.OperationalError:
        conn.close()
        return {}

    results = {}
    for row in rows:
        category = row['category']
        if category not in results:
            results[category] = {}

        results[category][row['name']] = {
            'executable': bool(row['executable']),
            'version': row['version'],
            'description': row['description'],
            'man_page': bool(row['man_page']),
            'help_available': bool(row['help_available']),
            'tldr_available': bool(row['tldr_available']),
            'webpage': row['webpage'],
            'size': row['size'],
            'icon': row['icon'],
            'desktop_name': row['desktop_name'],
            'desktop_file': row['desktop_file'],
            'terminal': bool(row['terminal']),
            'from_desktop': bool(row['from_desktop']),
            'from_man': bool(row['from_man']),
            'custom': bool(row['custom'])
        }

    conn.close()
    logger.info(f"Loaded {sum(len(apps) for apps in results.values())} apps from database")
    return results


def db_get_last_scan() -> float:
    """Get timestamp of last full scan"""
    if not DATABASE_FILE.exists():
        return 0

    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT value FROM scan_meta WHERE key = 'last_full_scan'")
        row = cursor.fetchone()
        conn.close()
        return float(row[0]) if row else 0
    except:
        conn.close()
        return 0


def db_delete_app(app_name: str):
    """Delete an app from the database"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM apps WHERE name = ?', (app_name,))
    conn.commit()
    conn.close()


def db_get_app_count() -> int:
    """Get total number of apps in database"""
    if not DATABASE_FILE.exists():
        return 0

    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    try:
        cursor.execute('SELECT COUNT(*) FROM apps')
        count = cursor.fetchone()[0]
        conn.close()
        return count
    except:
        conn.close()
        return 0


# Initialize database on module load
init_database()

# .desktop file locations
DESKTOP_PATHS = [
    Path("/usr/share/applications"),
    Path("/usr/local/share/applications"),
    Path(os.path.expanduser("~/.local/share/applications")),
    Path("/var/lib/flatpak/exports/share/applications"),
    Path(os.path.expanduser("~/.local/share/flatpak/exports/share/applications")),
]

def load_notes() -> Dict[str, str]:
    """Load app notes from file"""
    if NOTES_FILE.exists():
        try:
            with open(NOTES_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_notes(notes: Dict[str, str]):
    """Save app notes to file"""
    with open(NOTES_FILE, 'w') as f:
        json.dump(notes, f, indent=2)

def load_custom_apps() -> Dict[str, Dict]:
    """Load custom apps from file"""
    if CUSTOM_APPS_FILE.exists():
        try:
            with open(CUSTOM_APPS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_custom_apps(apps: Dict[str, Dict]):
    """Save custom apps to file"""
    with open(CUSTOM_APPS_FILE, 'w') as f:
        json.dump(apps, f, indent=2)

def parse_desktop_file(filepath: Path) -> Optional[Dict[str, Any]]:
    """Parse a .desktop file and extract relevant info"""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        # Check if it's an application
        if '[Desktop Entry]' not in content:
            return None

        info = {
            'name': None,
            'exec': None,
            'comment': None,
            'icon': None,
            'categories': [],
            'terminal': False,
            'no_display': False,
            'desktop_file': str(filepath)
        }

        in_desktop_entry = False
        for line in content.split('\n'):
            line = line.strip()
            if line == '[Desktop Entry]':
                in_desktop_entry = True
                continue
            elif line.startswith('[') and line.endswith(']'):
                in_desktop_entry = False
                continue

            if not in_desktop_entry or '=' not in line:
                continue

            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip()

            if key == 'Name' and not info['name']:
                info['name'] = value
            elif key == 'Exec':
                # Clean exec command (remove %f, %u, etc.)
                exec_cmd = value.split()[0] if value else None
                info['exec'] = exec_cmd
            elif key == 'Comment' and not info['comment']:
                info['comment'] = value
            elif key == 'Icon':
                info['icon'] = value
            elif key == 'Categories':
                info['categories'] = [c.strip() for c in value.split(';') if c.strip()]
            elif key == 'Terminal':
                info['terminal'] = value.lower() == 'true'
            elif key == 'NoDisplay':
                info['no_display'] = value.lower() == 'true'
            elif key == 'Type':
                if value != 'Application':
                    return None

        # Skip if NoDisplay or no exec
        if info['no_display'] or not info['exec']:
            return None

        return info
    except Exception as e:
        logger.debug(f"Error parsing {filepath}: {e}")
        return None

def scan_desktop_files() -> Dict[str, Dict]:
    """Scan all .desktop files and return app info"""
    desktop_apps = {}

    for desktop_path in DESKTOP_PATHS:
        if not desktop_path.exists():
            continue

        for desktop_file in desktop_path.glob("*.desktop"):
            info = parse_desktop_file(desktop_file)
            if info and info['name'] and info['exec']:
                app_key = info['exec']
                # Categorize based on .desktop categories
                category = categorize_desktop_app(info['categories'])

                if category not in desktop_apps:
                    desktop_apps[category] = {}

                desktop_apps[category][app_key] = {
                    'executable': check_command_exists(info['exec']),
                    'version': None,  # Don't auto-fetch for performance
                    'description': info['comment'],
                    'desktop_name': info['name'],
                    'icon': info['icon'],
                    'terminal': info['terminal'],
                    'desktop_file': info['desktop_file'],
                    'help_available': False,
                    'man_page': False,
                    'tldr_available': False,
                    'from_desktop': True
                }

    return desktop_apps

def scan_man_pages() -> Dict[str, Dict]:
    """Scan for all available man pages and add discovered commands"""
    man_apps = {}

    # Get list of all man pages
    result = run_command("man -k . 2>/dev/null | head -500", timeout=30)
    if not result["success"]:
        return man_apps

    for line in result["stdout"].split('\n'):
        if not line.strip():
            continue

        # Parse: "command (section) - description"
        parts = line.split(' - ', 1)
        if len(parts) != 2:
            continue

        cmd_part = parts[0].strip()
        description = parts[1].strip()[:150]

        # Extract command name (before section number)
        if '(' in cmd_part:
            cmd_name = cmd_part.split('(')[0].strip()
            # Get section from parentheses
            section = cmd_part.split('(')[1].rstrip(')') if '(' in cmd_part else '1'
        else:
            cmd_name = cmd_part.split()[0] if cmd_part else ''
            section = '1'

        # Skip if no valid command name or if it's too long (likely documentation)
        if not cmd_name or len(cmd_name) > 30 or ' ' in cmd_name:
            continue

        # Skip section 2-9 (system calls, library functions, etc) unless section 1 (commands)
        if section not in ['1', '6', '8']:  # 1=commands, 6=games, 8=admin commands
            continue

        # Check if command exists
        if not check_command_exists(cmd_name):
            continue

        category = categorize_app(cmd_name)
        if category not in man_apps:
            man_apps[category] = {}

        # Don't overwrite existing entries
        if cmd_name not in man_apps.get(category, {}):
            man_apps[category][cmd_name] = {
                'executable': True,
                'version': None,
                'description': description,
                'man_page': True,
                'help_available': True,  # Assume help available for man page commands
                'tldr_available': False,
                'from_desktop': False,
                'custom': False,
                'from_man': True
            }

    return man_apps


def categorize_desktop_app(categories: List[str]) -> str:
    """Map .desktop categories to our categories"""
    cat_lower = [c.lower() for c in categories]

    if any(x in cat_lower for x in ['game', 'games', 'amusement']):
        return '🎮 GAMES'
    elif any(x in cat_lower for x in ['development', 'ide', 'programming']):
        return '🛠️ DEVELOPMENT'
    elif any(x in cat_lower for x in ['graphics', 'photography', 'imaging']):
        return '🎨 GRAPHICS'
    elif any(x in cat_lower for x in ['audio', 'video', 'multimedia', 'music', 'player']):
        return '🎵 MEDIA & AUDIO'
    elif any(x in cat_lower for x in ['network', 'webbrowser', 'email', 'chat']):
        return '🌐 NETWORK & WEB'
    elif any(x in cat_lower for x in ['office', 'wordprocessor', 'spreadsheet']):
        return '📄 OFFICE'
    elif any(x in cat_lower for x in ['system', 'settings', 'monitor']):
        return '📊 SYSTEM INFO'
    elif any(x in cat_lower for x in ['utility', 'accessories', 'tools']):
        return '🔧 OTHER TOOLS'
    elif any(x in cat_lower for x in ['texteditor', 'editor']):
        return '📝 TEXT & EDITORS'
    elif any(x in cat_lower for x in ['security', 'encryption']):
        return '🔐 SECURITY & CRYPTO'
    elif any(x in cat_lower for x in ['terminalemulator', 'shell']):
        return '🎮 TERMINAL & SHELL'
    elif any(x in cat_lower for x in ['filemanager', 'filesystem']):
        return '🗂️ FILE MANAGEMENT'
    else:
        return '🖥️ DESKTOP APPS'

app_notes = load_notes()
custom_apps = load_custom_apps()

# App categories for smart categorization
CATEGORIES = {
    '🔥 POWER TOOLS': [
        'fzf', 'rg', 'ripgrep', 'fd', 'bat', 'delta', 'zoxide', 'exa', 'lsd', 'eza',
        'htop', 'btop', 'glances', 'tree', 'jq', 'yq', 'fx', 'procs', 'dust', 'duf'
    ],
    '🛠️ DEVELOPMENT': [
        'git', 'python', 'python3', 'node', 'npm', 'yarn', 'pnpm', 'cargo', 'rustc', 'go',
        'gcc', 'g++', 'clang', 'make', 'cmake', 'docker', 'podman', 'nix', 'nix-env',
        'lua', 'perl', 'ruby', 'php', 'java', 'javac'
    ],
    '📝 TEXT & EDITORS': [
        'vim', 'nvim', 'nano', 'emacs', 'code', 'gedit', 'micro', 'helix', 'kate',
        'sed', 'awk', 'grep', 'sort', 'uniq', 'cut', 'tr', 'wc'
    ],
    '🌐 NETWORK & WEB': [
        'curl', 'wget', 'ssh', 'scp', 'rsync', 'netcat', 'nc', 'ncat', 'nmap',
        'ping', 'dig', 'host', 'ip', 'ss', 'netstat', 'iptables', 'nft',
        'tor', 'torsocks', 'proxychains', 'socat', 'tcpdump', 'traceroute'
    ],
    '🎵 MEDIA & AUDIO': [
        'ffmpeg', 'ffprobe', 'mpv', 'vlc', 'sox', 'alsamixer', 'pulseaudio', 'pactl',
        'pipewire', 'pw-cli', 'ytfzf', 'youtube-dl', 'yt-dlp', 'feh', 'sxiv',
        'imagemagick', 'convert', 'identify'
    ],
    '🗂️ FILE MANAGEMENT': [
        'ls', 'cp', 'mv', 'rm', 'mkdir', 'rmdir', 'find', 'locate', 'mlocate',
        'du', 'df', 'mount', 'umount', 'tar', 'zip', 'unzip', 'gzip', 'gunzip',
        '7z', 'p7zip', 'xz', 'zstd', 'bzip2', 'mc', 'ranger', 'lf', 'nnn', 'vifm'
    ],
    '🔐 SECURITY & CRYPTO': [
        'gpg', 'gpg2', 'ssh-keygen', 'openssl', 'age', 'pass', 'keepassxc', 'keepassxc-cli',
        'sudo', 'doas', 'su', 'chmod', 'chown', 'passwd', 'hashcat', 'john'
    ],
    '📊 SYSTEM INFO': [
        'ps', 'top', 'kill', 'killall', 'pkill', 'lsof', 'strace', 'ltrace', 'ldd',
        'uname', 'whoami', 'id', 'uptime', 'free', 'lscpu', 'lsblk', 'lspci', 'lsusb',
        'neofetch', 'fastfetch', 'screenfetch', 'inxi'
    ],
    '🎮 TERMINAL & SHELL': [
        'tmux', 'screen', 'zsh', 'bash', 'fish', 'elvish', 'nushell', 'xonsh',
        'starship', 'kitty', 'alacritty', 'foot', 'wezterm', 'st'
    ],
    '📚 DOCUMENTATION': [
        'man', 'info', 'help', 'tldr', 'cheat', 'howdoi', 'eg',
        'pandoc', 'markdown', 'mdcat', 'glow', 'bat'
    ],
    '🤖 AI & AUTOMATION': [
        'aichat', 'ollama', 'python3', 'ansible', 'ansible-playbook', 'cron', 'crontab', 'at',
        'nb', 'wiki-tui', 'claude'
    ],
    '🌊 CONTAINERS & VMs': [
        'docker', 'podman', 'buildah', 'skopeo', 'kubectl', 'k9s',
        'qemu', 'qemu-system-x86_64', 'virsh', 'virt-manager', 'vagrant'
    ],
    '🎮 GAMES': [
        'cataclysm-tiles', 'cataclysm', 'cdda', 'nethack', 'angband', 'crawl',
        'stone-soup', 'brogue', 'tome', 'adom', 'dwarf-fortress', 'df',
        'openttd', 'wesnoth', 'freeciv', 'minetest', 'luanti',
        'supertux', 'supertuxkart', 'xonotic', 'sauerbraten', 'hedgewars',
        'dopewars', 'moon-buggy', 'bastet', 'ninvaders', 'nsnake',
        'greed', 'nudoku', 'tty-solitaire', 'vitetris', '2048',
        'sl', 'cmatrix', 'asciiquarium', 'pipes.sh', 'cbonsai',
        'aafire', 'bb', 'cacafire', 'libcaca-apps'
    ]
}

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def run_command(cmd: str, timeout: int = 5) -> Dict[str, Any]:
    """Execute shell command and return result"""
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "stdout": "", "stderr": "Timeout", "returncode": -1}
    except Exception as e:
        return {"success": False, "stdout": "", "stderr": str(e), "returncode": -1}


def check_command_exists(cmd: str) -> bool:
    """Check if command exists"""
    result = run_command(f"command -v {cmd}")
    return result["success"]


def get_app_version(app_name: str) -> Optional[str]:
    """Get application version"""
    version_cmds = [
        f"{app_name} --version",
        f"{app_name} -V",
        f"{app_name} version",
        f"{app_name} -v"
    ]

    for cmd in version_cmds:
        result = run_command(cmd, timeout=3)
        if result["success"] and result["stdout"]:
            # Clean up version string
            version = result["stdout"].split('\n')[0][:80]
            return version
    return None


def get_app_help(app_name: str) -> Optional[str]:
    """Get application help text"""
    help_cmds = [f"{app_name} --help", f"{app_name} -h", f"{app_name} help"]

    for cmd in help_cmds:
        result = run_command(cmd, timeout=3)
        if result["stdout"] and len(result["stdout"]) > 20:
            return result["stdout"][:500]
    return None


def get_package_name(app_name: str) -> Optional[str]:
    """Get the apk package name for a command"""
    # First try direct match
    result = run_command(f"apk info -e {app_name} 2>/dev/null", timeout=2)
    if result["success"] and result["stdout"]:
        return app_name

    # Try to find package that owns the binary
    which_result = run_command(f"which {app_name} 2>/dev/null", timeout=2)
    if which_result["success"] and which_result["stdout"]:
        binary_path = which_result["stdout"].strip()
        owner_result = run_command(f"apk info --who-owns {binary_path} 2>/dev/null", timeout=2)
        if owner_result["success"] and owner_result["stdout"]:
            # Output: "/usr/bin/rg is owned by ripgrep-14.1.1-r0"
            parts = owner_result["stdout"].split("is owned by")
            if len(parts) > 1:
                pkg_with_version = parts[1].strip()
                # Remove version: ripgrep-14.1.1-r0 -> ripgrep
                # Find last occurrence of pattern like -X.X.X
                import re
                match = re.match(r'^([a-zA-Z0-9_+-]+)-\d', pkg_with_version)
                if match:
                    return match.group(1)
                return pkg_with_version.rsplit('-', 2)[0] if '-' in pkg_with_version else pkg_with_version

    return None


def get_apk_description(app_name: str) -> Optional[str]:
    """Get package description from apk info"""
    pkg_name = get_package_name(app_name) or app_name
    result = run_command(f"apk info -d {pkg_name} 2>/dev/null | head -5", timeout=3)
    if result["success"] and result["stdout"]:
        lines = result["stdout"].strip().split('\n')
        # Parse "package-version description:\nActual description"
        for i, line in enumerate(lines):
            if 'description:' in line.lower():
                # Next line or same line after colon
                if ':' in line:
                    desc_part = line.split(':', 1)[-1].strip()
                    if desc_part:
                        return desc_part
                # Check next line
                if i + 1 < len(lines):
                    return lines[i + 1].strip()
    return None


def get_apk_info(app_name: str) -> Dict[str, Any]:
    """Get full package info from apk"""
    info = {
        "description": None,
        "version": None,
        "webpage": None,
        "size": None
    }

    # Get the actual package name
    pkg_name = get_package_name(app_name) or app_name
    result = run_command(f"apk info {pkg_name} 2>/dev/null | head -15", timeout=3)
    if result["success"] and result["stdout"]:
        lines = result["stdout"].strip().split('\n')
        current_field = None

        for line in lines:
            line_lower = line.lower()
            if 'description:' in line_lower:
                current_field = 'description'
                # Check if value is on same line
                if ':' in line:
                    val = line.split(':', 1)[-1].strip()
                    if val:
                        info['description'] = val
                        current_field = None
            elif 'webpage:' in line_lower:
                current_field = 'webpage'
                if ':' in line:
                    val = line.split(':', 1)[-1].strip()
                    if val:
                        info['webpage'] = val
                        current_field = None
            elif 'installed size:' in line_lower:
                if ':' in line:
                    val = line.split(':', 1)[-1].strip()
                    if val:
                        info['size'] = val
            elif current_field and line.strip() and not any(x in line_lower for x in ['description:', 'webpage:', 'installed size:']):
                # This is a continuation value
                if current_field == 'description' and not info['description']:
                    info['description'] = line.strip()
                elif current_field == 'webpage' and not info['webpage']:
                    info['webpage'] = line.strip()
                current_field = None

    return info


def has_man_page(app_name: str) -> bool:
    """Check if man page exists"""
    result = run_command(f"man -w {app_name} 2>/dev/null")
    return result["success"]


def get_man_description(app_name: str) -> Optional[str]:
    """Extract description from man page NAME section"""
    # Get the NAME section which contains "command - description"
    result = run_command(f"man {app_name} 2>/dev/null | col -bx | head -30", timeout=5)
    if not result["success"] or not result["stdout"]:
        return None

    lines = result["stdout"].split('\n')
    in_name_section = False
    description_lines = []

    for line in lines:
        stripped = line.strip()
        # Check for NAME section header
        if stripped == 'NAME' or stripped == 'Name':
            in_name_section = True
            continue
        # Check for next section (ends NAME section)
        if in_name_section and stripped and stripped.isupper() and len(stripped) < 20:
            break
        # Capture description lines in NAME section
        if in_name_section and stripped:
            description_lines.append(stripped)
            # Usually just need 1-2 lines
            if len(description_lines) >= 2:
                break

    if description_lines:
        full_desc = ' '.join(description_lines)
        # Extract part after " - " if present (standard man format: "cmd - description")
        if ' - ' in full_desc:
            return full_desc.split(' - ', 1)[1].strip()[:150]
        elif ' — ' in full_desc:  # em-dash variant
            return full_desc.split(' — ', 1)[1].strip()[:150]
        return full_desc[:150]

    return None


def has_tldr(app_name: str) -> bool:
    """Check if tldr page exists"""
    result = run_command(f"tldr --list 2>/dev/null | grep -q '^{app_name}$'")
    return result["success"]


def categorize_app(app_name: str) -> str:
    """Determine which category an app belongs to"""
    for category, apps in CATEGORIES.items():
        if app_name in apps:
            return category

    # Smart categorization based on name patterns
    name_lower = app_name.lower()

    if any(x in name_lower for x in ['git', 'svn', 'hg', 'bzr', 'python', 'node', 'npm', 'cargo', 'go']):
        return '🛠️ DEVELOPMENT'
    elif any(x in name_lower for x in ['vim', 'emacs', 'nano', 'edit', 'code']):
        return '📝 TEXT & EDITORS'
    elif any(x in name_lower for x in ['net', 'ssh', 'curl', 'wget', 'http', 'dns', 'tor']):
        return '🌐 NETWORK & WEB'
    elif any(x in name_lower for x in ['audio', 'sound', 'music', 'video', 'ffmpeg', 'mpv']):
        return '🎵 MEDIA & AUDIO'
    elif any(x in name_lower for x in ['crypto', 'ssl', 'gpg', 'key', 'pass', 'secret']):
        return '🔐 SECURITY & CRYPTO'
    elif any(x in name_lower for x in ['sys', 'proc', 'mem', 'cpu', 'info', 'stat']):
        return '📊 SYSTEM INFO'
    elif any(x in name_lower for x in ['file', 'dir', 'ls', 'cp', 'mv', 'tar', 'zip']):
        return '🗂️ FILE MANAGEMENT'
    elif any(x in name_lower for x in ['docker', 'podman', 'container', 'kube', 'vm', 'qemu']):
        return '🌊 CONTAINERS & VMs'
    else:
        return '🔧 OTHER TOOLS'


def scan_applications(include_desktop: bool = True, include_custom: bool = True, include_man: bool = True) -> Dict[str, Dict]:
    """Scan system for applications"""
    results = {}
    search_paths = [
        '/usr/bin', '/usr/local/bin', '/bin', '/sbin', '/usr/sbin',
        os.path.expanduser('~/.local/bin'),
        os.path.expanduser('~/bin'),
        os.path.expanduser('~/.nix-profile/bin'),
        '/nix/var/nix/profiles/default/bin'
    ]

    # Collect all priority apps from categories
    priority_apps = set()
    for apps in CATEGORIES.values():
        priority_apps.update(apps)

    # Also scan for executables in paths
    found_executables = set()
    for path in search_paths:
        if os.path.exists(path):
            try:
                for item in os.listdir(path):
                    item_path = os.path.join(path, item)
                    if os.path.isfile(item_path) and os.access(item_path, os.X_OK):
                        found_executables.add(item)
            except PermissionError:
                continue

    # Focus on priority apps that exist
    apps_to_scan = priority_apps.intersection(found_executables)

    logger.info(f"Scanning {len(apps_to_scan)} CLI applications...")

    for app_name in sorted(apps_to_scan):
        if not check_command_exists(app_name):
            continue

        category = categorize_app(app_name)
        if category not in results:
            results[category] = {}

        # Get apk package info for description
        apk_info = get_apk_info(app_name)

        # Fallback to --help if no apk description
        description = apk_info.get("description")
        help_available = False
        man_exists = has_man_page(app_name)

        if not description:
            help_text = get_app_help(app_name)
            if help_text:
                help_available = True
                # Extract first meaningful line from help
                for line in help_text.split('\n'):
                    line = line.strip()
                    if line and len(line) > 10 and not line.startswith('-'):
                        description = line[:150]
                        break

        # Fallback to man page description if still no description
        if not description and man_exists:
            description = get_man_description(app_name)

        if description and not help_available:
            # Still check if help is available
            help_result = run_command(f"{app_name} --help 2>&1 | head -1", timeout=2)
            help_available = help_result["success"] or "usage" in help_result.get("stdout", "").lower()

        version = get_app_version(app_name)

        results[category][app_name] = {
            "executable": True,
            "version": version,
            "help_available": help_available,
            "description": description,
            "man_page": man_exists,
            "tldr_available": has_tldr(app_name),
            "webpage": apk_info.get("webpage"),
            "size": apk_info.get("size"),
            "from_desktop": False,
            "custom": False
        }

    # Include .desktop files
    if include_desktop:
        logger.info("Scanning .desktop files...")
        desktop_apps = scan_desktop_files()
        for category, apps in desktop_apps.items():
            if category not in results:
                results[category] = {}
            for app_name, app_info in apps.items():
                # Don't overwrite CLI apps
                if app_name not in results.get(category, {}):
                    results[category][app_name] = app_info

    # Include apps discovered from man pages
    if include_man:
        logger.info("Scanning man pages for additional commands...")
        man_apps = scan_man_pages()
        for category, apps in man_apps.items():
            if category not in results:
                results[category] = {}
            for app_name, app_info in apps.items():
                # Don't overwrite existing entries
                existing = False
                for cat in results.values():
                    if app_name in cat:
                        existing = True
                        break
                if not existing:
                    results[category][app_name] = app_info

    # Include custom apps
    if include_custom:
        global custom_apps
        custom_apps = load_custom_apps()
        for app_name, app_info in custom_apps.items():
            category = app_info.get('category', '⭐ CUSTOM APPS')
            if category not in results:
                results[category] = {}
            results[category][app_name] = {
                **app_info,
                'custom': True
            }

    return results


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def serve_main_page():
    """Serve the main inventory page"""
    return get_html_template()


@app.get("/api/apps")
async def get_apps(refresh: bool = False):
    """Get all applications - loads from database for instant results"""
    global app_cache

    # If refresh requested, do a full scan
    if refresh:
        if not app_cache["scan_in_progress"]:
            app_cache["scan_in_progress"] = True
            try:
                app_cache["apps"] = scan_applications()
                db_save_apps_batch(app_cache["apps"])
                app_cache["last_scan"] = time.time()
            finally:
                app_cache["scan_in_progress"] = False
        return app_cache["apps"]

    # Try to load from memory cache first
    if app_cache["apps"]:
        return app_cache["apps"]

    # Try to load from database (instant!)
    db_apps = db_load_apps()
    if db_apps:
        app_cache["apps"] = db_apps
        app_cache["last_scan"] = db_get_last_scan()
        logger.info("Loaded apps from database cache")
        return app_cache["apps"]

    # No cache, no database - do initial scan
    if not app_cache["scan_in_progress"]:
        app_cache["scan_in_progress"] = True
        try:
            app_cache["apps"] = scan_applications()
            db_save_apps_batch(app_cache["apps"])
            app_cache["last_scan"] = time.time()
        finally:
            app_cache["scan_in_progress"] = False

    return app_cache["apps"]


@app.get("/api/scan")
async def trigger_scan():
    """Trigger a fresh scan and save to database"""
    global app_cache

    if app_cache["scan_in_progress"]:
        return {"status": "scan_in_progress"}

    app_cache["scan_in_progress"] = True
    try:
        app_cache["apps"] = scan_applications()
        db_save_apps_batch(app_cache["apps"])
        app_cache["last_scan"] = time.time()
        return {
            "status": "completed",
            "total_apps": sum(len(apps) for apps in app_cache["apps"].values()),
            "categories": len(app_cache["apps"]),
            "saved_to_database": True
        }
    finally:
        app_cache["scan_in_progress"] = False


@app.get("/api/db/stats")
async def get_db_stats():
    """Get database statistics"""
    return {
        "database_file": str(DATABASE_FILE),
        "app_count": db_get_app_count(),
        "last_scan": db_get_last_scan(),
        "last_scan_age_hours": round((time.time() - db_get_last_scan()) / 3600, 1) if db_get_last_scan() else None
    }


@app.get("/api/test/{app_name}")
async def test_app(app_name: str):
    """Test an application"""
    if not check_command_exists(app_name):
        raise HTTPException(status_code=404, detail=f"App {app_name} not found")

    version = get_app_version(app_name)
    return {
        "app": app_name,
        "exists": True,
        "version": version
    }


@app.get("/api/launch/{app_name}")
async def launch_app(app_name: str, terminal: str = "tmux"):
    """Launch an application"""
    if not check_command_exists(app_name):
        raise HTTPException(status_code=404, detail=f"App {app_name} not found")

    # Launch based on terminal type
    if terminal == "tmux":
        # Check if tmux is running
        if check_command_exists("tmux"):
            result = run_command(f"tmux list-sessions 2>/dev/null")
            if result["success"]:
                # Send to new tmux window
                run_command(f"tmux new-window -n '{app_name}' '{app_name}'")
                return {"status": "launched", "method": "tmux_window", "app": app_name}

    # Fallback: just run it
    subprocess.Popen([app_name], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"status": "launched", "method": "background", "app": app_name}


@app.get("/api/help/{app_name}")
async def get_help(app_name: str):
    """Get help for an application"""
    if not check_command_exists(app_name):
        raise HTTPException(status_code=404, detail=f"App {app_name} not found")

    help_text = get_app_help(app_name)
    if help_text:
        return {"app": app_name, "help": help_text}

    raise HTTPException(status_code=404, detail="No help available")


@app.get("/api/man/{app_name}")
async def get_man(app_name: str, format: str = "html"):
    """Get man page for an application"""
    if not has_man_page(app_name):
        raise HTTPException(status_code=404, detail=f"No man page for {app_name}")

    if format == "html":
        # Beautiful HTML output using mandoc
        result = run_command(f"man -Thtml {app_name} 2>/dev/null", timeout=15)
        if result["success"] and result["stdout"]:
            # Extract just the body content and add our styling
            html = result["stdout"]
            return {"app": app_name, "man": html, "format": "html"}

    # Fallback to plain text
    result = run_command(f"man {app_name} 2>/dev/null | col -bx", timeout=10)
    if result["success"]:
        return {"app": app_name, "man": result["stdout"], "format": "text"}

    raise HTTPException(status_code=500, detail="Could not read man page")


@app.get("/api/tldr/{app_name}")
async def get_tldr(app_name: str):
    """Get tldr page for an application"""
    result = run_command(f"tldr {app_name} 2>/dev/null", timeout=10)
    if result["success"] and result["stdout"]:
        return {"app": app_name, "tldr": result["stdout"]}

    raise HTTPException(status_code=404, detail=f"No tldr page for {app_name}")


@app.get("/api/search")
async def search_apps_endpoint(q: str = Query(..., min_length=1)):
    """Search applications"""
    results = []
    query_lower = q.lower()

    for category, apps in app_cache.get("apps", {}).items():
        for app_name, app_info in apps.items():
            if (query_lower in app_name.lower() or
                (app_info.get('description') and query_lower in app_info['description'].lower())):
                results.append({
                    "category": category,
                    "name": app_name,
                    "info": app_info
                })

    return results


@app.get("/api/notes")
async def get_all_notes():
    """Get all app notes"""
    global app_notes
    app_notes = load_notes()
    return app_notes


@app.get("/api/notes/{app_name}")
async def get_note(app_name: str):
    """Get note for an application"""
    global app_notes
    app_notes = load_notes()
    return {"app": app_name, "note": app_notes.get(app_name, "")}


@app.post("/api/notes/{app_name}")
async def save_note(app_name: str, note: str = Query("")):
    """Save note for an application"""
    global app_notes
    app_notes = load_notes()
    if note.strip():
        app_notes[app_name] = note
    elif app_name in app_notes:
        del app_notes[app_name]
    save_notes(app_notes)
    return {"status": "saved", "app": app_name}


# ============================================================================
# CUSTOM APPS API
# ============================================================================

@app.get("/api/custom")
async def get_custom_apps():
    """Get all custom apps"""
    global custom_apps
    custom_apps = load_custom_apps()
    return custom_apps


@app.post("/api/custom")
async def add_custom_app(
    name: str = Query(..., description="App name/command"),
    description: str = Query("", description="App description"),
    category: str = Query("⭐ CUSTOM APPS", description="Category")
):
    """Add a custom application - instant update without full rescan"""
    global custom_apps, app_cache
    custom_apps = load_custom_apps()

    app_info = {
        "executable": check_command_exists(name),
        "description": description or f"Custom app: {name}",
        "category": category,
        "custom": True,
        "help_available": False,
        "man_page": has_man_page(name),
        "tldr_available": False,
        "version": get_app_version(name)
    }

    custom_apps[name] = app_info
    save_custom_apps(custom_apps)

    # Update memory cache directly (no full rescan!)
    if category not in app_cache["apps"]:
        app_cache["apps"][category] = {}
    app_cache["apps"][category][name] = app_info

    # Save to database
    db_save_app(name, category, app_info)

    return {"status": "added", "app": name}


@app.delete("/api/custom/{app_name}")
async def delete_custom_app(app_name: str):
    """Delete a custom application - instant update without full rescan"""
    global custom_apps, app_cache
    custom_apps = load_custom_apps()

    if app_name in custom_apps:
        category = custom_apps[app_name].get('category', '⭐ CUSTOM APPS')
        del custom_apps[app_name]
        save_custom_apps(custom_apps)

        # Update memory cache directly (no full rescan!)
        for cat, apps in app_cache["apps"].items():
            if app_name in apps:
                del apps[app_name]
                break

        # Delete from database
        db_delete_app(app_name)

        return {"status": "deleted", "app": app_name}

    raise HTTPException(status_code=404, detail=f"Custom app {app_name} not found")


# ============================================================================
# EXPORT API
# ============================================================================

@app.get("/api/export")
async def export_apps(format: str = Query("txt", description="Export format: txt, json, md")):
    """Export application list"""
    global app_cache

    if not app_cache["apps"]:
        app_cache["apps"] = scan_applications()
        app_cache["last_scan"] = time.time()

    apps = app_cache["apps"]
    notes = load_notes()

    if format == "json":
        return JSONResponse(content={
            "apps": apps,
            "notes": notes,
            "exported_at": time.strftime("%Y-%m-%d %H:%M:%S")
        })

    elif format == "md":
        lines = [
            "# 🚀 NeXuS CLI Arsenal Export",
            f"**Exported:** {time.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "**Sane • Simple • Secure** — Because everyone together achieves MORE!",
            "",
            "---",
            ""
        ]

        for category in sorted(apps.keys()):
            lines.append(f"## {category}")
            lines.append("")
            for app_name in sorted(apps[category].keys()):
                info = apps[category][app_name]
                status = "✅" if info.get("executable") else "❌"
                desc = info.get("description", "No description")
                version = info.get("version", "")
                lines.append(f"- **{app_name}** {status}")
                if version:
                    lines.append(f"  - Version: {version}")
                if desc:
                    lines.append(f"  - {desc}")
                if app_name in notes:
                    lines.append(f"  - 📓 Note: {notes[app_name]}")
                lines.append("")
            lines.append("")

        content = "\n".join(lines)
        return HTMLResponse(
            content=content,
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename=nexus-arsenal-{time.strftime('%Y%m%d')}.md"}
        )

    else:  # txt format
        lines = [
            "=" * 60,
            "🚀 NeXuS CLI Arsenal - Application Export",
            "Sane • Simple • Secure — Together Everyone Achieves MORE!",
            f"Exported: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            ""
        ]

        total_apps = 0
        for category in sorted(apps.keys()):
            lines.append(f"\n{'─' * 50}")
            lines.append(f"  {category}")
            lines.append(f"{'─' * 50}")

            for app_name in sorted(apps[category].keys()):
                info = apps[category][app_name]
                total_apps += 1
                status = "✓" if info.get("executable") else "✗"
                desc = info.get("description", "")[:60] if info.get("description") else ""

                lines.append(f"  [{status}] {app_name:<20} {desc}")

                if app_name in notes:
                    lines.append(f"       📓 {notes[app_name][:50]}...")

        lines.append("")
        lines.append("=" * 60)
        lines.append(f"Total Applications: {total_apps}")
        lines.append("=" * 60)

        content = "\n".join(lines)
        return HTMLResponse(
            content=content,
            media_type="text/plain",
            headers={"Content-Disposition": f"attachment; filename=nexus-arsenal-{time.strftime('%Y%m%d')}.txt"}
        )


# ============================================================================
# HTML TEMPLATE
# ============================================================================

def get_html_template():
    return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🚀 NeXuS CLI Arsenal</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace;
            background: linear-gradient(135deg, #0a0a0f 0%, #1a1a2e 50%, #16213e 100%);
            color: #e0e0e0;
            line-height: 1.6;
            min-height: 100vh;
        }

        .header {
            background: rgba(0, 0, 0, 0.7);
            padding: 1rem 1.5rem;
            display: flex;
            align-items: center;
            justify-content: flex-start;
            gap: 2rem;
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(10px);
        }

        .header-title {
            display: flex;
            flex-direction: column;
            align-items: flex-start;
        }

        .header h1 {
            color: #00ff00;
            font-size: 1.6rem;
            text-shadow: 0 0 10px rgba(0, 255, 0, 0.5);
        }

        .header p {
            color: #888;
            font-size: 0.75rem;
            margin-top: 0.2rem;
        }

        .motto { color: #ff6b6b; font-weight: bold; }

        .header-search {
            flex: 1;
            max-width: 400px;
        }

        .header-search input {
            width: 100%;
            padding: 0.6rem 1rem;
            font-size: 0.9rem;
            background: rgba(0, 0, 0, 0.6);
            border: 1px solid #333;
            border-radius: 6px;
            color: #fff;
            font-family: inherit;
        }

        .header-search input:focus {
            outline: none;
            border-color: #00ff00;
            box-shadow: 0 0 10px rgba(0, 255, 0, 0.3);
        }

        .controls {
            padding: 0.8rem 1rem;
            background: rgba(0, 0, 0, 0.4);
            display: flex;
            gap: 0.8rem;
            flex-wrap: wrap;
            justify-content: center;
            align-items: center;
            position: sticky;
            top: 60px;
            z-index: 99;
            backdrop-filter: blur(10px);
        }

        .search-box {
            display: none;
        }

        .search-box input {
            width: 100%;
            padding: 0.8rem 1rem;
            font-size: 1rem;
            background: rgba(0, 0, 0, 0.6);
            border: 2px solid #333;
            border-radius: 8px;
            color: #fff;
            font-family: inherit;
        }

        .search-box input:focus {
            outline: none;
            border-color: #00ff00;
            box-shadow: 0 0 15px rgba(0, 255, 0, 0.3);
        }

        .btn {
            padding: 0.6rem 1.2rem;
            border: 1px solid #444;
            background: rgba(0, 0, 0, 0.6);
            color: #fff;
            border-radius: 6px;
            cursor: pointer;
            font-family: inherit;
            font-size: 0.9rem;
            transition: all 0.3s ease;
        }

        .btn:hover {
            background: #00ff00;
            color: #000;
            border-color: #00ff00;
        }

        .btn-primary {
            background: #00aa00;
            border-color: #00ff00;
        }

        .btn-export { background: #9b59b6; border-color: #8e44ad; }
        .btn-add { background: #e67e22; border-color: #d35400; }

        .add-app-form {
            display: none;
            background: rgba(0, 0, 0, 0.8);
            padding: 1.5rem;
            border-radius: 8px;
            border: 2px solid #e67e22;
            margin-top: 0.5rem;
            position: absolute;
            right: 1rem;
            top: 100%;
            z-index: 200;
            min-width: 300px;
        }

        .add-app-form.active { display: block; }

        .add-app-form input, .add-app-form select {
            width: 100%;
            padding: 0.6rem;
            margin-bottom: 0.8rem;
            background: rgba(0, 0, 0, 0.6);
            border: 1px solid #444;
            border-radius: 4px;
            color: #fff;
            font-family: inherit;
        }

        .add-app-form label {
            display: block;
            margin-bottom: 0.3rem;
            color: #e67e22;
            font-size: 0.85rem;
        }

        .controls-wrapper {
            position: relative;
        }

        .stats-bar {
            display: flex;
            justify-content: center;
            gap: 2rem;
            padding: 1rem;
            background: rgba(0, 0, 0, 0.2);
            flex-wrap: wrap;
        }

        .stat { text-align: center; }
        .stat-number { font-size: 1.8rem; font-weight: bold; color: #00ff00; }
        .stat-label { font-size: 0.75rem; color: #888; }

        .main-container {
            display: flex;
            gap: 1rem;
            padding: 1rem;
            min-height: calc(100vh - 280px);
        }

        .sidebar {
            width: 280px;
            background: rgba(0, 0, 0, 0.4);
            border-radius: 8px;
            padding: 1rem;
            position: sticky;
            top: 120px;
            height: fit-content;
            max-height: calc(100vh - 140px);
            overflow-y: auto;
        }

        .sidebar h3 {
            color: #00ff00;
            margin-bottom: 1rem;
            border-bottom: 1px solid #333;
            padding-bottom: 0.5rem;
        }

        .category-list { list-style: none; }

        .category-item {
            padding: 0.6rem 0.8rem;
            margin: 0.2rem 0;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.3s ease;
            font-size: 0.9rem;
        }

        .category-item:hover {
            background: rgba(0, 255, 0, 0.1);
            transform: translateX(5px);
        }

        .category-item.active {
            background: rgba(0, 255, 0, 0.2);
            border-left: 3px solid #00ff00;
        }

        .category-count {
            float: right;
            background: rgba(0, 255, 0, 0.3);
            padding: 0.1rem 0.5rem;
            border-radius: 10px;
            font-size: 0.75rem;
        }

        .content {
            flex: 1;
            background: rgba(0, 0, 0, 0.2);
            border-radius: 8px;
            padding: 1rem;
        }

        .app-grid {
            display: grid;
            gap: 1rem;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
        }

        .app-card {
            background: rgba(0, 0, 0, 0.5);
            border: 1px solid #333;
            border-radius: 8px;
            padding: 1rem;
            transition: all 0.3s ease;
        }

        .app-card:hover {
            border-color: #00ff00;
            box-shadow: 0 4px 20px rgba(0, 255, 0, 0.2);
            transform: translateY(-3px);
        }

        .app-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 0.5rem;
        }

        .app-name {
            font-size: 1.1rem;
            font-weight: bold;
            color: #00ff00;
        }

        .app-status { font-size: 1.2rem; }

        .app-version {
            font-size: 0.75rem;
            color: #666;
            margin-bottom: 0.5rem;
            font-style: italic;
        }

        .app-description {
            font-size: 0.85rem;
            color: #aaa;
            margin-bottom: 0.8rem;
            line-height: 1.4;
            max-height: 60px;
            overflow: hidden;
        }

        .app-badges {
            display: flex;
            gap: 0.4rem;
            flex-wrap: wrap;
            margin-bottom: 0.8rem;
        }

        .badge {
            padding: 0.15rem 0.5rem;
            border-radius: 4px;
            font-size: 0.7rem;
            font-weight: bold;
        }

        .badge-man { background: #4a90e2; color: white; }
        .badge-help { background: #f5a623; color: white; }
        .badge-tldr { background: #7ed321; color: white; }
        .badge-size { background: #9b59b6; color: white; }

        .no-desc { color: #555; font-style: italic; }

        .app-notes {
            margin-top: 0.8rem;
            padding-top: 0.8rem;
            border-top: 1px solid #333;
        }

        .app-notes textarea {
            width: 100%;
            min-height: 60px;
            padding: 0.5rem;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid #444;
            border-radius: 4px;
            color: #fff;
            font-family: inherit;
            font-size: 0.8rem;
            resize: vertical;
            margin-bottom: 0.5rem;
        }

        .app-notes textarea:focus {
            outline: none;
            border-color: #00ff00;
        }

        .app-btn.has-note {
            background: #9b59b6;
            border-color: #9b59b6;
        }

        .app-btn.save-note {
            background: #27ae60;
            border-color: #2ecc71;
        }

        .app-actions {
            display: flex;
            gap: 0.4rem;
            flex-wrap: wrap;
        }

        .app-btn {
            padding: 0.4rem 0.8rem;
            border: 1px solid #444;
            background: rgba(0, 0, 0, 0.4);
            color: #fff;
            border-radius: 4px;
            cursor: pointer;
            font-family: inherit;
            font-size: 0.75rem;
            transition: all 0.2s ease;
        }

        .app-btn:hover {
            background: #00ff00;
            color: #000;
            border-color: #00ff00;
        }

        .app-btn:disabled {
            opacity: 0.4;
            cursor: not-allowed;
        }

        .app-btn.launch { background: #00aa00; border-color: #00ff00; }
        .app-btn.launch:hover { background: #00ff00; }

        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            z-index: 1000;
            justify-content: center;
            align-items: center;
        }

        .modal.active { display: flex; }

        .modal-content {
            background: #1a1a2e;
            border: 2px solid #00ff00;
            border-radius: 8px;
            padding: 1.5rem;
            max-width: 900px;
            max-height: 85vh;
            overflow: auto;
            width: 95%;
            box-shadow: 0 0 30px rgba(0, 255, 0, 0.3);
        }

        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
            border-bottom: 1px solid #333;
            padding-bottom: 0.5rem;
        }

        .modal-title { color: #00ff00; font-size: 1.2rem; }

        .modal-close {
            background: none;
            border: none;
            color: #ff6b6b;
            font-size: 1.5rem;
            cursor: pointer;
        }

        .modal-body {
            font-family: monospace;
            white-space: pre-wrap;
            font-size: 0.85rem;
            color: #ccc;
            background: rgba(0, 0, 0, 0.3);
            padding: 1rem;
            border-radius: 4px;
            max-height: 60vh;
            overflow: auto;
        }

        /* Beautiful HTML man page styling */
        .modal-body.html-content {
            white-space: normal;
            font-family: 'JetBrains Mono', 'Fira Code', monospace;
            background: linear-gradient(135deg, #0d1117 0%, #161b22 100%);
            padding: 1.5rem;
            line-height: 1.7;
        }

        .modal-body.html-content h1,
        .modal-body.html-content h2 {
            color: #00ff00;
            border-bottom: 1px solid #30363d;
            padding-bottom: 0.5rem;
            margin: 1.5rem 0 1rem 0;
            text-shadow: 0 0 10px rgba(0, 255, 0, 0.3);
        }

        .modal-body.html-content h1 { font-size: 1.4rem; }
        .modal-body.html-content h2 { font-size: 1.1rem; color: #58a6ff; }

        .modal-body.html-content p { margin: 0.8rem 0; }

        .modal-body.html-content b,
        .modal-body.html-content .Fl,
        .modal-body.html-content .Cm,
        .modal-body.html-content code.Nm {
            color: #ff7b72;
            font-weight: bold;
        }

        .modal-body.html-content i,
        .modal-body.html-content .Pa,
        .modal-body.html-content .Ad,
        .modal-body.html-content var {
            color: #d2a8ff;
            font-style: italic;
        }

        .modal-body.html-content code,
        .modal-body.html-content .Ic,
        .modal-body.html-content .Fn {
            background: rgba(110, 118, 129, 0.2);
            padding: 0.15rem 0.4rem;
            border-radius: 4px;
            color: #79c0ff;
        }

        .modal-body.html-content pre {
            background: rgba(0, 0, 0, 0.4);
            padding: 1rem;
            border-radius: 6px;
            overflow-x: auto;
            border-left: 3px solid #00ff00;
        }

        .modal-body.html-content dl { margin: 1rem 0; }
        .modal-body.html-content dt {
            color: #ffa657;
            font-weight: bold;
            margin-top: 0.8rem;
        }
        .modal-body.html-content dd {
            margin-left: 1.5rem;
            color: #c9d1d9;
        }

        .modal-body.html-content a {
            color: #58a6ff;
            text-decoration: none;
        }
        .modal-body.html-content a:hover {
            text-decoration: underline;
        }

        .modal-body.html-content table {
            border-collapse: collapse;
            margin: 1rem 0;
            width: 100%;
        }
        .modal-body.html-content th,
        .modal-body.html-content td {
            border: 1px solid #30363d;
            padding: 0.5rem;
            text-align: left;
        }
        .modal-body.html-content th {
            background: rgba(0, 255, 0, 0.1);
            color: #00ff00;
        }

        .loading {
            text-align: center;
            padding: 3rem;
            color: #888;
        }

        .loading::after {
            content: '';
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 2px solid #00ff00;
            border-top-color: transparent;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-left: 10px;
            vertical-align: middle;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        .no-results {
            text-align: center;
            padding: 3rem;
            color: #666;
        }

        .toast {
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: #00aa00;
            color: #fff;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            display: none;
            z-index: 2000;
            box-shadow: 0 4px 20px rgba(0, 255, 0, 0.3);
        }

        .toast.show { display: block; animation: slideIn 0.3s ease; }
        .toast.error { background: #ff4444; }

        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }

        @media (max-width: 768px) {
            .header { flex-direction: column; gap: 0.8rem; align-items: flex-start; }
            .header-search { max-width: 100%; width: 100%; }
            .main-container { flex-direction: column; }
            .sidebar { width: 100%; position: relative; top: 0; }
            .controls { flex-direction: column; top: 100px; }
            .stats-bar { gap: 1rem; }
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="header-title">
            <h1>🚀 NeXuS CLI Arsenal</h1>
            <p><span class="motto">Sane • Simple • Secure</span> — Together everyone achieves MORE!</p>
        </div>
        <div class="header-search">
            <input type="text" id="searchInput" placeholder="🔍 Search applications...">
        </div>
    </div>

    <div class="controls controls-wrapper">
        <button class="btn btn-primary" onclick="triggerScan()">🔄 Rescan</button>
        <button class="btn btn-add" onclick="toggleAddForm()">➕ Add App</button>
        <button class="btn btn-export" onclick="exportApps('txt')">📄 Export TXT</button>
        <button class="btn btn-export" onclick="exportApps('md')">📝 Export MD</button>

        <div class="add-app-form" id="addAppForm">
            <label>Command/Executable:</label>
            <input type="text" id="newAppName" placeholder="e.g., myapp">
            <label>Description:</label>
            <input type="text" id="newAppDesc" placeholder="What does this app do?">
            <label>Category:</label>
            <select id="newAppCategory">
                <option value="⭐ CUSTOM APPS">⭐ CUSTOM APPS</option>
                <option value="🔥 POWER TOOLS">🔥 POWER TOOLS</option>
                <option value="🛠️ DEVELOPMENT">🛠️ DEVELOPMENT</option>
                <option value="📝 TEXT & EDITORS">📝 TEXT & EDITORS</option>
                <option value="🌐 NETWORK & WEB">🌐 NETWORK & WEB</option>
                <option value="🎵 MEDIA & AUDIO">🎵 MEDIA & AUDIO</option>
                <option value="🗂️ FILE MANAGEMENT">🗂️ FILE MANAGEMENT</option>
                <option value="🔐 SECURITY & CRYPTO">🔐 SECURITY & CRYPTO</option>
                <option value="📊 SYSTEM INFO">📊 SYSTEM INFO</option>
                <option value="🎮 TERMINAL & SHELL">🎮 TERMINAL & SHELL</option>
                <option value="🎮 GAMES">🎮 GAMES</option>
                <option value="🖥️ DESKTOP APPS">🖥️ DESKTOP APPS</option>
            </select>
            <div style="display: flex; gap: 0.5rem; margin-top: 0.5rem;">
                <button class="btn btn-primary" onclick="addCustomApp()">✅ Add</button>
                <button class="btn" onclick="toggleAddForm()">❌ Cancel</button>
            </div>
        </div>
    </div>

    <div class="stats-bar">
        <div class="stat">
            <div class="stat-number" id="totalApps">-</div>
            <div class="stat-label">Total Apps</div>
        </div>
        <div class="stat">
            <div class="stat-number" id="totalCategories">-</div>
            <div class="stat-label">Categories</div>
        </div>
        <div class="stat">
            <div class="stat-number" id="withManPages">-</div>
            <div class="stat-label">Man Pages</div>
        </div>
        <div class="stat">
            <div class="stat-number" id="withTldr">-</div>
            <div class="stat-label">TLDR</div>
        </div>
        <div class="stat">
            <div class="stat-number" id="desktopApps">-</div>
            <div class="stat-label">Desktop Apps</div>
        </div>
        <div class="stat">
            <div class="stat-number" id="customApps">-</div>
            <div class="stat-label">Custom</div>
        </div>
    </div>

    <div class="main-container">
        <div class="sidebar">
            <h3>📂 Categories</h3>
            <ul class="category-list" id="categoryList">
                <li class="category-item active" data-category="all" onclick="selectCategory('all')">
                    🌟 All Applications <span class="category-count" id="count-all">0</span>
                </li>
            </ul>
        </div>

        <div class="content">
            <div id="appGrid" class="app-grid">
                <div class="loading">Scanning applications</div>
            </div>
        </div>
    </div>

    <div class="modal" id="infoModal">
        <div class="modal-content">
            <div class="modal-header">
                <span class="modal-title" id="modalTitle">Info</span>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body" id="modalBody"></div>
        </div>
    </div>

    <div class="toast" id="toast"></div>

    <script>
        let allApps = {};
        let appNotes = {};
        let currentCategory = 'all';

        // Initialize
        loadNotes();
        loadApps();

        async function loadNotes() {
            try {
                const response = await fetch('/api/notes');
                appNotes = await response.json();
            } catch (error) {
                console.error('Error loading notes:', error);
                appNotes = {};
            }
        }

        async function loadApps(refresh = false) {
            const grid = document.getElementById('appGrid');
            grid.innerHTML = '<div class="loading">Scanning applications</div>';

            try {
                const url = refresh ? '/api/apps?refresh=true' : '/api/apps';
                const response = await fetch(url);
                allApps = await response.json();
                initializeInterface();
            } catch (error) {
                console.error('Error:', error);
                grid.innerHTML = '<div class="no-results">Error loading applications</div>';
            }
        }

        function initializeInterface() {
            populateCategories();
            updateStats();
            displayApps();
        }

        function populateCategories() {
            const list = document.getElementById('categoryList');
            const existingAll = list.querySelector('[data-category="all"]');

            // Remove old categories (keep "all")
            list.querySelectorAll('.category-item:not([data-category="all"])').forEach(el => el.remove());

            let totalCount = 0;
            Object.entries(allApps).forEach(([category, apps]) => {
                const count = Object.keys(apps).length;
                totalCount += count;

                const li = document.createElement('li');
                li.className = 'category-item';
                li.setAttribute('data-category', category);
                li.innerHTML = `${category} <span class="category-count">${count}</span>`;
                li.onclick = () => selectCategory(category);
                list.appendChild(li);
            });

            document.getElementById('count-all').textContent = totalCount;
        }

        function selectCategory(category) {
            currentCategory = category;
            document.querySelectorAll('.category-item').forEach(item => item.classList.remove('active'));
            document.querySelector(`[data-category="${CSS.escape(category)}"]`).classList.add('active');
            displayApps();
        }

        function updateStats() {
            let total = 0, manPages = 0, tldrCount = 0, desktopCount = 0, customCount = 0;

            Object.values(allApps).forEach(apps => {
                Object.values(apps).forEach(info => {
                    total++;
                    if (info.man_page) manPages++;
                    if (info.tldr_available) tldrCount++;
                    if (info.from_desktop) desktopCount++;
                    if (info.custom) customCount++;
                });
            });

            document.getElementById('totalApps').textContent = total;
            document.getElementById('totalCategories').textContent = Object.keys(allApps).length;
            document.getElementById('withManPages').textContent = manPages;
            document.getElementById('withTldr').textContent = tldrCount;
            document.getElementById('desktopApps').textContent = desktopCount;
            document.getElementById('customApps').textContent = customCount;
        }

        function displayApps() {
            const grid = document.getElementById('appGrid');
            const query = document.getElementById('searchInput').value.toLowerCase();

            let appsToShow = currentCategory === 'all' ? allApps : {[currentCategory]: allApps[currentCategory] || {}};

            const cards = [];
            Object.entries(appsToShow).forEach(([category, apps]) => {
                Object.entries(apps).forEach(([name, info]) => {
                    if (query && !name.toLowerCase().includes(query) &&
                        !(info.description || '').toLowerCase().includes(query)) {
                        return;
                    }
                    cards.push(createAppCard(name, info, category));
                });
            });

            grid.innerHTML = cards.length ? cards.join('') : '<div class="no-results">No applications found</div>';
        }

        function createAppCard(name, info, category) {
            const badges = [];
            if (info.from_desktop) badges.push('<span class="badge" style="background:#3498db">🖥️ desktop</span>');
            if (info.custom) badges.push('<span class="badge" style="background:#e67e22">⭐ custom</span>');
            if (info.from_man) badges.push('<span class="badge" style="background:#27ae60">📚 man-found</span>');
            if (info.man_page) badges.push('<span class="badge badge-man">📖 man</span>');
            if (info.help_available) badges.push('<span class="badge badge-help">❓ help</span>');
            if (info.tldr_available) badges.push('<span class="badge badge-tldr">📝 tldr</span>');
            if (info.size) badges.push(`<span class="badge badge-size">💾 ${info.size}</span>`);

            const version = info.version ? `<div class="app-version">${escapeHtml(info.version)}</div>` : '';
            const desc = info.description ? `<div class="app-description">${escapeHtml(info.description)}</div>` : '<div class="app-description no-desc">No description available</div>';

            // Webpage button
            const webBtn = info.webpage ?
                `<button class="app-btn" onclick="window.open('${info.webpage}', '_blank')">🌐 Web</button>` : '';

            // Delete button for custom apps
            const deleteBtn = info.custom ?
                `<button class="app-btn" style="background:#c0392b" onclick="deleteCustomApp('${name}')">🗑️ Del</button>` : '';

            // Desktop name if different from command
            const desktopName = info.desktop_name && info.desktop_name !== name ?
                `<div style="font-size:0.7rem;color:#3498db;margin-bottom:0.3rem">📱 ${escapeHtml(info.desktop_name)}</div>` : '';

            const noteVal = appNotes[name] || '';
            const hasNote = noteVal.length > 0;

            return `
                <div class="app-card">
                    <div class="app-header">
                        <span class="app-name">${escapeHtml(name)}</span>
                        <span class="app-status">${info.executable ? '✅' : '❌'}</span>
                    </div>
                    ${desktopName}
                    ${version}
                    ${desc}
                    <div class="app-badges">${badges.join('')}</div>
                    <div class="app-actions">
                        <button class="app-btn launch" onclick="launchApp('${name}')">🚀 Launch</button>
                        <button class="app-btn" onclick="showHelp('${name}')" ${info.help_available ? '' : 'disabled'}>❓ Help</button>
                        <button class="app-btn" onclick="showMan('${name}')" ${info.man_page ? '' : 'disabled'}>📖 Man</button>
                        <button class="app-btn" onclick="showTldr('${name}')" ${info.tldr_available ? '' : 'disabled'}>📝 TLDR</button>
                        ${webBtn}
                        <button class="app-btn ${hasNote ? 'has-note' : ''}" onclick="toggleNotes('${name}')">📓 Notes</button>
                        ${deleteBtn}
                    </div>
                    <div class="app-notes" id="notes-${name}" style="display: none;">
                        <textarea id="note-text-${name}" placeholder="Add your notes here...">${escapeHtml(noteVal)}</textarea>
                        <button class="app-btn save-note" onclick="saveNote('${name}')">💾 Save</button>
                    </div>
                </div>
            `;
        }

        async function launchApp(name) {
            try {
                const response = await fetch(`/api/launch/${encodeURIComponent(name)}`);
                const result = await response.json();
                showToast(`🚀 Launched ${name} via ${result.method}`);
            } catch (error) {
                showToast(`❌ Failed to launch ${name}`, true);
            }
        }

        async function showHelp(name) {
            try {
                const response = await fetch(`/api/help/${encodeURIComponent(name)}`);
                if (!response.ok) throw new Error('No help available');
                const data = await response.json();
                showModal(`${name} --help`, data.help);
            } catch (error) {
                showToast(`❌ ${error.message}`, true);
            }
        }

        async function showMan(name) {
            try {
                const response = await fetch(`/api/man/${encodeURIComponent(name)}`);
                if (!response.ok) throw new Error('No man page');
                const data = await response.json();
                showModal(`📖 man ${name}`, data.man, data.format === 'html');
            } catch (error) {
                showToast(`❌ ${error.message}`, true);
            }
        }

        async function showTldr(name) {
            try {
                const response = await fetch(`/api/tldr/${encodeURIComponent(name)}`);
                if (!response.ok) throw new Error('No tldr page');
                const data = await response.json();
                showModal(`tldr ${name}`, data.tldr);
            } catch (error) {
                showToast(`❌ ${error.message}`, true);
            }
        }

        async function triggerScan() {
            showToast('🔄 Starting scan...');
            await loadApps(true);
            showToast('✅ Scan complete!');
        }

        function toggleNotes(name) {
            const notesDiv = document.getElementById(`notes-${name}`);
            if (notesDiv.style.display === 'none') {
                notesDiv.style.display = 'block';
            } else {
                notesDiv.style.display = 'none';
            }
        }

        async function saveNote(name) {
            const textarea = document.getElementById(`note-text-${name}`);
            const note = textarea.value;

            try {
                const response = await fetch(`/api/notes/${encodeURIComponent(name)}?note=${encodeURIComponent(note)}`, {
                    method: 'POST'
                });
                if (response.ok) {
                    appNotes[name] = note;
                    showToast(`📓 Note saved for ${name}`);
                    // Update button style
                    const btn = document.querySelector(`[onclick="toggleNotes('${name}')"]`);
                    if (note.trim()) {
                        btn.classList.add('has-note');
                    } else {
                        btn.classList.remove('has-note');
                    }
                }
            } catch (error) {
                showToast(`❌ Failed to save note`, true);
            }
        }

        function showModal(title, content, isHtml = false) {
            document.getElementById('modalTitle').textContent = title;
            const body = document.getElementById('modalBody');
            if (isHtml) {
                body.innerHTML = content;
                body.classList.add('html-content');
            } else {
                body.textContent = content;
                body.classList.remove('html-content');
            }
            document.getElementById('infoModal').classList.add('active');
        }

        function closeModal() {
            document.getElementById('infoModal').classList.remove('active');
        }

        function showToast(message, isError = false) {
            const toast = document.getElementById('toast');
            toast.textContent = message;
            toast.className = 'toast show' + (isError ? ' error' : '');
            setTimeout(() => toast.classList.remove('show'), 3000);
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        // Toggle add app form
        function toggleAddForm() {
            const form = document.getElementById('addAppForm');
            form.classList.toggle('active');
        }

        // Add custom app
        async function addCustomApp() {
            const name = document.getElementById('newAppName').value.trim();
            const desc = document.getElementById('newAppDesc').value.trim();
            const category = document.getElementById('newAppCategory').value;

            if (!name) {
                showToast('❌ Please enter an app name/command', true);
                return;
            }

            try {
                const params = new URLSearchParams({
                    name: name,
                    description: desc,
                    category: category
                });
                const response = await fetch(`/api/custom?${params}`, { method: 'POST' });
                if (response.ok) {
                    showToast(`✅ Added ${name} to ${category}`);
                    toggleAddForm();
                    document.getElementById('newAppName').value = '';
                    document.getElementById('newAppDesc').value = '';
                    await loadApps(true);
                } else {
                    showToast('❌ Failed to add app', true);
                }
            } catch (error) {
                showToast(`❌ Error: ${error.message}`, true);
            }
        }

        // Delete custom app
        async function deleteCustomApp(name) {
            if (!confirm(`Delete custom app "${name}"?`)) return;

            try {
                const response = await fetch(`/api/custom/${encodeURIComponent(name)}`, { method: 'DELETE' });
                if (response.ok) {
                    showToast(`🗑️ Deleted ${name}`);
                    await loadApps(true);
                } else {
                    showToast('❌ Failed to delete app', true);
                }
            } catch (error) {
                showToast(`❌ Error: ${error.message}`, true);
            }
        }

        // Export apps
        function exportApps(format) {
            window.open(`/api/export?format=${format}`, '_blank');
            showToast(`📄 Exporting as ${format.toUpperCase()}...`);
        }

        // Search handler
        document.getElementById('searchInput').addEventListener('input', displayApps);

        // Close modal on escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                closeModal();
                const form = document.getElementById('addAppForm');
                if (form.classList.contains('active')) toggleAddForm();
            }
        });

        // Close modal on backdrop click
        document.getElementById('infoModal').addEventListener('click', (e) => {
            if (e.target.id === 'infoModal') closeModal();
        });

        // Close add form on outside click
        document.addEventListener('click', (e) => {
            const form = document.getElementById('addAppForm');
            const addBtn = document.querySelector('.btn-add');
            if (form.classList.contains('active') &&
                !form.contains(e.target) &&
                !addBtn.contains(e.target)) {
                toggleAddForm();
            }
        });
    </script>
</body>
</html>'''


def generate_ssl_certs(ssl_dir: Path) -> tuple:
    """Generate self-signed SSL certificates for HTTPS"""
    ssl_dir.mkdir(parents=True, exist_ok=True)
    key_file = ssl_dir / "nexus-arsenal.key"
    cert_file = ssl_dir / "nexus-arsenal.crt"

    # Check if certs already exist
    if key_file.exists() and cert_file.exists():
        logger.info("Using existing SSL certificates")
        return str(key_file), str(cert_file)

    logger.info("Generating new SSL certificates...")

    # Generate private key and self-signed certificate
    cmd = f'''openssl req -x509 -newkey rsa:4096 -keyout "{key_file}" -out "{cert_file}" \
        -days 365 -nodes -subj "/CN=NeXuS-CLI-Arsenal/O=NeXuS/C=XX" \
        -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:0.0.0.0" 2>/dev/null'''

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"Failed to generate SSL certificates: {result.stderr}")
        raise RuntimeError("SSL certificate generation failed")

    # Secure the key file
    os.chmod(key_file, 0o600)
    logger.info(f"SSL certificates generated in {ssl_dir}")

    return str(key_file), str(cert_file)


def main():
    import argparse
    import signal

    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\n🛑 Shutting down NeXuS CLI Arsenal...")
        os._exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    parser = argparse.ArgumentParser(description='NeXuS CLI Arsenal Web Interface')
    parser.add_argument('--port', type=int, default=8080, help='Port to run server on')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--https', action='store_true', help='Enable HTTPS with self-signed certificate')
    parser.add_argument('--ssl-key', type=str, help='Custom SSL key file path')
    parser.add_argument('--ssl-cert', type=str, help='Custom SSL certificate file path')
    parser.add_argument('--no-prescan', action='store_true', help='Skip initial scan, load from database or scan on first request')
    args = parser.parse_args()

    # SSL configuration
    ssl_keyfile = None
    ssl_certfile = None
    protocol = "http"

    if args.https:
        if args.ssl_key and args.ssl_cert:
            ssl_keyfile = args.ssl_key
            ssl_certfile = args.ssl_cert
        else:
            # Auto-generate certificates
            ssl_dir = CONFIG_DIR / "ssl"
            ssl_keyfile, ssl_certfile = generate_ssl_certs(ssl_dir)
        protocol = "https"

    # Check database status
    db_count = db_get_app_count()
    db_status = f"💾 Database: {db_count} apps cached" if db_count > 0 else "💾 Database: Empty (will scan on first load)"

    print(f"""
╔══════════════════════════════════════════════════════════════╗
║  🚀 NeXuS CLI Arsenal Web Interface                          ║
║  Sane • Simple • Secure — Together everyone achieves MORE!   ║
╠══════════════════════════════════════════════════════════════╣
║  🔐 Protocol: {protocol.upper():<6}                                        ║
║  🌐 Server: {protocol}://{args.host}:{args.port:<5}                          ║
║  {db_status:<57}║
║  🔧 Press Ctrl+C to stop                                     ║
╚══════════════════════════════════════════════════════════════╝
""")

    if args.https:
        print(f"🔒 SSL Key:  {ssl_keyfile}")
        print(f"🔒 SSL Cert: {ssl_certfile}")
        print()

    if db_count > 0:
        print("⚡ Fast startup - loading from database cache!")
    elif args.no_prescan:
        print("⏭️  Skipping prescan - will scan when you open the page")
    else:
        print("📊 First run - scanning will happen when page loads")
    print()

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level="info",
        ssl_keyfile=ssl_keyfile,
        ssl_certfile=ssl_certfile
    )


if __name__ == "__main__":
    main()
