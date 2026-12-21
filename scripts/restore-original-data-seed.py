#!/usr/bin/env python3
"""Restore just the verified initial Data seed from the original Actions artifact."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import time
import urllib.error
import urllib.request
import zipfile

ARTIFACT_ID = 17406746805
ARTIFACT_BYTES = 14045931739
SEED_BYTES = 21844128
SEED_SHA = "b3ff89fdcbccf47d981079975582d57ca5571b6b030c18e44cbd4d5e99b28bc2"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def artifact_url():
    repository = os.environ["GITHUB_REPOSITORY"]
    endpoint = f"https://api.github.com/repos/{repository}/actions/artifacts/{ARTIFACT_ID}/zip"
    request = urllib.request.Request(endpoint, headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "Accept": "application/vnd.github+json",
    })
    try:
        urllib.request.build_opener(NoRedirect()).open(request, timeout=30)
    except urllib.error.HTTPError as error:
        if error.code == 302:
            return error.headers["Location"]
        raise RuntimeError(f"Artifact API returned {error.code}") from None
    raise RuntimeError("Artifact API did not return a signed download URL")

class RemoteZip(io.RawIOBase):
    def __init__(self):
        self.position = 0
        self.url = artifact_url()

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: ARTIFACT_BYTES}[whence]
        self.position = base + offset
        if self.position < 0:
            raise ValueError("Invalid zip offset")
        return self.position

    def read(self, size=-1):
        remaining = max(0, ARTIFACT_BYTES - self.position)
        size = remaining if size < 0 else min(size, remaining)
        if size == 0:
            return b""
        if size > 64 * 1024 * 1024:
            raise RuntimeError("Unexpected large ZIP range")
        start, end = self.position, self.position + size - 1
        for attempt in range(4):
            try:
                # A separate request deliberately carries no GitHub authorization header.
                request = urllib.request.Request(self.url, headers={"Range": f"bytes={start}-{end}"})
                with urllib.request.urlopen(request, timeout=90) as response:
                    if response.status != 206 or response.headers.get("Content-Range") != f"bytes {start}-{end}/{ARTIFACT_BYTES}":
                        raise RuntimeError("Invalid artifact range")
                    data = response.read(size + 1)
                if len(data) != size:
                    raise RuntimeError("Incomplete artifact range")
                self.position += size
                return data
            except (urllib.error.URLError, OSError, RuntimeError):
                if attempt == 3:
                    raise RuntimeError("Artifact range could not be retrieved") from None
                self.url = artifact_url()
                time.sleep(2 ** attempt)

def valid(path):
    return path.is_file() and path.stat().st_size == SEED_BYTES and hashlib.sha256(path.read_bytes()).hexdigest() == SEED_SHA

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    if valid(args.target):
        print("Verified original installation seed in cache.")
        return
    args.target.parent.mkdir(parents=True, exist_ok=True)
    with RemoteZip() as source, zipfile.ZipFile(source) as archive:
        members = [info for info in archive.infolist() if info.filename == "data.dbr"]
        if len(members) != 1 or members[0].file_size != SEED_BYTES:
            raise RuntimeError("Original seed member does not match")
        data = archive.read(members[0])
    if hashlib.sha256(data).hexdigest() != SEED_SHA:
        raise RuntimeError("Original Data seed SHA-256 mismatch")
    temp = args.target.with_suffix(".dbr.part")
    temp.write_bytes(data)
    temp.replace(args.target)
    print("Restored and verified original installation seed.")

if __name__ == "__main__":
    main()
