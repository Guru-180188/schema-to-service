# Schema-to-Service: Visual DevOps Agent

> **Turn any architecture image into deployable cloud infrastructure — instantly.**

Schema-to-Service is an AI-powered **image-to-code** tool that reads architecture diagrams (hand-drawn sketches, Figma exports, whiteboard photos, or any schema image) and automatically generates production-ready infrastructure code.

---

## What It Does

```
[Architecture Image]  →  [AI Vision Analysis]  →  [Deployable Code]

 Whiteboard sketch          Qwen VL Model           docker-compose.yml
 Figma diagram          extract services,           main.tf (Terraform)
 Schema screenshot      dependencies, infra          FastAPI boilerplate
 Hand-drawn diagram                                  Dockerfiles
```

### Input → Output Example

**Input**: A photo of your whiteboard architecture diagram

**Output** (auto-generated):
```
my_project/
├── docker-compose.yml        # Local orchestration
├── main.tf                   # AWS Terraform IaC
├── architecture_diagram.png  # Rendered architecture diagram
├── api-gateway/
│   ├── main.py               # FastAPI boilerplate
│   └── Dockerfile
├── user-service/
│   ├── main.py
│   └── Dockerfile
└── ...                       # One directory per detected service
```

---

## Features

- **Any image format** — whiteboard photos, Figma/Miro exports, schema screenshots, hand-drawn diagrams
- **Multi-service detection** — automatically identifies FastAPI, PostgreSQL, Redis, Nginx, and custom services
- **Dependency mapping** — reads arrows and connections to set correct `depends_on` chains
- **Docker Compose** — ready-to-run local development stack
- **Terraform (AWS)** — RDS for PostgreSQL, ElastiCache for Redis, ECS for containers
- **FastAPI boilerplate** — working Python service code for each detected component
- **Architecture diagram** — auto-renders a clean Graphviz diagram from the detected schema
- **8GB VRAM optimized** — runs on RTX 4060 / consumer GPUs with no cloud dependency

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     User Input                          │
│         (Image: whiteboard / figma / schema)            │
└──────────────────────────┬──────────────────────────────┘
                           │
              ┌────────────▼────────────┐
              │   Vision Reasoning      │
              │   Qwen2-VL / Qwen3-VL  │
              │   (Multimodal LLM)      │
              └────────────┬────────────┘
                           │ JSON Architecture Schema
              ┌────────────▼────────────┐
              │   Code Synthesis        │
              │   Template Engine       │
              └──┬──────┬──────┬───────┘
                 │      │      │
          ┌──────▼─┐ ┌──▼───┐ ┌▼──────────┐
          │Docker  │ │Terra-│ │FastAPI    │
          │Compose │ │form  │ │Boilerplate│
          └────────┘ └──────┘ └───────────┘
```

### Supported Infrastructure Components

| Component | Detection | Generated Output |
|-----------|-----------|-----------------|
| FastAPI / Flask | Service box | Python app + Dockerfile |
| PostgreSQL | DB cylinder | RDS instance (Terraform) |
| Redis / Cache | Cache box | ElastiCache (Terraform) |
| Nginx / WebServer | Web box | Nginx Dockerfile |
| Custom services | Any labeled box | FastAPI boilerplate |
| Message queues | Queue notation | Service + Docker config |

---

## Quick Start

### 1. Install Dependencies

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/schema-to-service.git
cd schema-to-service

# Install (choose one)
pip install -r requirements.txt               # Standard (8GB+ VRAM)
pip install -r requirements_optimized.txt     # Optimized for 8GB VRAM (RTX 4060)
```

### 2. Run

```bash
# Basic usage
python main.py your_diagram.jpg

# Specify output directory
python main.py your_diagram.jpg --output my_project

# Use larger model (requires 8GB+ free VRAM)
python main.py your_diagram.jpg --model Qwen/Qwen3-VL-4B-Thinking-FP8

# Use smaller model (4GB VRAM)
python main.py your_diagram.jpg --model Qwen/Qwen2-VL-2B-Instruct
```

### 3. Deploy

```bash
cd my_project

# Local development
docker-compose up

# Cloud deployment (AWS)
terraform init
terraform plan
terraform apply
```

---

## CLI Reference

