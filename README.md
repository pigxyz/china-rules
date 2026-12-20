# China Rules

中国大陆网站直连域名集。两个文件由同一份名单生成，分别保留精确匹配和域名后缀匹配。适用于 Surge 和使用 Mihomo 内核的客户端。

[Surge 域名集](https://raw.githubusercontent.com/pigxyz/china-rules/main/rule/Surge/China.list) · [Mihomo 域名集](https://raw.githubusercontent.com/pigxyz/china-rules/main/rule/Mihomo/China.list)

## Surge

在已有的规则区引用。业务例外放在它前面，地区 IP 规则与最终策略放在后面。

```ini
[Rule]
DOMAIN-SET,https://raw.githubusercontent.com/pigxyz/china-rules/main/rule/Surge/China.list,DIRECT,update-interval=86400
```

## Mihomo

把下列两部分合并到现有配置中。请保留原有例外规则和最终策略。

```yaml
rule-providers:
  ChinaDirect:
    type: http
    behavior: domain
    format: text
    url: https://raw.githubusercontent.com/pigxyz/china-rules/main/rule/Mihomo/China.list
    path: ./ruleset/pigxyz-china.list
    interval: 86400
rules:
  - RULE-SET,ChinaDirect,DIRECT
```

## 维护与边界

GitHub Actions 每天北京时间 06:30 计划检查上游，内容变化且验证通过后才提交。客户端按自己的更新时间拉取，离线、休眠和网络条件会影响实际时间。

运行 `python3 scripts/build.py` 可重新生成。构建会校验格式、数量、代表性站点和两版输出来源。与当前版本相比增删合计超过 3000 行时暂停发布，等待人工检查。来源下载失败时保留上一个版本。

保留 .cn 和中国的两个国际化顶级域名，排除其他整段顶级域名与若干共享 CDN 根域。部分海外服务在国内设有接入点，名单不能保证所有服务在各运营商上都可直连。对跨境业务有特定要求时，请优先设置专用规则。

## 来源与许可

- [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 的 accelerated-domains.china.conf，WTFPL v2。
- [Loyalsoldier/surge-rules](https://github.com/Loyalsoldier/surge-rules) 的 direct.txt，GPL v3。
- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 cn.list，GPL v3。
- [DustinWin/ruleset_geodata](https://github.com/DustinWin/ruleset_geodata) 的 cn.list，GPL v3。

源文件地址、SHA-256 和过滤后条数见 [sources.json](sources.json)。各项目可能共享上游。本站对原数据进行域名格式转换、合并、去重及过滤。各项目的许可文本保存在 [licenses](licenses)。本项目按 [GPL v3](LICENSE) 发布。
