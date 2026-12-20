#!/usr/bin/env sh
# Build a standalone Voltmaze folder and zip it for itch.io.
# Usage: ./packaging/build.sh     (run from the repository root)
set -eu

PY=${PY:-.venv/bin/python}
NAME=voltmaze
OS=$(uname -s | tr '[:upper:]' '[:lower:]')

rm -rf build dist
"$PY" -m PyInstaller --noconfirm --clean "$NAME.spec"

cp config.json dist/$NAME/
cp packaging/PLAYING.txt dist/$NAME/
cp packaging/itch.toml dist/$NAME/.itch.toml

(cd dist && "$OLDPWD/$PY" -c "import shutil; shutil.make_archive('$NAME-$OS', 'zip', '$NAME')")
echo "Package ready: dist/$NAME-$OS.zip"
echo "Upload with: butler push dist/$NAME USER/$NAME:$OS"
