r"""
Desk — Quantitative Sports Syndicate Backup Utility
Creates a clean, CRC-verified zip backup of the entire Desk project directly into
Google Drive (`G:\My Drive\Projects\Desk-Sports-Backup-<YYYYMMDD_HHMMSS>.zip`).
Includes all source code, configs, `.agents`, `GEMINI.md`, and precious generated data
states (`soccer_historical.csv`, `oracle_predictions_master_ledger.csv`, NBA datasets,
all trained `.joblib` bundles, and reports), while excluding re-installable `.venv`,
`.git`, and auto-rebuilt `.parquet`/`.bak` caches.
"""

import os
import shutil
import sys
import tempfile
import zipfile
import datetime

# Directories to exclude anywhere in the tree
EXCLUDE_DIRS = {
    'node_modules',
    '.venv',
    'venv',
    '__pycache__',
    '.git',
    '.pytest_cache',
    '.vibe_cache',
}

# Specific files to exclude (e.g. huge synthetic benchmark files & auto-rebuilt caches)
EXCLUDE_FILES = {
    'dummy_10m.csv',
    'dummy_10m.parquet',
    'soccer_historical.parquet',
    '.soccer_historical_parquet.meta',
    'test_football_data.csv',
}

# File extensions to exclude (redundant .bak snapshots double zip size when master files are already archived)
EXCLUDE_EXTS = {
    '.pyc',
    '.tmp',
    '.bak',
}


def create_backup(source_dir: str = '.', dest_dir: str = r'G:\My Drive\Projects') -> str:
    source_dir = os.path.abspath(source_dir)
    os.makedirs(dest_dir, exist_ok=True)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_filename = f"Desk-Sports-Backup-{timestamp}.zip"
    zip_path = os.path.join(dest_dir, zip_filename)
    local_stage_path = os.path.join(tempfile.gettempdir(), zip_filename)

    base_folder_in_zip = "Desk - Sports"

    print(f"==================================================")
    print(f"Creating project backup: {zip_path}")
    print(f"Source: {source_dir}")
    print(f"Local Staging: {local_stage_path}")
    print(f"Destination: {zip_path}")
    print(f"==================================================")

    total_files = 0
    total_uncompressed_bytes = 0

    with zipfile.ZipFile(local_stage_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zf:
        for root, dirs, files in os.walk(source_dir):
            # Prune excluded directories in-place so os.walk doesn't descend into them
            dirs[:] = [
                d for d in dirs
                if d not in EXCLUDE_DIRS and not d.endswith('.egg-info')
            ]

            for file in files:
                if file in EXCLUDE_FILES:
                    continue

                _, ext = os.path.splitext(file)
                if ext.lower() in EXCLUDE_EXTS:
                    continue

                # Exclude root zip files, timestamped .bak_* snapshots, or temporary logs
                if ext.lower() == '.zip' or '.bak_' in file.lower():
                    continue

                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, source_dir)
                archive_name = os.path.join(base_folder_in_zip, rel_path)

                try:
                    file_size = os.path.getsize(full_path)
                    zf.write(full_path, arcname=archive_name)
                    total_files += 1
                    total_uncompressed_bytes += file_size
                except Exception as e:
                    print(f"Warning: could not add {rel_path}: {e}")

    # Integrity verification on local NTFS before copying to Google Drive virtual mount
    print("\nVerifying zip integrity (local staging)...")
    with zipfile.ZipFile(local_stage_path, 'r') as zf:
        bad_file = zf.testzip()
        if bad_file:
            raise RuntimeError(f"Integrity check failed on: {bad_file}")

    compressed_size = os.path.getsize(local_stage_path)
    print(f"Copying verified archive ({compressed_size / (1024 * 1024):.2f} MB) to Google Drive: {zip_path}")
    shutil.copy2(local_stage_path, zip_path)
    try:
        os.remove(local_stage_path)
    except OSError:
        pass

    print("\n==================================================")
    print("BACKUP COMPLETED SUCCESSFULLY!")
    print(f"Saved to:             {zip_path}")
    print(f"Total files archived: {total_files}")
    print(f"Original uncompressed size: {total_uncompressed_bytes / (1024 * 1024):.2f} MB")
    print(f"Final zip file size:        {compressed_size / (1024 * 1024):.2f} MB")
    print(f"Compression ratio:          {(1 - compressed_size / total_uncompressed_bytes) * 100:.1f}% reduction")
    print("==================================================")

    return zip_path


if __name__ == "__main__":
    target_dir = sys.argv[1] if len(sys.argv) > 1 else r"G:\My Drive\Projects"
    create_backup(source_dir='.', dest_dir=target_dir)
