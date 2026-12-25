[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# 逐帧审片

双击 [index.html](index.html) 或把这个文件复制到另一台设备。选择本机视频后，画面默认暂停。无需服务器、账号或安装。默认英文，可在菜单中切换，或在地址末尾添加 `?lang=zh`、`?lang=ja`。

## 试用

在仓库根目录用带 libvpx-vp9 的 FFmpeg 生成约三秒的静音样片。目标文件已存在时命令会停止。

```sh
mkdir -p output/review
ffmpeg -nostdin -n -v error -f lavfi -i testsrc2=size=640x360:rate=24000/1001 -frames:v 72 -an -c:v libvpx-vp9 -threads 2 -speed 4 -g 24 -pix_fmt yuv420p output/review/preview.webm
```

1. 打开 `output/review/preview.webm`，导入[示例意见](../../examples/video-review/review.json)。页面恢复 24000/1001 帧率，跳到首条意见所在的第 24 帧。
2. 退到第 23 帧。连续两次点下一镜，依次检查第 24、48 帧。输入 71 并点击定位，检查末帧。
3. 写一条意见，保存并导出 JSON。重新打开相同的剪辑版，导入刚才的文件，应能看到三条意见和三个镜头。导出不会修改视频。导入会替换当前记录，请先导出已有工作。

## 查看自己的剪辑

添加记录前，先将默认的 24 帧改为片源的恒定帧率并应用。在审片说明中简要标注版本。点击意见或镜头可跳转，已保存的条目可删除重建。修改暂存在内存中，关闭前务必导出。导出文件不包含视频、源文件名和路径。分享前检查自己填写的文本。

| 快捷键 | 操作 |
| --- | --- |
| ← / → | 前后移动一帧 |
| Shift + ← / → | 上一个或下一个镜头起点 |
| 空格 | 焦点离开按钮后播放或暂停 |
| N / M | 写意见或标记镜头 |
| Ctrl 或 ⌘ + Enter | 保存当前记录 |

使用播放快捷键前先退出输入框。帧号从 0 开始，总帧数按时长和帧率估算。目标时间指该帧起点，呈现时间取自浏览器报告的媒体时间戳，缺测时显示未报告。两者的差值无法测量显示器延迟。浏览器可能跳帧，也可能不支持某些编码。可变帧率或精确验收请另用解码器核对。

## 记录格式与检查

UTF-8 格式的 `avt-review/1` 文件上限为 2 MiB。记录包含说明、画幅、估算帧数、分数帧率，以及最多各 4,096 条镜头和意见。镜头起点严格递增，意见按帧排序。目标时间与呈现时间以秒计，缺测的呈现时间为 `null`。导入时核对画幅和估算帧数。相同规格仍可能对应不同版本，需人工确认。

Python 3.10 及以上可单独校验文件，无需读取视频。第一条命令按镜头汇总意见数量和时间统计，不输出意见正文。输入无效时退出码为 2。第二条运行解析测试。

```sh
python3 -B tools/video-review/review_notes.py examples/video-review/review.json --json
python3 -B examples/video-review/test_review.py -v
```
