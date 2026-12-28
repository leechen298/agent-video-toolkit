# 工程文件整理建议

[English](README.md) · 简体中文 · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

说说你想拍什么、喜欢怎样的画面。Agent 负责制作、检查和整理文件。你看试片、提修改意见，最后确认喜欢的版本。

沿用你习惯的做法，下面的目录只是参考。先做一集里的第一镜，短片用这一集就够了。故事往下走，需要时再加镜头或集数。

需要参考时，Agent 可以在本机查找 `agent-video-toolkit`。找不到时可询问位置，或建议经同意后克隆[公共工具库](https://github.com/leechen298/agent-video-toolkit)。不合适就用其他资源，无需下载或关联。

## 找到镜头，接着上次做

剪辑顺序变了也保留原镜号。在[工程登记表](Studio/project.json)中查完整编号，按 `path` 找到镜头。第一镜就在这里。

`Make/S01/EP001/Sequences/SQ010/Shots/SH0010/`

在镜头的 `Studio/status.json` 里，用 `feedback` 记一句下次能接着做的话。`selected` 只记确认采用的定稿。编号最大的版本可能还在试。

> SH0010 · 剪辑用的是 v001。下次看 `Processing/v002/Previews/first-look.html`，让最后一个动作多停一会儿，再对比两版。

## 分清原件、试片和定稿

- 共用原件放在 [Materials](Materials/README.md)。改过的素材另取编号、另存路径，让旧剪辑仍能找到原件。
- 可编辑文件放在 `Processing/v001/Build/`，试片放在 `Processing/v001/Previews/`。[返工](Rules/Revision.md)另开 `Processing/v002/`，保留上一版。
- 如果确认采用 `v001`，把成片、做法、输入版本和确认记录保存在 `Finished/v001/`。在单集的 `Editing/` 记清剪辑用了哪版镜头，每版成片分别导出到 `Delivery/`。

## 清理前先保护作品

成片另做备份。镜头剪掉了也保留原件、未完成的工作和历次定稿。只考虑清理闲置且能重建的缓存，如 `Cache/Proxies/` 中的代理文件。先查[其他引用和保留记录](Rules/Storage.md)，验证能恢复，获得授权后再删除。

只有使用检查、加镜头和演练恢复的[可选脚本](Tools/README.md)时，才需要遵循标准目录和[清单格式](FORMAT.zh-CN.md)。检查通过不代表定稿或获准删除。
