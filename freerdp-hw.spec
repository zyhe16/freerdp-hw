%global debug_package %{nil}
%global archive_sha256 67fcd6a45d752fccfecdf098089ada262b448fd3bcede7da9d38219cf3f72313
Name: freerdp-hw
Version: 3.35.0
Release: 1%{?dist}
Summary: Standalone FreeRDP SDL3 client with FFmpeg hardware acceleration
License: Apache-2.0 AND HPND AND LGPL-2.1-or-later AND LicenseRef-Fedora-Public-Domain AND OFL-1.1
URL: https://www.freerdp.com/
Source0: https://pub.freerdp.com/releases/freerdp-%{version}.tar.xz
ExclusiveArch: x86_64
BuildRequires: gcc gcc-c++ cmake ninja-build make pkgconf-pkg-config redhat-rpm-config
BuildRequires: SDL3-devel SDL3_image-devel SDL3_ttf-devel wayland-devel wayland-protocols-devel libxkbcommon-devel
BuildRequires: openssl-devel krb5-devel libicu-devel systemd-devel libusb1-devel pulseaudio-libs-devel
BuildRequires: libX11-devel libXext-devel libva-devel json-c-devel zlib-devel libxml2-devel cairo-devel
BuildRequires: libavcodec-free-devel libavutil-free-devel libswscale-free-devel libswresample-free-devel
BuildRequires: libavdevice-free-devel libavformat-free-devel libavfilter-free-devel
BuildRequires: binutils coreutils libaom-devel libdav1d-devel
%description
SDL3 client with the experimental FFmpeg hardware backend. Uses the system
FFmpeg libraries and installed GPU drivers. Codec support depends on both
endpoints. Coexists with the distribution client.

%prep
echo "%{archive_sha256}  %{SOURCE0}" | sha256sum -c -
%setup -q -n freerdp-%{version}

%build
%set_build_flags
cmake -S . -B build -G Ninja -DCMAKE_SKIP_RPATH=ON -DWITH_GFX_AV1=ON -DWITH_AOM=ON -DWITH_DAV1D=ON \
  -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SHARED_LIBS=OFF \
  -DBUILD_TESTING=OFF \
  -DWITH_SERVER=OFF \
  -DWITH_SERVER_INTERFACE=OFF \
  -DWITH_X11=OFF \
  -DWITH_WAYLAND=OFF \
  -DWITH_CLIENT_SDL=ON \
  -DWITH_CLIENT_SDL3=ON \
  -DWITH_FFMPEG=ON \
  -DWITH_VIDEO_FFMPEG=ON \
  -DWITH_FFMPEG_HWACCEL=ON \
  -DWITH_DSP_FFMPEG=ON \
  -DWITH_SWSCALE=ON \
  -DWITH_OPENH264=OFF \
  -DWITH_PULSE=ON \
  -DWITH_ALSA=OFF \
  -DWITH_MANPAGES=OFF \
  -DWITH_CUPS=OFF \
  -DWITH_PCSC=OFF \
  -DWITH_FUSE=OFF \
  -DWITH_PKCS11=OFF \
  -DWITH_SAMPLE=OFF \
  -DWITH_QT_AAD_AUTH_HELPER=OFF \
  -DWITH_INTERNAL_MD4=ON \
  -DWITH_INTERNAL_MD5=ON \
  -DWITH_INTERNAL_RC4=ON \
  -DWITH_OSS=OFF \
  -DWITH_SDL_IMAGE_DIALOGS=ON \
  -DWITH_URIPARSER=OFF \
  -DWITH_AAD=OFF \
  -DWITH_SMARTCARD_EMULATE=OFF
cmake --build build --parallel %{_smp_build_ncpus} --target sdl-freerdp

%install
install -Dm755 build/client/SDL/SDL3/sdl-freerdp %{buildroot}%{_bindir}/sdl-freerdp-hw

%check
b=%{buildroot}%{_bindir}/sdl-freerdp-hw
SDL_VIDEO_DRIVER=dummy "$b" /buildconfig > flags.log 2>&1
for flag in FFMPEG FFMPEG_HWACCEL VIDEO_FFMPEG GFX_H264 PULSE CLIENT_SDL3 GFX_AV1 AOM DAV1D; do
    grep -qw "WITH_${flag}=ON" flags.log
done
grep -qw "WITH_FFMPEG_HWACCEL_AVAILABLE=1" flags.log
if readelf -d "$b" | grep -Eq 'RUNPATH|RPATH'; then exit 1; fi

%files
%license LICENSE
%{_bindir}/sdl-freerdp-hw
