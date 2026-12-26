#!/usr/bin/env bash
# Builds the packages for the computer it runs on into build/release. Needs Node.js 22.
#   macOS (with Xcode's command line tools): a .dmg for this kind of Mac
#   Linux (x86_64, with dpkg-deb and curl):  an .AppImage and a .deb
# Windows has its own script: packaging/windows/build.ps1
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
build=$root/build
release=$build/release
version=$(node -p "require('$root/frontend/package.json').version")
step() { printf '\n== %s\n' "$1"; }

# A complete Python that can be copied from one computer to another. To update it, take the new name and SHA-256 values from
# https://github.com/astral-sh/python-build-standalone/releases
python_from=https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18+20261215
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)
    triple=aarch64-apple-darwin; hash=d48c41b0e03bb060c3a87e18b00e4b1947671fb0286fa6c9066e1637f40c82c8
    macos=14.0; platforms="macosx_14_0_arm64"; kind=Mac-Apple-Silicon ;;
  Darwin-x86_64)
    triple=x86_64-apple-darwin; hash=f42a1c210e73a27dcbecb5bafc0ef6733b5d9f2606c73fc714ecef3e3428cfc0
    macos=13.0; platforms="macosx_13_0_x86_64"; kind=Mac-Intel ;;
  Linux-x86_64)
    triple=x86_64-unknown-linux-gnu; hash=ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7
    platforms="manylinux_2_28_x86_64 manylinux_2_27_x86_64 manylinux_2_26_x86_64 manylinux_2_24_x86_64 manylinux_2_17_x86_64 manylinux2014_x86_64 manylinux2010_x86_64 manylinux1_x86_64" ;;
  *) echo "There is no package for $(uname -sm) yet." >&2; exit 1 ;;
esac

fetch() { # address, SHA-256, file
  curl -fsSL --retry 3 -o "$3" "$1"
  if command -v sha256sum >/dev/null; then echo "$2  $3" | sha256sum -c --quiet; else echo "$2  $3" | shasum -a 256 -c --quiet; fi
}

step "Loomflow $version for $triple"
rm -rf "$build"
app=$build/loomflow
mkdir -p "$app/app/backend" "$app/app/frontend" "$release"

step "Interface"
(cd "$root/frontend" && npm ci --no-fund --no-audit --loglevel=error && npm run build)

step "Python"
fetch "$python_from-$triple-install_only_stripped.tar.gz" "$hash" "$build/python.tar.gz"
tar -xzf "$build/python.tar.gz" -C "$app"
python=$app/python/bin/python3
packages=$("$python" -c 'import site; print(site.getsitepackages()[0])')
# The oldest system named here can run the packages, whatever this computer has.
"$python" -s -m pip install --quiet --disable-pip-version-check --no-compile --only-binary=:all: $(printf -- '--platform %s ' $platforms) \
  --target "$packages" --upgrade -r "$root/backend/requirements.txt"
# Only for training one model on several graphics cards. It is several hundred megabytes.
rm -rf "$packages"/nvidia "$packages"/nvidia_nccl*

step "Program files"
# Only what is named here is shipped. Uploads, results and saved workflows in a working copy never are.
cp -R "$root/backend/app" "$root/backend/examples" "$root/backend/sandbox" "$root/backend/run.py" "$root/backend/desktop.py" "$app/app/backend/"
cp -R "$root/frontend/dist" "$app/app/frontend/"
cp "$root/LICENSE" "$app/LICENSE.txt"
find "$app" -name __pycache__ -type d -prune -exec rm -rf {} +
# Unchecked, because packing changes file times and the program folder can be read-only.
"$python" -s -m compileall -q -j 0 --invalidation-mode unchecked-hash "$app/python/lib/python3.13" "$app/app/backend" >/dev/null || true

