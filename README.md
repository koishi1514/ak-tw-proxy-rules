# ak-tw-proxy-rules

明日方舟台服（繁中服）资源 CDN 的优选 IP 配置，供 Clash Meta 订阅。

脚本会探测 `ak-tw.hg-cdn.com` 的可用节点，把最快的 IP 写进 Clash 配置的 `hosts` 映射；
Clash 订阅本仓库的 raw 地址后，台服资源域名会直连这个优选 IP，**不需要机场或代理节点**。

## 订阅地址（Clash Meta）

```
https://raw.githubusercontent.com/koishi1514/ak-tw-proxy-rules/main/arknights-tw.yaml
```

导入后选中该配置，开启 VPN（TUN/系统代理）即可。

## 文件

```
├─ arknights-tw.yaml              自动生成（hosts 段由脚本更新）
├─ scripts/update_hosts.py        探测节点并生成配置
├─ .github/workflows/update-hosts.yml   每 2 天自动更新
└─ README.md
```

## 配置内容

- `hosts`：`ak-tw.hg-cdn.com` → 当前最快的 EdgeOne 节点 IP
- `rules`：台服相关域名（`hg-cdn.com` / `gryphline.com` / `gryphline.net` / `txwy.tw` / `skport.com`）→ `DIRECT`
- 其他流量 → `DIRECT`

## 自动更新

- GitHub Actions 每 2 天 UTC 04:00（北京 12:00）运行 `scripts/update_hosts.py`
- 也可以手动触发：
  - Actions 页面 → `update-hosts` → Run workflow
  - 或本机运行后提交：

```bash
python scripts/update_hosts.py
git add arknights-tw.yaml && git commit -m "update host" && git push
```

## 注意

- GitHub Actions 的测速在境外网络，选出的 IP 不一定是你所在网络最快的；如果发现慢，可在本机跑脚本后推送（建议多测几次）。
- 脚本只测 `ak-tw.hg-cdn.com` 的热更新清单下载速度，阈值 ≥200 KB/s。
- 节点质量会变化，候选池也会自动加入 DoH 解析出的新 IP。
- 需要 Clash Meta 的 `hosts` 生效：开启 TUN/系统代理；`fake-ip` 模式下 hosts 仍会优先匹配。
- 规则全部 DIRECT，不需要任何代理组/机场订阅。
