#!/usr/bin/env bash
set -euo pipefail

APP="VideoDownloader"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/dist/$APP"
APPDIR="$ROOT/dist/AppDir"

# 1. Собрать onedir, если ещё не собран.
if [ ! -x "$DIST/$APP" ]; then
  python build.py
fi

# 2. AppDir.
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
cp -r "$DIST"/* "$APPDIR/usr/bin/"

cp "$ROOT/icon.png" "$APPDIR/VideoDownloader.png"

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "$0")")"
export PATH="$HERE/usr/bin:$PATH"
exec "$HERE/usr/bin/VideoDownloader" "$@"
EOF
chmod +x "$APPDIR/AppRun"

cat > "$APPDIR/VideoDownloader.desktop" <<'EOF'
[Desktop Entry]
Name=Video Downloader
Exec=VideoDownloader
Icon=VideoDownloader
Type=Application
Categories=AudioVideo;
EOF

# 3. appimagetool.
TOOL="$ROOT/packaging/appimagetool"
if [ ! -x "$TOOL" ]; then
  wget -O "$TOOL" "https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"
  chmod +x "$TOOL"
fi
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$TOOL" "$APPDIR" "$ROOT/dist/$APP-x86_64.AppImage"
echo "AppImage: $ROOT/dist/$APP-x86_64.AppImage"
