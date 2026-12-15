#!/usr/bin/env bash
# Linux desktop build: frontend bundle → PyInstaller folder → .deb in dist/.
#   ./daedalus.sh package        (calls this)
# Builds for this machine's architecture only. Windows: .\daedalus.ps1 package.
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="$(grep -oP 'version="\K[0-9.]+' backend/app/main.py | head -1)"
ARCH="$(dpkg --print-architecture)"
VENV=desktop/.venv

# PyGObject compiles against these, and the window needs WebKitGTK at runtime.
NEED=(libgirepository-2.0-dev libcairo2-dev pkg-config gir1.2-webkit2-4.1)
missing=(); for p in "${NEED[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p"); done
if [ ${#missing[@]} -gt 0 ]; then
  echo "missing build packages: ${missing[*]}"
  echo "  sudo apt-get install -y ${missing[*]}"
  exit 1
fi

echo "── frontend"
(cd frontend && pnpm install --frozen-lockfile >/dev/null && pnpm build >/dev/null)

echo "── python ($VENV)"
[ -x "$VENV/bin/python" ] || python3.12 -m venv "$VENV" 2>/dev/null || python3 -m venv "$VENV"
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet -r desktop/requirements.txt

echo "── freeze"
"$VENV/bin/pyinstaller" desktop/daedalus.spec --noconfirm --log-level WARN \
  --distpath desktop/build/dist --workpath desktop/build/work

echo "── .deb"
STAGE="desktop/build/deb/daedalus_${VERSION}_${ARCH}"
rm -rf "$STAGE"
mkdir -p "$STAGE/DEBIAN" "$STAGE/opt" "$STAGE/usr/bin" \
  "$STAGE/usr/share/applications" "$STAGE/usr/share/icons/hicolor/scalable/apps"
cp -a desktop/build/dist/daedalus "$STAGE/opt/daedalus"
ln -s /opt/daedalus/daedalus "$STAGE/usr/bin/daedalus"
cp frontend/public/labyrinth.svg "$STAGE/usr/share/icons/hicolor/scalable/apps/daedalus.svg"
cat > "$STAGE/usr/share/applications/daedalus.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Daedalus
Comment=Local AI assistant for the CO2 sorption rig
Exec=/opt/daedalus/daedalus
Icon=daedalus
Categories=Science;Utility;
StartupWMClass=daedalus
EOF
# Python, the backend packages and the frontend are inside /opt/daedalus; only
# the system web view comes from apt. Ollama is separate (the app links to it).
cat > "$STAGE/DEBIAN/control" <<EOF
Package: daedalus
Version: $VERSION
Architecture: $ARCH
Maintainer: Daedalus <noreply@localhost>
Depends: gir1.2-webkit2-4.1, gir1.2-gtk-3.0, libgirepository-2.0-0
Recommends: bubblewrap
Section: science
Priority: optional
Description: Daedalus, a local AI assistant for the CO2 sorption rig
 Chat, documents and sensor data on this machine, answered by a local model
 through Ollama. Your data is kept in ~/.local/share/daedalus.
EOF
mkdir -p dist
dpkg-deb --build --root-owner-group "$STAGE" "dist/daedalus_${VERSION}_${ARCH}.deb" >/dev/null
echo "✓ dist/daedalus_${VERSION}_${ARCH}.deb  ($(du -h "dist/daedalus_${VERSION}_${ARCH}.deb" | cut -f1))"
echo "  install: sudo apt install ./dist/daedalus_${VERSION}_${ARCH}.deb"
