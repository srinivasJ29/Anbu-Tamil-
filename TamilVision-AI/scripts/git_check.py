import os

root_dir = r"c:\Users\srini\OneDrive\Desktop\moli AI AN"
print(f"Scanning {root_dir}...")

large_files = []
for root, dirs, files in os.walk(root_dir):
    # Skip virtual environments and node modules
    if any(ign in root for ign in [".venv", "node_modules", ".pytest_cache", ".git", ".offline-markdown-preview"]):
        continue
    for f in files:
        p = os.path.join(root, f)
        try:
            sz = os.path.getsize(p)
            rel = os.path.relpath(p, root_dir)
            if sz > 25 * 1024 * 1024:  # > 25MB (GitHub limit is 100MB, warning is 50MB)
                large_files.append((sz / (1024 * 1024), rel))
        except Exception:
            pass

print(f"Found {len(large_files)} files > 25MB:")
for sz, rel in sorted(large_files, reverse=True):
    print(f"  {sz:.2f} MB -> {rel}")
