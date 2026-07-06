# LLaMA CPU 本地推理模型服务

这是一个开箱即用的本地大语言模型（LLM）推理服务部署模板。基于 `llama.cpp` 和 Docker Compose 构建，专为**纯 CPU 环境**优化。

本项目已经配置好了国内镜像站加速，克隆后只需一行命令即可自动下载模型并启动一个与 OpenAI API 完全兼容的本地服务。

## 仓库文件结构

```text
.
├── docker-compose.yml     # Docker 编排文件
├── .env.example           # 环境变量配置模板
└── example_data.json      # 用于 cURL 快速测试的 JSON 数据文件
```

---

## 快速开始

### 步骤 1：克隆仓库
打开终端，克隆本项目到本地并进入目录：
```bash
git clone <你的 GitHub 仓库地址>
cd <仓库目录名>
```

### 步骤 2：生成配置文件
从模板复制一份 `.env` 配置文件：
```bash
cp .env.example .env
```
*提示：默认配置下，服务会自动下载并运行 Qwen2.5-7B 量化版模型。如果你需要调整 CPU 线程数（建议设置为物理核心数）或上下文长度，可以打开 `.env` 进行修改。*

### 步骤 3：新建models文件夹

```bash
mkdir models
```

### 步骤 4：一键启动服务
执行以下命令，在后台构建并启动推理服务：
```bash
docker compose up -d
```
*服务首次启动时，容器会自动通过国内镜像站断点续传下载模型（大小约 4.7G）。*

### 步骤 5：查看运行日志
你可以通过以下命令查看模型的下载进度以及初始化状态：
```bash
docker logs -f llama-cpu-service
```
当看到日志输出 `HTTP server listening` 或类似字样时，说明服务已成功启动！

---

## 接口验证 (cURL 测试)

本仓库内置了 `example_data.json` 文件。当服务启动后，直接运行以下命令即可读取该文件并发送测试请求：

MacOS以及Linux:
```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d "@example_data.json"
``` 

Windows:
```powershell
curl http://localhost:8080/v1/chat/completions -H "Content-Type: application/json" -d "@example_data.json"
``` 

---

## 🔄 模型切换与热插拔

如果你想尝试其他大模型（如 LLaMA3、Mistral 等）：
1. 去 Hugging Face 寻找你需要的 `.gguf` 格式模型。
2. 修改 `.env` 文件中的 `HF_REPO` 和 `HF_FILE` 变量。
3. 再次执行 `docker compose up -d`。
4. Docker Compose 会自动重启容器并下载新模型。旧模型将安全的保存在本地的 `models/` 缓存目录中，方便以后秒级切回。