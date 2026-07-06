import os
import sys
import subprocess
import schedule
import time
from datetime import datetime

# Define base paths relative to the orchestrator script
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(PROJECT_DIR, "logs")
ORCHESTRATOR_LOG = os.path.join(LOG_DIR, "orchestrator.log")

# Ensure logs directory exists
os.makedirs(LOG_DIR, exist_ok=True)

# Find the virtual environment's python/dbt executable path
# On Windows, python is in .venv/Scripts/dbt.exe
venv_dir = os.path.abspath(os.path.join(PROJECT_DIR, "..", ".venv"))
dbt_executable = os.path.join(venv_dir, "Scripts", "dbt.exe")

if not os.path.exists(dbt_executable):
    # Fallback to system dbt if .venv is not in the expected relative location
    dbt_executable = "dbt"

def log_message(message: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{timestamp}] {message}"
    print(formatted)
    with open(ORCHESTRATOR_LOG, "a") as f:
        f.write(formatted + "\n")

def run_dbt_command(command_args: list) -> bool:
    """Run a dbt command using subprocess, log the output, and return success status."""
    full_cmd = [dbt_executable] + command_args + ["--profiles-dir", PROJECT_DIR]
    cmd_str = " ".join(full_cmd)
    
    log_message(f"Starting execution: {cmd_str}")
    
    try:
        # Run command and capture output
        process = subprocess.Popen(
            full_cmd,
            cwd=PROJECT_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )
        
        # Stream output in real-time
        for line in iter(process.stdout.readline, ''):
            clean_line = line.strip()
            if clean_line:
                print(f"  dbt: {clean_line}")
                with open(ORCHESTRATOR_LOG, "a") as f:
                    f.write(f"  dbt: {clean_line}\n")
                    
        process.stdout.close()
        return_code = process.wait()
        
        if return_code == 0:
            log_message("Command completed successfully!")
            return True
        else:
            log_message(f"Command failed with exit code: {return_code}")
            return False
            
    except Exception as e:
        log_message(f"Error executing command: {e}")
        return False

def run_pipeline():
    """Triggers the full ELT transformation and verification pipeline."""
    log_message("=" * 60)
    log_message("PIPELINE EXECUTION TRACE START")
    log_message("=" * 60)
    
    # 1. Run dbt models (Extract and Transform)
    run_success = run_dbt_command(["run"])
    
    if not run_success:
        log_message("Pipeline aborted: transformations failed.")
        log_message("=" * 60)
        return
        
    # 2. Run data quality tests (Verify)
    test_success = run_dbt_command(["test"])
    
    if test_success:
        log_message("Pipeline finished successfully! All checks green.")
    else:
        log_message("Pipeline finished with warnings: some data tests failed.")
        
    log_message("=" * 60)
    log_message("PIPELINE EXECUTION TRACE END")
    log_message("=" * 60 + "\n")

def main():
    # If the user runs with --now, run the pipeline immediately and exit
    if len(sys.argv) > 1 and sys.argv[1] == "--now":
        run_pipeline()
        sys.exit(0)
        
    log_message("Orchestrator scheduler started. Monitoring jobs...")
    log_message(f"Dbt project directory: {PROJECT_DIR}")
    log_message(f"Using virtual env dbt path: {dbt_executable}")
    
    # Schedule the pipeline to run every 5 minutes
    schedule.every(5).minutes.do(run_pipeline)
    
    # Also run once immediately at startup
    run_pipeline()
    
    # Main scheduler loop
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        log_message("Orchestrator scheduler stopped by user.")

if __name__ == "__main__":
    main()
