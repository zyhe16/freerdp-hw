# freerdp-hw

An unofficial SDL3 client for Fedora 45 x86_64. This repository maintains the RPM recipe for [FreeRDP](https://github.com/FreeRDP/FreeRDP) with experimental FFmpeg hardware acceleration, libaom and dav1d. The client installs alongside Fedora’s FreeRDP. It uses system media libraries and drivers.

## Install from [COPR](https://copr.fedorainfracloud.org/coprs/zyhe16/freerdp-hw/)

```sh
sudo dnf copr enable zyhe16/freerdp-hw
sudo dnf install freerdp-hw
sdl-freerdp-hw /buildconfig
```

## Connect on Wayland

Replace HOST and USER with the remote host and username. Enter the password in the client.

```sh
SDL_VIDEO_DRIVER=wayland sdl-freerdp-hw /v:HOST /u:USER /gdi:hw /gfx:AVC420:on,AVC444:on +dynamic-resolution
```

Use `/gdi:sw` if you encounter display issues. The SDL3 client uses Wayland through SDL, even though the separate wlfreerdp client is disabled. GPU support depends on the negotiated codec, FFmpeg and your driver. Check video engine activity during motion to confirm actual offload.

## Maintenance

GitHub Actions checks the latest stable FreeRDP 3.x release daily and on manual runs. It downloads the official tarball, checks SHA-256 and verifies the detached signature against the pinned [release key](https://pub.freerdp.com/releases/akallabeth.asc) with fingerprint `7703B333420E0AEF995EB4B3A49454A3FC909FD5`. Unexpected keys, changed archives and new major releases require review.

The workflow updates only the spec, requests a build via the encrypted COPR_WEBHOOK secret and checks the result. The COPR package builds main using rpkg. Review [build logs](https://copr.fedorainfracloud.org/coprs/zyhe16/freerdp-hw/builds/) before manually retrying failures. Use normal DNF updates to receive releases. The workflow does not modify user machines.

FreeRDP source licensing is listed in the spec. This repository is independent of the upstream project and Fedora.
