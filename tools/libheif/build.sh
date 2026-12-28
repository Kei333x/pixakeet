#!/bin/bash
# Runs inside the container (see Dockerfile). HEVC is decoded by libde265 (LGPL) and encoded by Kvazaar (BSD):
# x265, used by the pillow-heif wheels, is GPL and must stay out of the exe.
# Both libraries and the GCC runtime are linked statically into libheif.dll.
set -euo pipefail
export SOURCE_DATE_EPOCH=1735689600 # fixed: the same sources and compiler give the same file
host=x86_64-w64-mingw32
mkdir -p /work /out/licenses
for archive in /sources/*.tar.gz; do tar xf "$archive" -C /work; done
cd /work
common=(-DCMAKE_SYSTEM_NAME=Windows -DCMAKE_SYSTEM_PROCESSOR=x86_64
  -DCMAKE_C_COMPILER=$host-gcc -DCMAKE_CXX_COMPILER=$host-g++ -DCMAKE_RC_COMPILER=$host-windres
  -DCMAKE_FIND_ROOT_PATH=/deps -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=ONLY -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=ONLY
  -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY -DCMAKE_INSTALL_PREFIX=/deps -DCMAKE_BUILD_TYPE=Release
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5
  "-DCMAKE_C_FLAGS=-ffile-prefix-map=/work=." "-DCMAKE_CXX_FLAGS=-ffile-prefix-map=/work=. -DLIBDE265_STATIC_BUILD -DKVZ_STATIC_LIB")
export PKG_CONFIG_LIBDIR=/deps/lib/pkgconfig

cmake -S libde265-* -B de265 "${common[@]}" -DBUILD_SHARED_LIBS=OFF -DENABLE_SDL=OFF -DENABLE_DECODER=OFF -DENABLE_ENCODER=OFF
cmake --build de265 -j"$(nproc)" --target install

cmake -S kvazaar-* -B kvz "${common[@]}" -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTS=OFF -DBUILD_KVAZAAR_BINARY=OFF -DUSE_CRYPTO=OFF -DGIT_SUBMODULE=OFF
cmake --build kvz -j"$(nproc)" --target install

off=(X265 X264 UVG266 VVDEC VVENC DAV1D AOM_DECODER AOM_ENCODER SvtEnc RAV1E JPEG_DECODER JPEG_ENCODER
  OpenJPEG_DECODER OpenJPEG_ENCODER OPENJPH_ENCODER OpenH264_DECODER OpenH264_ENCODER FFMPEG_DECODER
  UNCOMPRESSED_CODEC HEADER_COMPRESSION LIBSHARPYUV EXAMPLES GDK_PIXBUF WEBCODECS)
cmake -S libheif-* -B heif "${common[@]}" -DBUILD_SHARED_LIBS=ON -DENABLE_PLUGIN_LOADING=OFF -DBUILD_TESTING=OFF \
  -DBUILD_DOCUMENTATION=OFF -DWITH_LIBDE265=ON -DWITH_KVAZAAR=ON $(printf -- "-DWITH_%s=OFF " "${off[@]}") "-DCMAKE_SHARED_LINKER_FLAGS=-static -s -Wl,--no-insert-timestamp" \
  2>&1 | tee /tmp/configure.log
cmake --build heif -j"$(nproc)" --target heif

cp "$(find heif -name 'libheif.dll' | head -1)" /out/libheif.dll
cp libheif-*/COPYING /out/licenses/libheif.txt
cp libde265-*/COPYING /out/licenses/libde265.txt
cp kvazaar-*/LICENSE /out/licenses/kvazaar.txt
cp /usr/share/doc/gcc-mingw-w64-base/copyright /out/licenses/gcc.txt
cp /usr/share/doc/mingw-w64-common/copyright /out/licenses/mingw-w64.txt
imports=$($host-objdump -p /out/libheif.dll | sed -n 's/.*DLL Name: //p' | sort -u)
echo "$imports" | tee /out/imports.txt
if grep -qiE 'x265|stdc|gcc_s|pthread|de265|kvazaar' <<< "$imports"; then echo "unexpected DLL dependency" >&2; exit 1; fi
