# 华为云安全组防呆自控引擎 (HuaweiCloud SG Manager)

这是一个专为在群晖 (Synology) NAS 集成部署而设计的微型防火墙安全组管控服务。

它提供了一组本地的轻量级自动化 API，允许我们通过调用 `/api/sg/on` 来开启所需服务的云端防火墙放通规则（目前如 RustDesk、EasyTier 等互联需求）。更重要的是，它**自带了一个 1 小时的自动关闭倒计时引擎**。开启后，即使您忘记了去关闭这些高危端口，它也会替您自动抹除安全组里刚才放通的入方向规则，最大程度防止“忘关防火墙”导致的长效网络后门漏洞。

---

## 🚀 部署指南 (针对 Synology NAS)

本服务基于 Docker 部署以确保运行环境稳定和极低资源开销。
您可以选择通过 Docker Compose 一键拉起或通过群晖控制面板导入。

### 目录文件说明
- `app.py`: Web API 主程序
- `manage_sg.py`: 核心与华为云 SDK VPC 操作交互的脚本
- `config.json`: **[您的核心配置站]** 所有的开放端口策略都在这里！
- `.env`: **[非常重要]** 这里放置了直接控制您华为账号的安全验证及云鉴权的密钥。
- `docker-compose.yml`: 用于 Docker 配置统筹的执行脚本。
- `hwcloud-sg-manager.tar`: (之前导出的) Docker 镜像离线包。

### 方法A: 使用 NAS 中的 Container Manager (图形化导入)

1. 通过 File Station 将所有的文件（包括 `.env`、`config.json`和 `.tar` 包）上传到 NAS 某个共享文件夹 (例如 `/volume1/docker/sg_manager/`)。
2. 打开群晖的 **Container Manager** (或者老版本的 Docker 界面)。
3. 在左侧菜单点击“映像(Image)”，并在上方选择 **新增 -> 从文件添加(Import)**，然后选择你刚上传的 `hwcloud-sg-manager.tar` 文件。
4. 在左侧菜单点击“项目(Project)”，点击 **新增**。
   - **项目名称**: 输入 `hwcloud-sg-manager`
   - **路径**: 选中你存放 `docker-compose.yml` 等文件的那个目录。
   - **来源**: 选择 `创建 docker-compose.yml` 或直指该路径的现成文件。
5. 点击完成，系统将自动读取所有的设定映射并一键启动。

### 方法B: SSH / 命令行部署

通过终端 SSH 登入至群晖 NAS。依次执行以下命令：
```sh
cd /volume1/docker/sg_manager/  # 进入您的上传目录
docker load -i hwcloud-sg-manager.tar # (如果尚未 build 镜像则先加载镜像)
docker-compose up -d            # 在后台拉起服务
```

---

## ⚙️ 核心配置修改

所有的管理都已解耦至配置文件。如果不符合现状，请在文件中按要求调整即可生效：

### 1. 云端凭证 (`.env`)
您必须在此处填写华为云子账户的 AK / SK。同时指明所要挂接及操作的目标安全组 ID（不是服务器的 ECS ID）：
```env
AK=此处填您的子账号_AK
SK=此处填您的子账号_SK
TARGET_SG_ID=ce2c1c89-44c8-4f9f-a106-4c68e8de3c47
```

### 2. 行为首选项 (`docker-compose.yml`)
在这个文件中，您可以更改以下两个主要属性：
- **`AUTO_OFF_DELAY`**: 自动阻断关闭触发的延迟时间（单位秒）。默认是 `3600` 即 1 小时。您可以根据需求随意改长。
- **`API_TOKEN`**: 请求这套 API 所需要的安全 Header。请修改为您自己指定的密码。

### 3. 放通规则控制 (`config.json`)
默认已经整理为了非常纯净的两条规则。如要在未来支持别的高风险应用放行，直接添加至 `rules` 数组内即可：
```json
{
    "desc": "您的新APP规则",
    "protocol": "tcp",
    "multiport": "8080-8090,9000"
}
```

---

## 🔌 API 接口与调用测试

成功部署并跑起来后，服务将会开放于您 NAS 局域网 IP 指定的 `30032` 端口（如果您没有修改映射的话）。外部请求必须带上 Header 头 `X-API-Token: <您设置的Token>` 才会被处理。

### 开启所需安全组规则（带定时自动焚毁）
*注：重复多次请求这个接口，会重新刷新关闭倒计时钟。*
```bash
curl -X POST -H "X-API-Token: my-secret-token" http://<您NAS的IP>:30032/api/sg/on
```

### 提前手动关闭安全组规则
*注：会一并注销掉挂在后台进行等待的关断倒计时线程*
```bash
curl -X POST -H "X-API-Token: my-secret-token" http://<您NAS的IP>:30032/api/sg/off
```

### 查询现行生效状态
```bash
curl -H "X-API-Token: my-secret-token" http://<您NAS的IP>:30032/api/sg/status
```
