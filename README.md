# ak-tw-proxy-rules

明日方舟台服（繁中服）专用 Clash Meta 配置。

- 只代理台服相关域名：
  - `*.hg-cdn.com`（资源 CDN）
  - `*.gryphline.com` / `*.gryphline.net`（配置、登录、游戏服务器）
  - `*.txwy.tw`（台服官网）
  - `*.skport.com`
- 其他流量直连
- 节点来自你自己的机场订阅（`proxy-providers`）

## 使用

1. 编辑 `arknights-tw.yaml`，把 `proxy-providers.airport.url` 换成你的机场订阅链接
2. 提交后，在 Clash Meta 里添加订阅：

```
https://raw.githubusercontent.com/koishi1514/ak-tw-proxy-rules/main/arknights-tw.yaml
```

3. 选中该配置，模式选「规则」，开启 VPN

## 注意

- 本仓库是公开的，`url` 里的订阅链接会公开可见
- 如果不想暴露，可以用订阅转换服务包装，或者把仓库改为私有（Clash 订阅私有 raw 需要 token）
- 这个配置只用于台服更新/登录，平时可以切回你原来的配置
