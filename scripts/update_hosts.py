#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
update_hosts.py — 探测 ak-tw.hg-cdn.com 可用节点，生成 Clash Meta 配置

流程:
  1. version 接口取当前 resVersion
  2. 候选 IP = DoH 解析 + 已知 EdgeOne 候选
  3. 并发测速（下载 hot_update_list.json 前 1MB）
  4. 取最快的写入 arknights-tw.yaml 的 hosts 映射
  5. 规则：台服域名 DIRECT，MATCH,DIRECT
"""

import json
import os
import socket
import ssl
import sys
import threading
import time
import urllib.request

HOST = "ak-tw.hg-cdn.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "arknights-tw.yaml")
OUT_ALT = os.path.join(ROOT, "ak-tw.yaml")

VERSION_URL = "https://ak-conf-tw.gryphline.com/config/prod/official/Windows/version"
SAMPLE = 1048576          # 1 MiB
CONNECT_TIMEOUT = 3
READ_TIMEOUT = 5
MIN_KBPS = 200

CANDIDATES = [
    "43.168.156.21", "43.168.157.16", "43.152.14.107", "43.174.128.60",
    "43.174.102.54", "43.174.103.53", "43.174.127.245", "43.175.119.223",
    "43.146.23.113", "43.146.23.114", "43.168.117.36", "43.168.117.39", "43.168.117.43",
]

DOH = [
    "https://doh.pub/dns-query?name={}&type=A",
    "https://dns.alidns.com/resolve?name={}&type=A",
    "https://dns.google/resolve?name={}&type=A",
]


def log(msg):
    print(msg, flush=True)


def doh_ips():
    ips = []
    for tpl in DOH:
        try:
            req = urllib.request.Request(tpl.format(HOST), headers={
                "accept": "application/dns-json", "user-agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            for a in data.get("Answer", []):
                if a.get("type") == 1 and a.get("data"):
                    ips.append(a["data"])
        except Exception:
            pass
    try:
        for info in socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM):
            ips.append(info[4][0])
    except Exception:
        pass
    return list(dict.fromkeys(ips))


def res_version():
    req = urllib.request.Request(VERSION_URL, headers={"user-agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))["resVersion"]


def probe(ip, path):
    result = {"ip": ip, "status": None, "kbps": 0, "bytes": 0, "error": None}
    t0 = time.time()
    try:
        sock = socket.create_connection((ip, 443), timeout=CONNECT_TIMEOUT)
    except Exception as exc:
        result["error"] = "tcp {0}".format(exc)
        return result
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.set_alpn_protocols(["http/1.1"])
        tls = ctx.wrap_socket(sock, server_hostname=HOST)
    except Exception as exc:
        result["error"] = "tls {0}".format(exc)
        try:
            sock.close()
        except Exception:
            pass
        return result

    try:
        req = ("GET {0} HTTP/1.1\r\nHost: {1}\r\nUser-Agent: Mozilla/5.0\r\nAccept: */*\r\n"
               "Range: bytes=0-{2}\r\nConnection: close\r\n\r\n").format(path, HOST, SAMPLE - 1)
        tls.sendall(req.encode())
        data = b""
        deadline = time.time() + READ_TIMEOUT
        while b"\r\n\r\n" not in data and time.time() < deadline:
            chunk = tls.recv(8192)
            if not chunk:
                break
            data += chunk
        head, _, body = data.partition(b"\r\n\r\n")
        try:
            result["status"] = int(head.split(b" ")[1])
        except Exception:
            pass
        received = len(body)
        start = time.time()
        while received < SAMPLE and time.time() < deadline:
            chunk = tls.recv(min(65536, SAMPLE - received))
            if not chunk:
                break
            received += len(chunk)
        elapsed = max(time.time() - start, 0.001)
        result["bytes"] = received
        result["kbps"] = int(received / 1024 / elapsed)
        tls.close()
    except Exception as exc:
        result["error"] = "http {0}".format(exc)
        try:
            tls.close()
        except Exception:
            pass
    return result


def render(ip):
    return "\n".join([
        "# 自动生成 by scripts/update_hosts.py（hosts 段每 2 天更新，请勿手改）",
        "mixed-port: 7890",
        "allow-lan: false",
        "mode: rule",
        "proxies:",
        "  # 仅用于满足 Clash Meta for Android 等客户端至少需要一个代理的校验；规则全部 DIRECT，不会使用此占位节点",
        "  - name: unused-placeholder",
        "    type: http",
        "    server: 127.0.0.1",
        "    port: 1",
        "log-level: info",
        "ipv6: false",
        "",
        "dns:",
        "  enable: true",
        "  ipv6: false",
        "  enhanced-mode: fake-ip",
        "  fake-ip-range: 198.18.0.1/16",
        "  nameserver:",
        "    - 223.5.5.5",
        "    - 119.29.29.29",
        "  fallback:",
        "    - 8.8.8.8",
        "    - 1.1.1.1",
        "",
        "hosts:",
        "  '{0}': {1}".format(HOST, ip),
        "",
        "rules:",
        "  - DOMAIN-SUFFIX,hg-cdn.com,DIRECT",
        "  - DOMAIN-SUFFIX,gryphline.com,DIRECT",
        "  - DOMAIN-SUFFIX,gryphline.net,DIRECT",
        "  - DOMAIN-SUFFIX,txwy.tw,DIRECT",
        "  - DOMAIN-SUFFIX,skport.com,DIRECT",
        "  - MATCH,DIRECT",
        "",
    ])


def main():
    rv = res_version()
    path = "/assetbundle/official/Windows/assets/{0}/hot_update_list.json".format(rv)
    log("resVersion: {0}".format(rv))

    ips = list(dict.fromkeys(doh_ips() + CANDIDATES))
    log("candidates: {0}".format(len(ips)))

    results = {}
    lock = threading.Lock()

    def worker(ip):
        r = probe(ip, path)
        with lock:
            results[ip] = r

    threads = [threading.Thread(target=worker, args=(ip,)) for ip in ips]
    for t in threads:
        t.start()
    for t in threads:
        t.join(READ_TIMEOUT + CONNECT_TIMEOUT + 2)

    ordered = sorted(results.values(), key=lambda r: (
        0 if r["status"] in (200, 206) else 1,
        -r["kbps"],
        r["ip"],
    ))
    for r in ordered:
        log("  {0:<16} status={1} {2} KB/s {3}".format(
            r["ip"], r["status"], r["kbps"], r["error"] or ""))

    good = [r for r in ordered if r["status"] in (200, 206) and r["bytes"] >= 65536 and r["kbps"] >= MIN_KBPS]
    if not good:
        raise SystemExit("没有可用节点")

    best = good[0]
    log("selected: {0} ({1} KB/s)".format(best["ip"], best["kbps"]))

    content = render(best["ip"])
    changed = False
    for out in (OUT, OUT_ALT):
        if os.path.exists(out):
            old = open(out, "r", encoding="utf-8").read()
            if old == content:
                continue
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        log("written: {0}".format(out))
        changed = True
    if not changed:
        log("no change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
