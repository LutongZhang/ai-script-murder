# 服务器部署

服务器：`lutong.zhang@10.37.126.253`

项目目录：`/home/lutong.zhang/ai-script-murder`（实际位于 `/data00/home/lutong.zhang/ai-script-murder`）

访问地址：<http://10.37.126.253:8000>

后端使用 `/usr/local/bin/python3.13`，同时提供构建后的前端与 API。AI 使用该账号已登录的 `~/.local/bin/traex` 和 `Doubao-Seed-2.1-Turbo`，无需额外 API Key。

## 依赖

运行后端需要 Python 3.10 以上，以及可用的 `sqlite3`、`hashlib.scrypt` 和已登录的 traex。前端在本地构建后同步到服务器，无需服务器运行 Node 服务。

```bash
/usr/local/bin/python3.13 -c 'import sqlite3, hashlib; print(sqlite3.sqlite_version); print(len(hashlib.scrypt(b"check", salt=b"salt", n=16384, r=8, p=1, dklen=32)))'
~/.local/bin/traex login status
```

该服务器的 SQLite 和开发库为 `3.27.2`。原有 Python `3.13.5` 缺少 `_sqlite3`，已从官方同版本源码编译并安装到 `/usr/local/lib/python3.13/lib-dynload/`。源码和编译日志保留在项目 `.deploy/build/`。

## 安装与启动

项目同步完成后，在服务器上以 `lutong.zhang` 执行：

```bash
cd /home/lutong.zhang/ai-script-murder
mkdir -p ~/.config/systemd/user
install -m 644 deploy/ai-script-murder.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now ai-script-murder.service
```

该账号已启用 systemd linger，退出 SSH 后服务继续运行，并随服务器启动。unit 使用 `%h` 定位账号目录；可在 `.deploy/service.env` 中覆盖端口、模型或数据目录，修改后重启服务。

## 查看与维护

```bash
systemctl --user status ai-script-murder.service
sudo journalctl _SYSTEMD_USER_UNIT=ai-script-murder.service _UID=$(id -u) -n 100 --no-pager
sudo journalctl _SYSTEMD_USER_UNIT=ai-script-murder.service _UID=$(id -u) -f
systemctl --user restart ai-script-murder.service
systemctl --user stop ai-script-murder.service
```

该服务器的普通账号不能直接读取 journal，日志命令使用该账号已有的 sudo 权限。

## 数据与更新

账号、登录会话、各账号的剧本进度和私聊记录保存在：

```text
/home/lutong.zhang/ai-script-murder/backend/runtime/accounts.sqlite3
```

游客也有独立数据库存档，通过浏览器 Cookie 识别身份；原地注册后保留同一用户的进度。游客清除 Cookie 后无法重新登录找回身份，建议注册账号。

更新代码时保留 `backend/runtime/`，不要同步本地数据库覆盖服务器。现有代码的部署前备份位于 `.deploy/backups/before-deploy-*.tar.gz`。

在本地项目目录构建并同步：

```bash
npm --prefix frontend run build
rsync -az --exclude=node_modules --exclude=runtime --exclude=__pycache__ \
  backend frontend deploy docs README.md .env.example .gitignore \
  lutong.zhang@10.37.126.253:/home/lutong.zhang/ai-script-murder/
ssh lutong.zhang@10.37.126.253 \
  'systemctl --user restart ai-script-murder.service'
```

需要在线备份数据库时，使用 SQLite 的备份命令以获取一致的数据：

```bash
cd /home/lutong.zhang/ai-script-murder
mkdir -p .deploy/backups
sqlite3 backend/runtime/accounts.sqlite3 \
  ".backup '.deploy/backups/accounts-$(date +%Y%m%d-%H%M%S).sqlite3'"
```
