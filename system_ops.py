"""
System Ops - Low-Level System Control & Monitoring
==================================================

Wraps `psutil`, `os`, and `ctypes` for safe system interactions.
"""

import psutil
import os
import ctypes
import subprocess
from typing import List, Dict, Optional

# ==================================================================================
# SYSTEM MONITORING
# ==================================================================================

def get_system_status() -> str:
    """Get a formatted string of system status."""
    cpu = psutil.cpu_percent(interval=0.1)
    ram = psutil.virtual_memory().percent
    
    battery_status = "AC Power"
    battery = psutil.sensors_battery()
    if battery:
        plugged = "Plugged In" if battery.power_plugged else "On Battery"
        battery_status = f"{battery.percent}% ({plugged})"
        
    return f"CPU: {cpu}% | RAM: {ram}% | Power: {battery_status}"

def get_top_processes(limit=5) -> List[Dict]:
    """Get top CPU consuming processes."""
    procs = []
    for p in psutil.process_iter(['pid', 'name', 'cpu_percent']):
        try:
            procs.append(p.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
            
    # Sort by CPU
    procs.sort(key=lambda x: x['cpu_percent'], reverse=True)
    return procs[:limit]

# ==================================================================================
# PROCESS CONTROL
# ==================================================================================

CRITICAL_PROCESSES = {
    "svchost.exe", "explorer.exe", "winlogon.exe", "csrss.exe", 
    "lsass.exe", "services.exe", "smss.exe", "System", "Registry"
}

def is_critical_process(name: str) -> bool:
    return name.lower() in [c.lower() for c in CRITICAL_PROCESSES]

def find_process_by_name(name: str) -> Optional[psutil.Process]:
    """Find a process by name (fuzzy match capable in future)."""
    target = name.lower()
    if not target.endswith(".exe"):
        target += ".exe"
        
    for p in psutil.process_iter(['pid', 'name']):
        try:
            if p.info['name'].lower() == target:
                return p
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None

def kill_process(name: str) -> str:
    """
    Safely kill a process.
    Returns result string.
    """
    if is_critical_process(name):
        return f"SAFETY BLOCK: '{name}' is a critical system process."
        
    proc = find_process_by_name(name)
    if not proc:
        return f"Could not find process '{name}'."
        
    try:
        p_name = proc.name()
        if is_critical_process(p_name): # Double check resolved name
             return f"SAFETY BLOCK: '{p_name}' is a critical system process."
             
        proc.terminate()
        return f"Terminated {p_name} (PID {proc.pid})."
    except psutil.AccessDenied:
        return f"Access Denied: Cannot kill {name}. Admin privileges required."
    except Exception as e:
        return f"Error killing {name}: {e}"

# ==================================================================================
# POWER & LOCK
# ==================================================================================

def lock_session():
    ctypes.windll.user32.LockWorkStation()
    return "Workstation locked."

def shutdown_system(restart=False):
    """
    Shuts down or restarts.
    REQUIRES CONFIRMATION IN UPPER LAYERS.
    """
    cmd = "/r" if restart else "/s"
    os.system(f"shutdown {cmd} /t 10 /c \"Titan initiated shutdown\"")
    return "System shutdown initiated (10s timer)."
