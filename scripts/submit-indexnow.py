#!/usr/bin/env python3
"""Notify IndexNow only after the public deployment is verified."""
import json
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
BASE = "https://mimelchlo-logistics.pages.dev"
KEY = "c7e72f18a1404c8cac7b58c28e1fd261"
URLS = [BASE + "/", BASE + "/af/"]
def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as res:
        return res.read()
def main():
    if fetch(BASE + "/" + KEY + ".txt").decode().strip() != KEY:
        raise SystemExit("IndexNow key not deployed")
    root = ET.fromstring(fetch(BASE + "/sitemap.xml"))
    urls = {el.text for el in root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    if not set(URLS).issubset(urls):
        raise SystemExit("Public sitemap not deployed")
    for url in URLS:
        if b"index,follow,max-image-preview:large" not in fetch(url):
            raise SystemExit("Updated SEO page not deployed: " + url)
    data = json.dumps({"host": "mimelchlo-logistics.pages.dev", "key": KEY, "keyLocation": BASE + "/" + KEY + ".txt", "urlList": URLS}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data, headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as res:
        print("IndexNow response:", res.status, "(submission, not indexing confirmation)")
if __name__ == "__main__":
    main()
