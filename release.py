"""Refresh a signed FreeRDP 3.x release and reconcile its Fedora COPR build."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

SPEC = Path("freerdp-hw.spec")
KEY = Path("release-key.asc").resolve()
FINGERPRINT = "7703B333420E0AEF995EB4B3A49454A3FC909FD5"
PROJECT = "https://copr.fedorainfracloud.org"
BUILDS = PROJECT + "/api_3/build/list?ownername=zyhe16&projectname=freerdp-hw&packagename=freerdp-hw&limit=30"
LATEST = "https://api.github.com/repos/FreeRDP/FreeRDP/releases/latest"


def fetch(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(5)


def version(value):
    if not re.fullmatch(r"3\.\d{1,5}\.\d{1,5}", value):
        raise ValueError("Unexpected release series or tag")
    return tuple(map(int, value.split(".")))


def verified_hash(tag):
    version(tag)
    url = f"https://pub.freerdp.com/releases/freerdp-{tag}.tar.xz"
    archive = fetch(url)
    digest = hashlib.sha256(archive).hexdigest()
    if fetch(url + ".sha256").decode().split()[0] != digest:
        raise ValueError("Upstream checksum mismatch")
    with tempfile.TemporaryDirectory() as home:
        data = Path(home) / "source.tar.xz"
        sig = Path(home) / "source.asc"
        data.write_bytes(archive)
        sig.write_bytes(fetch(url + ".asc"))
        gpg = ["gpg", "--no-options", "--batch", "--homedir", home]
        subprocess.run(gpg + ["--import", str(KEY)], check=True)
        status = subprocess.check_output(gpg + ["--status-fd", "1", "--verify", str(sig), str(data)], text=True)
        if not any(line.startswith("[GNUPG:] VALIDSIG " + FINGERPRINT + " ") for line in status.splitlines()):
            raise ValueError("Unexpected upstream signer")
    return digest


def field(text, label):
    return re.search(r"^" + re.escape(label) + r" (\S+)$", text, re.M)[1]


def refresh():
    release = json.loads(fetch(LATEST))
    if release["draft"] or release["prerelease"]:
        raise ValueError("Stable releases only")
    tag = release["tag_name"]
    spec = SPEC.read_text()
    old = field(spec, "Version:")
    if version(tag) < version(old):
        raise ValueError("Refusing downgrade")
    digest = verified_hash(tag)
    previous = field(spec, "%global archive_sha256")
    if old == tag:
        if digest != previous:
            raise ValueError("Source changed without a release")
    else:
        spec = spec.replace("Version: " + old, "Version: " + tag).replace(previous, digest)
        spec = re.sub(r"^Release: \d+%", "Release: 1%", spec, flags=re.M)
        SPEC.write_text(spec)
    print("Verified FreeRDP", tag, digest)


def history():
    return json.loads(fetch(BUILDS))["items"]


def publish():
    spec = SPEC.read_text()
    target = field(spec, "Version:") + "-" + field(spec, "Release:").split("%")[0]
    existing = history()
    latest = max((b["id"] for b in existing), default=0)
    for build in existing:
        if build["state"] not in {"failed","canceled","skipped","succeeded"}:
            raise RuntimeError(f"Build {build['id']} in progress. Check again later.")
        if (build.get("source_package") or {}).get("version") == target:
            if build["state"] == "succeeded":
                print("Already published", target, build["id"])
                return
            if os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
                raise RuntimeError("Last attempt failed. Review logs before manually retrying.")
            break
    url = os.environ.get("COPR_WEBHOOK", "").strip()
    if not re.fullmatch(re.escape(PROJECT) + r"/webhooks/custom/278998/[a-zA-Z0-9_-]+/freerdp-hw/", url):
        raise ValueError("Set the project-specific COPR_WEBHOOK secret")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None
    try:
        opener = urllib.request.build_opener(NoRedirect)
        with opener.open(urllib.request.Request(url, data=b""), timeout=60) as resp:
            print("Requested build", target, "HTTP", resp.status, flush=True)
    except Exception:
        raise RuntimeError("COPR webhook request failed. Check project integration.") from None
    for _ in range(90):
        time.sleep(20)
        builds = [b for b in history() if b["id"] > latest]
        for build in builds:
            state = build["state"]
            print("COPR", build["id"], state, flush=True)
            if state in {"failed","skipped","canceled"}:
                raise RuntimeError("Check COPR build logs")
            if state == "succeeded" and build["source_package"]["version"] == target:
                print("Published", target)
                return
    raise TimeoutError("Check the COPR queue for " + target)


if __name__ == "__main__":
    {"refresh": refresh, "publish": publish}[sys.argv[1]]()
