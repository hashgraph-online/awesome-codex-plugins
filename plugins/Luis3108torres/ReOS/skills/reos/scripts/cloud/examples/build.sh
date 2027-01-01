#!/bin/bash
set -euo pipefail
mkdir -p build/ios
for sdk in iphonesimulator iphoneos; do
  sysroot=$(xcrun --sdk "$sdk" --show-sdk-path)
  if [ "$sdk" = iphonesimulator ]; then platform=iPhoneSimulator; target=arm64-apple-ios17.0-simulator; else platform=iPhoneOS; target=arm64-apple-ios17.0; fi
  for app in Placar Lista; do
    root="build/$sdk/$app"
    dir="$root/Payload/$app.app"
    mkdir -p "$dir"
    xcrun --sdk "$sdk" swiftc -parse-as-library -target "$target" -sdk "$sysroot" -O "reos/$app.swift" -o "$dir/$app"
    python3 - "$dir" "$app" "$platform" <<'PY'
import plistlib,sys
directory,app,platform=sys.argv[1:]
with open(directory+'/Info.plist','wb') as f:
    plistlib.dump(dict(CFBundleName=app,CFBundleExecutable=app,CFBundleIdentifier='dev.reos.'+app.lower(),CFBundleShortVersionString='1.0',CFBundleVersion='1',CFBundlePackageType='APPL',CFBundleSupportedPlatforms=[platform],MinimumOSVersion='17.0',UIDeviceFamily=[1],LSRequiresIPhoneOS=True,UILaunchScreen={},UIApplicationSceneManifest={'UIApplicationSupportsMultipleScenes':False}),f)
PY
    codesign --force --sign - --timestamp=none "$dir"
    if [ "$sdk" = iphoneos ]; then (cd "$root" && zip -qr "../../ios/$app.ipa" Payload); fi
  done
done
curl --retry 2 --fail -Ls 'https://github.com/appium/ios-uicatalog/releases/download/v4.0.5/UIKitCatalog-iphonesimulator.zip' -o build/catalog.zip
echo '6708c9cbdf28bf69b45b10b2cfd53e98c998ad011315bb21b1815399f6a8387e  build/catalog.zip' | shasum -a 256 -c -
ditto -xk build/catalog.zip build/catalog
