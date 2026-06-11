# Local CI Bridge — 系统设计方案

## 背景与目标

本系统是一个运行在本地主机上的轻量守护进程，用于衔接 GitHub Copilot Coding Agent 与本地开发环境，形成一个自动化的"改代码 → 本地运行 → 反馈报错 → 自动修复"闭环。

### 解决的核心问题

GitHub Copilot Coding Agent 运行在云端，无法访问本地私有资源（私有数据库数据、.env 文件、SQLite 文件等）。本系统作为桥接层，在本地完成实际的应用构建与运行，并将结果反馈给 Agent。

---

## 整体工作流程

```
[守护进程轮询 GitHub API]
        ↓ 发现 Copilot 开的新 PR 或新提交
[拉取对应分支代码到本地]
        ↓
[注入本地私有配置文件（.env、SQLite 等）]
        ↓
[执行构建命令（如 mvn package）]
        ↓
[启动应用]
        ↓
[健康检查，等待应用就绪]
        ↓
[采集启动日志与运行日志]
        ↓
[将日志裁剪后通过 GitHub API post 为 PR 评论]
        ↓
[清理：停止应用、还原环境]
        ↓
[继续轮询，等待 Agent 的下一次提交]
```

---

## 功能需求

### 1. GitHub 轮询模块

- 使用 GitHub REST API 定时轮询，**不使用 Webhook**，不需要公网端口
- 轮询间隔可配置（建议默认 30 秒）
- 监听目标：指定仓库下，由 Copilot 开启的 draft PR（分支名以 `copilot/` 开头）
- 记录每个 PR 最近一次处理的 commit SHA，避免重复触发
- 使用 GitHub Personal Access Token 进行认证（写入配置文件，不硬编码）

需要调用的 GitHub API：
```
GET /repos/{owner}/{repo}/pulls?state=open
GET /repos/{owner}/{repo}/pulls/{pull_number}/commits
POST /repos/{owner}/{repo}/issues/{pull_number}/comments
```

### 2. 代码拉取模块

- 检测到新提交后，`git fetch` + `git checkout` 到对应分支和 commit
- 拉取前清理工作目录，确保没有上次遗留的脏文件
- 代码目录可配置，默认在系统工作目录下

### 3. 私有文件注入模块

- 在构建启动之前，将本地私有文件复制到项目对应位置
- 支持配置多个注入规则，格式为：`源路径 → 目标路径（相对于项目根目录）`
- 示例：
  ```
  /home/user/secrets/.env  →  .env
  /home/user/data/app.db   →  data/app.db
  ```
- 注入的文件对 Agent 完全不可见，不会进入 git

### 4. 构建与启动模块

- 执行可配置的构建命令，例如 `mvn package -DskipTests -B`
- 执行可配置的启动命令，例如 `java -jar target/app.jar`
- 启动命令在子进程中运行，stdout 和 stderr 全部捕获
- 支持配置启动超时时间（建议默认 120 秒）

### 5. 健康检查模块

- 应用启动后，定时轮询健康检查接口（如 `http://localhost:8080/actuator/health`）
- 健康检查通过后才进入日志采集阶段
- 若超时仍未通过，视为启动失败，将启动日志作为错误上报

### 6. 日志采集与裁剪模块

- 采集应用的 stdout/stderr 输出
- 日志裁剪规则（防止评论过长）：
  - 只保留 ERROR、WARN 级别日志
  - 超过字符上限时保留最后 N 行（上限可配置，建议 3000 字符）
  - 若无任何报错，输出"✅ 应用启动成功，无异常日志"

### 7. 结果上报模块

- 将裁剪后的日志通过 GitHub API post 为 PR 评论
- 评论格式包含：触发的 commit SHA、构建结果（成功/失败）、日志内容
- 评论模板示例：
  ```
  ## 🤖 本地 CI 运行结果

  **Commit**: `{sha}`
  **状态**: ❌ 启动失败 / ✅ 启动成功

  <details>
  <summary>日志详情</summary>

  ```
  {日志内容}
  ```

  </details>
  ```

### 8. 清理模块

- 上报完成后，终止应用进程
- 还原数据库到初始种子状态（执行可配置的清理 SQL 或脚本）
- 删除注入的私有文件（可选，按配置决定）

---

## 配置文件设计

使用单一配置文件（YAML 或 JSON），包含以下字段：

```yaml
github:
  token: "ghp_xxxxxxxxxxxx"       # GitHub Personal Access Token
  owner: "your-username"           # 仓库所有者
  repo: "your-repo-name"           # 仓库名
  poll_interval_seconds: 30        # 轮询间隔

project:
  repo_dir: "/home/user/ci-workspace"  # 本地工作目录

inject_files:
  - src: "/home/user/secrets/.env"
    dst: ".env"
  - src: "/home/user/data/app.db"
    dst: "data/app.db"

build:
  command: "mvn package -DskipTests -B"
  timeout_seconds: 180

start:
  command: "java -jar target/app.jar"
  timeout_seconds: 120

health_check:
  url: "http://localhost:8080/actuator/health"
  interval_seconds: 3
  max_retries: 40

log:
  max_chars: 3000

cleanup:
  reset_command: "mysql -u root -proot mydb < /home/user/seeds/reset.sql"
```

---

## 运行方式

- 以**后台守护进程**方式运行，开机自启
- 建议注册为系统服务：
  - Linux：`systemd` service
  - Windows：Windows Service 或 NSSM 托管
  - macOS：`launchd` plist
- 输出运行日志到本地日志文件，方便排查问题

---

## 技术约束与假设

- 不使用 Webhook，仅使用主动轮询
- 私有文件（.env、SQLite、数据库密码等）仅存在于本地，永远不进入 git
- Agent 开启的 PR 分支名格式为 `copilot/issue-{number}`，以此作为识别依据
- 本地已安装好运行时依赖（Java、Maven、MySQL、Redis 等），本系统不负责安装
- 同一时间只处理一个 PR 的一次部署，不并发
- 系统本身不修改任何代码，只负责运行和反馈

---

## 推荐实现语言

Python 或 Node.js 均可，核心依赖：
- HTTP 请求库（调用 GitHub API）
- 子进程管理（运行构建/启动命令并捕获输出）
- 定时任务
- YAML 配置解析
- 日志记录

整体代码量预估：500 ～ 800 行。