if [ "$(uname -s)" = Darwin ]; then
  step "Loomflow.app"
  bundle=$build/dmg/Loomflow.app
  mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources"
  mv "$app"/* "$bundle/Contents/Resources/"
  sed -e "s/@VERSION@/$version/g" -e "s/@MACOS@/$macos/" "$root/packaging/macos/Info.plist" > "$bundle/Contents/Info.plist"
  swiftc -O -swift-version 5 -target "$(uname -m)-apple-macos$macos" -o "$bundle/Contents/MacOS/Loomflow" "$root/packaging/macos/Loomflow.swift"
  icons=$build/Loomflow.iconset
  mkdir "$icons"
  for size in 16 32 128 256 512; do
    sips -z $size $size "$root/packaging/macos/icon.png" --out "$icons/icon_${size}x$size.png" >/dev/null
    sips -z $((size * 2)) $((size * 2)) "$root/packaging/macos/icon.png" --out "$icons/icon_${size}x$size@2x.png" >/dev/null
  done
  iconutil -c icns -o "$bundle/Contents/Resources/Loomflow.icns" "$icons"
  cp "$root/packaging/linux/loomflow.png" "$bundle/Contents/Resources/logo.png"
  # Signed without a certificate. Macs with Apple chips refuse programs with no signature at all.
  codesign --force --sign - "$bundle"
  codesign --verify --strict "$bundle"

  step "Disk image"
  ln -s /Applications "$build/dmg/Applications"
  dmg=$release/Loomflow-$version-$kind.dmg
  # macOS sometimes still scans the new files, and then reports the disk as busy.
  for try in 1 2 3; do
    hdiutil create -quiet -volname Loomflow -srcfolder "$build/dmg" -fs HFS+ -format ULFO -ov "$dmg" && break
    [ $try -lt 3 ] || exit 1
    sleep 10
  done
else
  step "Launcher"
  cp "$root/packaging/linux/loomflow.py" "$root/packaging/linux/loomflow.png" "$app/"
  cat > "$app/loomflow" <<'END'
#!/bin/sh
here=$(dirname "$(readlink -f "$0")")
exec env -u PYTHONHOME -u PYTHONPATH "$here/python/bin/python3" -s -B "$here/loomflow.py" "$@"
END
  chmod 755 "$app/loomflow"

  step "AppImage"
  fetch https://github.com/AppImage/appimagetool/releases/download/1.9.0/appimagetool-x86_64.AppImage \
    46fdd785094c7f6e545b61afcfb0f3d98d8eab243f644b4b17698c01d06083d1 "$build/appimagetool"
  fetch https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 \
    2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d "$build/appimage-runtime"
  chmod +x "$build/appimagetool"
  dir=$build/Loomflow.AppDir
  cp -al "$app" "$dir"
  ln -s loomflow "$dir/AppRun"
  cp "$root/packaging/linux/loomflow.desktop" "$dir/"
  (cd "$build" && ARCH=x86_64 ./appimagetool --appimage-extract-and-run --no-appstream --runtime-file appimage-runtime "$dir" "$release/Loomflow-$version-Linux-x86_64.AppImage")

  step "Debian package"
  deb=$build/deb
  mkdir -p "$deb/DEBIAN" "$deb/opt" "$deb/usr/bin" "$deb/usr/share/applications" "$deb/usr/share/icons/hicolor/512x512/apps"
  cp -al "$app" "$deb/opt/loomflow"
  ln -s /opt/loomflow/loomflow "$deb/usr/bin/loomflow"
  cp "$root/packaging/linux/loomflow.desktop" "$deb/usr/share/applications/"
  cp "$root/packaging/linux/loomflow.png" "$deb/usr/share/icons/hicolor/512x512/apps/"
  cat > "$deb/DEBIAN/control" <<END
Package: loomflow
Version: $version
Architecture: amd64
Maintainer: Loomflow <noreply@github.com>
Homepage: https://github.com/cardchase/loomflow
Installed-Size: $(du -sk "$deb/opt" | cut -f1)
Depends: libc6 (>= 2.28)
Recommends: xdg-utils
Section: science
Priority: optional
Description: Build data workflows by connecting tools on a canvas
 Loomflow reads, cleans, joins, analyses and charts data on your own computer.
 It opens in your browser. Everything it needs is included.
END
  chmod -R u+rwX,go+rX,go-w "$deb"
  dpkg-deb --root-owner-group -Zxz --build "$deb" "$release/Loomflow-$version-Linux-amd64.deb"
fi

ls -lh "$release"
