"""Fetch public files by immutable GitHub commit."""
import base64
import json
import os
import urllib.request


def fetch(repo, rev, path):
    url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={rev}"
    request = urllib.request.Request(url)
    if token := os.environ.get("RAPHAEL_GITHUB_TOKEN"):
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as response:
        item = json.load(response)
    if item["type"] != "file" or item["encoding"] != "base64":
        raise ValueError(f"Unexpected GitHub response for {path}")
    data = base64.b64decode("".join(item["content"].split()), validate=True)
    if len(data) != item["size"]:
        raise ValueError(f"Incomplete download of {path}")
    return data