```
python main.py <image> [options]

Arguments:
  image                   Path to architecture diagram image (jpg/png/webp)

Options:
  --output DIR            Output directory (default: generated_project)
  --model MODEL           Hugging Face model ID (see Models section)
  --use-vllm              Use vLLM backend (not recommended for 8GB VRAM)
  --skip-gpu-check        Skip GPU memory validation
  -h, --help              Show help message
```

---

## Models

| Model | VRAM Required | Speed | Accuracy | Notes |
|-------|--------------|-------|----------|-------|
| `Qwen/Qwen2-VL-2B-Instruct` | ~3.5 GB | Fast | Good | **Default — best for 8GB GPU** |
| `Qwen/Qwen3-VL-4B-Thinking-FP8` | ~5.2 GB | Medium | Excellent | Best quality, "thinking" mode |
| `Qwen/Qwen2-VL-7B-Instruct` | ~8 GB | Slow | Excellent | Needs 10GB+ VRAM |

The default model (`Qwen2-VL-2B-Instruct`) is chosen for reliability on consumer hardware. Use `Qwen3-VL-4B-Thinking-FP8` for best results if you have headroom.

---

## Project Structure

```
schema-to-service/
├── main.py                        # CLI entry point
├── vision_processor.py            # Vision model + JSON extraction
├── code_generator.py              # Docker/Terraform/code generation
├── diagram_generator.py           # Architecture diagram rendering
├── requirements.txt               # Core dependencies
├── requirements_optimized.txt     # 8GB VRAM optimized deps
├── QUICKSTART.md                  # 3-minute setup guide
├── VRAM_TROUBLESHOOTING.md        # GPU memory troubleshooting
└── system_design.md               # Technical architecture docs
```

---

## Architecture Schema (Internal Format)

The vision model outputs a structured JSON that drives all code generation:

```json
{
  "services": [
    {
      "name": "api-gateway",
      "type": "FastAPI",
      "dependencies": ["user-db", "cache"]
    },
    {
      "name": "user-service",
      "type": "FastAPI",
      "dependencies": ["user-db"]
    }
  ],
  "infrastructure": [
    {
      "name": "user-db",
      "type": "PostgreSQL"
    },
    {
      "name": "cache",
      "type": "Redis"
    }
  ]
}
```

---

## Requirements

### Hardware
- **GPU**: NVIDIA GPU with CUDA support (recommended)
  - Minimum: 6 GB VRAM (RTX 3060 / RTX 4060 class)
  - Recommended: 8 GB VRAM (RTX 4060 Ti, RTX 3070)
- **CPU**: Works but slow (10–15 min inference vs. 30–60 sec on GPU)
- **RAM**: 16 GB recommended

### Software
- Python 3.11+
- CUDA 12.x (for GPU acceleration)
- Docker + Docker Compose (for running generated code)
- Terraform (for cloud deployment of generated code)

---

## Troubleshooting

### CUDA Out of Memory

```bash
# Try the smaller model
python main.py diagram.jpg --model Qwen/Qwen2-VL-2B-Instruct

# Or skip vLLM (use Transformers backend)
python main.py diagram.jpg   # (vLLM is off by default)
```

See [VRAM_TROUBLESHOOTING.md](VRAM_TROUBLESHOOTING.md) for detailed solutions.

### JSON Extraction Failed

The tool has a 3-tier fallback for JSON extraction:
1. Parse `<assistant>` tagged response
2. Find any valid JSON block in output
3. Heuristic pattern matching for service names

If all fail, ensure the diagram image has clear labels and good lighting/contrast.

### No GPU Available

```bash
# Run on CPU (slow but works)
python main.py diagram.jpg --skip-gpu-check
```

---

## Roadmap

- [ ] Support for Azure and GCP Terraform providers
- [ ] Kubernetes manifest generation (k8s YAML)
- [ ] Web UI (upload image via browser)
- [ ] Support for Figma API integration (direct export)
- [ ] Multi-page diagram support
- [ ] CI/CD pipeline generation (GitHub Actions)
- [ ] OpenAPI spec generation per service

---

## Contributing

Contributions are welcome. Please open an issue first to discuss what you'd like to change.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'Add your feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Acknowledgements

- [Qwen VL Models](https://huggingface.co/Qwen) by Alibaba Cloud — for multimodal vision-language inference
- [vLLM](https://github.com/vllm-project/vllm) — high-throughput LLM inference
- [Graphviz](https://graphviz.org/) — architecture diagram rendering
- [Terraform](https://www.terraform.io/) — infrastructure as code

---

*Built for developers who design on whiteboards and ship to the cloud.*
