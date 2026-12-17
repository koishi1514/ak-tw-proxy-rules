# ak-tw-proxy-rules

明日方舟台服（繁中服）资源 CDN 的优选 IP 配置（Clash Meta 订阅）。

脚本在本机探测 `ak-tw.hg-cdn.com` 的可用节点，把最快的 IP 写进配置的 `hosts` 映射，
Clash 订阅 GitHub raw 后，台服资源域名直连这个优选 IP。**不需要机场或代理节点。**

## 订阅地址（Clash Meta）

```
https://raw.githubusercontent.com/koishi1514/ak-tw-proxy-rules/main/arknights-tw.yaml
```

## 文件

```
├─ arknights-tw.yaml        自动生成（hosts 段由脚本更新）
├─ scripts/update_hosts.py  探测节点 + 生成配置
├─ update.cmd               一键运行脚本并 push
└─ README.md
```

## 本地更新（推荐流程）

```bash
python scripts/update_hosts.py
git add arknights-tw.yaml
git commit -m "update ak-tw cdn host"
git push
```

或者直接双击 `update.cmd`（自动完成上面几步）。

建议每 1–2 天、或感觉台服更新慢时运行一次。

## 脚本做了什么

1. 请求 `ak-conf-tw.gryphline.com` 的 version 接口拿当前 `resVersion`
2. 候选 IP = DoH（doh.pub / alidns / dns.google）+ 系统解析 + 已知 EdgeOne 候选
3. 并发测速：下载 `hot_update_list.json` 前 1MB，超时 3s，阈值 200 KB/s
4. 最快的 IP 写入 `arknights-tw.yaml` 的 `hosts`

## 配置内容

- `hosts`：`ak-tw.hg-cdn.com` → 当前最快的 EdgeOne 节点 IP
- `rules`：台服相关域名（`hg-cdn.com` / `gryphline.com` / `gryphline.net` / `txwy.tw` / `skport.com`）→ `DIRECT`
- 其他流量 → `DIRECT`

## 注意

- 测速是在**本机网络**下做的，换网络（Wi-Fi/热点）后结果可能不同，建议重跑。
- Clash 的 `hosts` 生效需要开启 TUN / 系统代理（让游戏流量经过 Clash）；`fake-ip` 模式下 hosts 仍优先匹配。
- 规则全部 DIRECT，不需要任何代理组/机场。
- 如果想自动定时跑，可用 Windows 计划任务每 2 天执行一次 `update.cmd`（需要本机登录状态下有 git 推送权限）。
