# 保留和取回 / Retention and recovery

`holds.json` 是需要额外保护的素材 ID 数组。即使所有镜头都不再使用，仍要保留这些版本。解除保留需要核对原因、依赖和取回凭据。此处没有自动同步或远端副本。

`holds.json` lists extra material IDs to preserve even after all shots drop them. Review dependencies, retention reasons and recovery evidence before releasing a hold. This folder has no automatic sync or remote copy.

退役时，按包保存一份记录。 / For each retired package record the following.

| 字段 / Field | 要记录的内容 / What to keep |
| --- | --- |
| identity | 单元、版本、存档日期和保留原因 / Unit, version, date, reason |
| location | 存储位置、包名和确认回执，不含凭据密钥 / Location, package and receipt without secrets |
| files | 成员相对路径、逻辑字节、SHA-256 / Relative paths, logical bytes and hashes |
| requires | 仍需保留的共用原件、工具和依赖 / Shared inputs, tools and dependencies still needed |
| recovery | 在新目录恢复的步骤、抽检结果和限制 / Restore into a new folder, record checks and limits |
