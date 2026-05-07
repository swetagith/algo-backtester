#!/usr/bin/env python3
"""
===========================================
AlgoTrader Pro - Multi-Platform Startup Script
===========================================

Starts both the FastAPI backend server and Streamlit frontend
in separate processes.

Usage:
    python start_app.py                 # Start both services
    python start_app.py --server-only   # Start only backend
    python start_app.py --client-only   # Start only frontend
"""

import subprocess
import sys
import os
import time
import signal
from pathlib import Path

# Configuration
BACKEND_PORT = 8000
FRONTEND_PORT = 8501
BACKEND_HOST = "0.0.0.0"

class Colors:
    """ANSI color codes for terminal output."""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header():
    """Print application header."""
    print(f"\n{Colors.BOLD}{Colors.CYAN}")
    print("╔═══════════════════════════════════════════════════════╗")
    print("║     AlgoTrader Pro - Client-Server Edition            ║")
    print("║              Startup Script                           ║")
    print("╚═══════════════════════════════════════════════════════╝")
    print(f"{Colors.END}\n")


def check_python():
    """Verify Python version."""
    if sys.version_info < (3, 7):
        print(f"{Colors.RED}❌ Python 3.7+ required{Colors.END}")
        return False
    print(f"{Colors.GREEN}✓ Python {sys.version.split()[0]} found{Colors.END}")
    return True


def check_dependencies():
    """Check if required packages are installed."""
    required = ['fastapi', 'uvicorn', 'streamlit', 'pandas', 'plotly']
    missing = []
    
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"{Colors.RED}❌ Missing packages: {', '.join(missing)}{Colors.END}")
        print(f"   Run: pip install -r requirements.txt")
        return False
    
    print(f"{Colors.GREEN}✓ All dependencies installed{Colors.END}")
    return True


def find_and_kill_process(port):
    """Find and kill process running on specific port."""
    try:
        if sys.platform == 'win32':
            # Windows
            subprocess.run(
                f'netstat -ano | findstr :{port}',
                shell=True,
                capture_output=True,
                timeout=2
            )
            # Complex Windows killing logic - skip for safety
        else:
            # Linux/Mac
            result = subprocess.run(
                f'lsof -i :{port} | grep LISTEN | awk "{{print $2}}"',
                shell=True,
                capture_output=True,
                text=True,
                timeout=2
            )
            pids = result.stdout.strip().split('\n')
            for pid in pids:
                if pid:
                    try:
                        os.kill(int(pid), signal.SIGKILL)
                    except (ValueError, OSError):
                        pass
    except Exception as e:
        pass  # Silently fail - port might not be in use


def start_backend():
    """Start the FastAPI backend server."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}Starting Backend Server (FastAPI){Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}\n")
    
    print(f"📍 Server: http://localhost:{BACKEND_PORT}")
    print(f"📚 Docs:   http://localhost:{BACKEND_PORT}/docs")
    print()
    
    try:
        # Use reload for development
        cmd = [
            sys.executable,
            '-m',
            'uvicorn',
            'server:app',
            '--reload',
            f'--port',
            str(BACKEND_PORT),
            f'--host',
            BACKEND_HOST
        ]
        
        print(f"{Colors.CYAN}Running: {' '.join(cmd)}{Colors.END}\n")
        subprocess.run(cmd, cwd=Path(__file__).parent)
        
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Backend server stopped{Colors.END}")
    except FileNotFoundError:
        print(f"{Colors.RED}❌ Could not start server{Colors.END}")
        sys.exit(1)


def start_frontend():
    """Start the Streamlit frontend client."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}Starting Frontend Client (Streamlit){Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}\n")
    
    print(f"🌐 Client: http://localhost:{FRONTEND_PORT}")
    print()
    
    try:
        # Wait a bit for backend to start
        time.sleep(2)
        
        cmd = [
            sys.executable,
            '-m',
            'streamlit',
            'run',
            'app_client.py',
            f'--server.port',
            str(FRONTEND_PORT),
            '--logger.level=info'
        ]
        
        print(f"{Colors.CYAN}Running: {' '.join(cmd)}{Colors.END}\n")
        subprocess.run(cmd, cwd=Path(__file__).parent)
        
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Frontend client stopped{Colors.END}")
    except FileNotFoundError:
        print(f"{Colors.RED}❌ Could not start client{Colors.END}")
        sys.exit(1)


def start_both():
    """Start both backend and frontend in parallel."""
    import threading
    
    print_header()
    
    # Pre-flight checks
    if not check_python():
        sys.exit(1)
    if not check_dependencies():
        sys.exit(1)
    
    print()
    
    # Clean up old processes
    print(f"{Colors.YELLOW}Cleaning up old processes...{Colors.END}")
    find_and_kill_process(BACKEND_PORT)
    find_and_kill_process(FRONTEND_PORT)
    
    print()
    
    # Start services in threads
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    frontend_thread = threading.Thread(target=start_frontend, daemon=True)
    
    backend_thread.start()
    frontend_thread.start()
    
    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Shutting down services...{Colors.END}")
        sys.exit(0)


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        if sys.argv[1] == '--server-only':
            print_header()
            check_python()
            check_dependencies()
            start_backend()
        elif sys.argv[1] == '--client-only':
            print_header()
            check_python()
            check_dependencies()
            start_frontend()
        elif sys.argv[1] in ['--help', '-h']:
            print(f"""
{Colors.BOLD}AlgoTrader Pro - Startup Script{Colors.END}

{Colors.BOLD}Usage:{Colors.END}
    python start_app.py                 Start both services
    python start_app.py --server-only   Start backend only
    python start_app.py --client-only   Start frontend only
    python start_app.py --help          Show this help

{Colors.BOLD}Services:{Colors.END}
    Backend Server (FastAPI):  http://localhost:8000
    Frontend Client (Streamlit): http://localhost:8501
    API Docs:                  http://localhost:8000/docs

{Colors.BOLD}Requirements:{Colors.END}
    - Python 3.7+
    - FastAPI, Uvicorn
    - Streamlit
    - See requirements.txt for full list

{Colors.BOLD}Installation:{Colors.END}
    pip install -r requirements.txt

{Colors.BOLD}Documentation:{Colors.END}
    See ARCHITECTURE.md for detailed setup and deployment info
            """)
        else:
            print(f"{Colors.RED}Unknown option: {sys.argv[1]}{Colors.END}")
            print("Use --help for usage information")
            sys.exit(1)
    else:
        start_both()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Exiting...{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.RED}❌ Error: {e}{Colors.END}")
        sys.exit(1)
