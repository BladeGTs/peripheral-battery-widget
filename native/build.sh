#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
set -eu
out=${1:?Usage: native/build.sh OUTPUT_DIRECTORY}
src=$(dirname "$0")/BatteryProcess.cpp
build=$(mktemp -d)
trap 'rm -f "$build/BatteryProcess.moc" "$build/libbatteryprocess.so"; rmdir "$build"' EXIT

flags=$(pkg-config --cflags Qt5Qml Qt5Core)
libs=$(pkg-config --libs Qt5Qml Qt5Core)
moc $flags "$src" -o "$build/BatteryProcess.moc"
g++ -std=c++17 -fPIC -shared -O2 -Wall -Wextra -Wl,-z,defs \
    $flags -I"$build" "$src" -o "$build/libbatteryprocess.so" $libs
mkdir -p "$out"
install -m 755 "$build/libbatteryprocess.so" "$out/libbatteryprocess.so"
printf 'plugin batteryprocess\n' > "$out/qmldir"
