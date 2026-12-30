#!/usr/bin/env python3
"""ISO'yu sanal makinede açar ve kurulum ekranının görüntülerini alır."""
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from makine import Makine  # noqa: E402

shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", "vars.fd")
subprocess.run(["truncate", "-s", "60G", "disk.raw"], check=True)
m = Makine("disk.raw", iso=sys.argv[1])
try:
    for i in range(30):
        m.cek(f"iso-{i:02d}", 2)
    for i in range(20):
        m.cek(f"iso-son-{i:02d}", 10)
finally:
    m.surec.kill()
