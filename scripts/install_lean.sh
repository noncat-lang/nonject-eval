#!/usr/bin/env bash
# Installs the Lean version of lean-toolchain without elan, for machines that cannot reach
# elan's download page. Prints the directory to add to PATH.
#
#   scripts/install_lean.sh [DIR]     (default: ~/.local/lean)
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed 's/.*:v//' "$root/lean-toolchain")
dir=${1:-$HOME/.local/lean}
name=lean-$version-linux
[ "$(uname -sm)" = "Linux x86_64" ] || { echo "install_lean: Linux x86_64 only; use elan" >&2; exit 2; }
if [ ! -x "$dir/$name/bin/lake" ]; then
  mkdir -p "$dir"
  curl -fsSL --retry 3 -o "$dir/$name.zip" \
    "https://github.com/leanprover/lean4/releases/download/v$version/$name.zip"
  python3 - "$dir/$name.zip" "$dir" <<'PY'
import os, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    for info in z.infolist():
        path, mode = os.path.join(sys.argv[2], info.filename), info.external_attr >> 16
        if mode & 0o170000 == 0o120000:  # a symbolic link
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.symlink(z.read(info).decode(), path)
        else:
            z.extract(info, sys.argv[2])
            if mode and not info.is_dir():
                os.chmod(path, mode & 0o777)
PY
  rm "${dir:?}/${name:?}.zip"
fi
"$dir/$name/bin/lean" --version >&2
echo "$dir/$name/bin"
