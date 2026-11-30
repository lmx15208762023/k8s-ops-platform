# 云原生容器化运维平台

> 一个基于 Kubernetes 的个人运维实战项目：从编写 Dockerfile 开始，完成应用容器化、K8s 声明式编排、Helm 模板化部署、Prometheus + Grafana 监控，以及 GitHub Actions 自动构建推送镜像的完整闭环。全流程在 2 核 3G 的单节点 VM 上落地，命令可照着复现。

---

## ✨ 项目亮点

- **完整 CI/CD 闭环**：代码 `push` → GitHub Actions 自动构建镜像 → 推送 GHCR → Helm 升级 → 服务输出新版本，端到端验证通过。
- **声明式部署**：所有 K8s 资源用 YAML 描述，Helm Chart 模板化，副本数与镜像版本一条命令切换。
- **生产级可观测性**：Prometheus 采集指标，Grafana 可视化，Pod 异常可主动发现。
- **故障自愈**：Deployment 管理多副本 Pod，单实例异常时自动拉起，服务不中断。
- **低资源落地**：针对 2 核 3G 的受限环境选型（k3s 而非 minikube，独立监控而非 kube-prometheus-stack），真实可复现。

---

## 🏗️ 架构图

```mermaid
flowchart LR
    Dev[开发者 push 代码] --> GA[GitHub Actions 流水线]
    GA -->|构建并推送镜像| GHCR[(GHCR 镜像仓库)]
    GHCR -->|拉取镜像| K3s[k3s 单节点集群]
    K3s --> Deploy[Deployment · 2 副本]
    K3s --> Svc[Service · NodePort]
    Deploy --> App[Flask 应用 v2]
    Svc --> App
    K3s --> Prom[Prometheus]
    Prom --> Graf[Grafana 可视化面板]
```

---

## 🛠️ 技术栈

| 层次 | 技术 | 说明 |
|------|------|------|
| 应用 | Python / Flask | 返回版本号与 Pod 主机名，便于验证自愈与发布 |
| 容器 | Docker / Dockerfile | 多阶段构建，非 root 用户运行 |
| 编排 | Kubernetes（k3s） | 单节点集群，Deployment / Service / ConfigMap / HPA |
| 包管理 | Helm 3 | 自定义 Chart，values.yaml 管理配置 |
| 镜像仓库 | GHCR（GitHub Container Registry） | 与 GitHub Actions 原生集成 |
| CI/CD | GitHub Actions | push 触发自动构建并推送镜像 |
| 监控 | Prometheus + Grafana | 指标采集与可视化，NodePort 暴露 |

---

## 📁 目录结构

```
k8s-ops-platform/
├── app.py                      # Flask 应用（返回版本与 Pod 名）
├── requirements.txt           # Python 依赖
├── Dockerfile                 # 镜像构建
├── k8s/                        # 声明式资源清单
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── configmap.yaml
│   └── hpa.yaml
├── ops-chart/                  # Helm Chart
│   ├── Chart.yaml
│   ├── values.yaml
│   └── templates/
│       ├── deployment.yaml
│       └── service.yaml
├── monitoring/                 # Prometheus / Grafana 部署清单
│   ├── prometheus.yaml
│   └── grafana.yaml
├── docs/images/                # 验证截图
└── .github/workflows/ci.yml    # CI 流水线
```

---

## 🚀 快速开始（可复现）

### 1. 环境准备

```bash
# 安装 Docker（Ubuntu）
sudo apt update && sudo apt install -y docker.io
sudo usermod -aG docker $USER   # 重新登录后生效

# 国内镜像加速：/etc/docker/daemon.json
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<'EOF'
{"registry-mirrors":["https://docker.1ms.run","https://docker.m.daocloud.io"]}
EOF
sudo systemctl restart docker

# 安装 k3s（含 kubectl）
curl -sfL https://rancher-mirror.rancher.cn/k3s/k3s-install.sh | INSTALL_K3S_MIRROR=cn sh -
```

### 2. 构建镜像并导入集群

```bash
git clone https://github.com/lmx15208762023/k8s-ops-platform.git
cd k8s-ops-platform

docker build -t ghcr.io/lmx15208762023/k8s-ops-app:latest .
docker save ghcr.io/lmx15208762023/k8s-ops-app:latest -o /tmp/app.tar
sudo k3s ctr images import /tmp/app.tar
```

> 国内网络直连 Docker Hub 不稳定，可先构建再导入 k3s 的 containerd，跳过远程拉取。

### 3. 部署应用（两种任选其一）

**方式 A：声明式 YAML**

```bash
kubectl apply -f k8s/
kubectl get pods -o wide
kubectl get svc
```

**方式 B：Helm（推荐）**

```bash
helm install web ./ops-chart \
  --set image.repository=ghcr.io/lmx15208762023/k8s-ops-app \
  --set image.tag=latest
```

### 4. 访问验证

```bash
curl http://<节点IP>:<NodePort>
# Hello from K8s Ops Platform v2! Host: web-5d7854899b-v29xn
```

### 5. 部署监控

```bash
kubectl apply -f monitoring/
kubectl get pods -n monitoring
# 浏览器访问 Grafana NodePort，默认账号 admin/admin
```

### 6. CI/CD 验证

修改 `app.py` 中的版本号，提交推送：

```bash
git add app.py
git commit -m "release: v2"
git push
```

GitHub Actions 自动构建镜像推送至 GHCR，在 VM 上升级：

```bash
helm upgrade web ./ops-chart \
  --set image.repository=ghcr.io/lmx15208762023/k8s-ops-app \
  --set image.tag=latest
kubectl get pods -w          # 观察 Pod 滚动替换
curl http://<节点IP>:<NodePort>   # 输出新版本号
```

---

## ✅ 验证结果

| 验证项 | 结果 |
|--------|------|
| 容器化构建 | `docker build` 成功，镜像本地可运行 |
| K8s 部署 | 2 副本 Running，Service NodePort 可访问 |
| Helm 升级 | REVISION 3，Pod 滚动替换，无中断 |
| 自愈能力 | 删除 Pod 后自动重建，IP 变化但服务持续可用 |
| 监控面板 | Prometheus 正常采集，Grafana 可展示指标 |
| CI/CD | push 触发 Actions，GHCR 镜像推送成功，v2 验证通过 |

---

## 💡 面试官可能会问

**Q：为什么选 k3s 而不是 minikube？**
A：minikube 国内需额外下载 kicbase 大镜像和 K8s 二进制（部分源已 404），而 k3s 单文件安装、自带 kubectl、有国内镜像，2 核 3G 环境也能跑。K8s 核心概念完全一致。

**Q：为什么监控不用 kube-prometheus-stack？**
A：它要拉十几个镜像（多在 quay.io，国内拉不动）且吃 1.5-2G 内存，超出本机资源配置。改用独立的 Prometheus + Grafana 轻量部署，核心能力相同。

**Q：镜像为什么不直接推 Docker Hub？**
A：国内访问 Docker Hub 不稳定，改用与 GitHub Actions 原生集成的 GHCR，无需额外配置密钥（用 `GITHUB_TOKEN` 即可），且拉取更稳定。

**Q：pod 异常时服务会不会中断？**
A：Deployment 管理多副本，K8s 会检测并自动重建异常 Pod，Service 通过标签选择器自动把流量切到健康实例，验证过删除 Pod 后服务持续可用。

---

## 📌 备注

这是一个**个人学习项目**，所有组件在单节点 VM 上落地，重点是打通完整的技术链路与工程流程，而非生产环境高可用架构。
