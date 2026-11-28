#!/usr/bin/env python3
import os
import time
import subprocess
from datetime import datetime
import boto3
from mcrcon import MCRcon
from dotenv import load_dotenv

# Load secrets from restricted .env file
load_dotenv("/home/backupuser/.backup.env") # Change to run where you .backup.env lives

BASE_DIR = os.getenv("BASE_DIR")
RCON_HOST = os.getenv("RCON_HOST", "127.0.0.1")
RCON_PORT = int(os.getenv("RCON_PORT", 25575))
RCON_PASSWORD = os.getenv("RCON_PASSWORD")
BUCKET_NAME = os.getenv("S3_BUCKET")

WORLD_DIR = os.path.join(BASE_DIR, "data", "world")
TEMP_BACKUP_DIR = "/tmp"

def send_mc_alert(message: str):
    """Connects via RCON and broadcasts a message to all online players."""
    try:
        with MCRcon(RCON_HOST, RCON_PASSWORD, port=RCON_PORT) as mcr:
            mcr.command(f"say {message}")
            print(f"[RCON] Sent: {message}")
    except Exception as e:
        print(f"[RCON Warning] Could not send alert (server may already be down): {e}")

def docker_compose(action: str):
    """Runs 'docker compose up -d' or 'docker compose down' in BASE_DIR."""
    cmd = ["docker", "compose"] + action.split()
    print(f"[Docker] Running: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=BASE_DIR, check=True)

def create_server_backup(output_filepath: str, source_dir: str):
    """Streams a gzipped tarball via scoped sudo tar into a mcbackup-owned file."""
    parent_dir = os.path.dirname(source_dir)
    folder_name = os.path.basename(source_dir)
    print(f"[Backup] Archiving {source_dir} -> {output_filepath}")
    with open(output_filepath, "wb") as f:
        subprocess.run(
            ["sudo", "/usr/bin/tar", "-czO", "-C", parent_dir, folder_name],
            stdout=f,
            check=True,
        )

def upload_to_s3(local_filepath: str, bucket_name: str):
    """Uploads a single file to S3."""
    s3_client = boto3.client("s3")
    filename = os.path.basename(local_filepath)
    print(f"[S3] Uploading {filename} to s3://{bucket_name}/{filename}")
    s3_client.upload_file(local_filepath, bucket_name, filename)

def backup_cleanup(local_filepath: str):
    """Removes the local tar.gz file after a successful upload."""
    if os.path.exists(local_filepath):
        os.remove(local_filepath)
        print(f"[Cleanup] Deleted local archive: {local_filepath}")

def main():
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    archive_name = f"world_backup_{timestamp}.tar.gz"
    archive_path = os.path.join(TEMP_BACKUP_DIR, archive_name)

    # 5-minute countdown warnings
    send_mc_alert("Server will shut down and restart in 5 minutes for daily backup!")
    time.sleep(240)

    send_mc_alert("Server shutting down for backup in 1 minute!")
    time.sleep(50)

    send_mc_alert("Server shutting down for backup in 10 seconds!")
    time.sleep(10)

    # Stop server, backup, upload, and guarantee restart
    try:
        docker_compose("down")
        create_server_backup(archive_path, WORLD_DIR)
        upload_to_s3(archive_path, BUCKET_NAME)
        backup_cleanup(archive_path)
        print("[Success] Backup pipeline completed.")
    except Exception as e:
        print(f"[Error] Backup failed: {e}")
    finally:
        # Always bring the server back up even if tar or S3 upload throws an error
        docker_compose("up -d")

if __name__ == "__main__":
    main()