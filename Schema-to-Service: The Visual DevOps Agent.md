# Schema-to-Service: The Visual DevOps Agent

## Project Overview

The **Schema-to-Service** agent is an innovative tool designed to automate the initial setup of cloud infrastructure and boilerplate code directly from hand-drawn system architecture diagrams. By leveraging advanced visual language models, it translates conceptual whiteboard sketches into actionable, deployable code, significantly accelerating the development workflow.

## Key Features

*   **Visual Coding Boost**: Utilizes state-of-the-art Vision-Language Models (VLMs) to interpret hand-drawn diagrams, including messy handwriting and shapes, and convert them into structured code.
*   **OCR Integration**: Employs Optical Character Recognition to accurately extract text labels for services, databases, and other components from the whiteboard image.
*   **Spatial Perception**: Understands spatial relationships and directional arrows (e.g., 
"A depends on B") to infer dependencies between components.
*   **Code Generation**: Automatically generates `docker-compose.yml` for local orchestration, Terraform scripts for cloud infrastructure provisioning (AWS by default), and boilerplate Python code (FastAPI) for identified services.
*   **VRAM Optimized**: Designed to run efficiently on consumer-grade GPUs with 8GB VRAM, specifically optimized for the `Qwen/Qwen3-VL-4B-Thinking-FP8` model.

## How it Works

1.  **Input**: Provide a photo of a whiteboard containing your system architecture diagram (e.g., boxes for "FastAPI," "PostgreSQL," and "Redis" with arrows indicating connections).
2.  **Vision Reasoning (Qwen3-VL)**: The `Qwen/Qwen3-VL-4B-Thinking-FP8` model processes the image, identifies components and their types, and determines dependencies based on spatial relationships and arrows. It then outputs a structured JSON representation of the architecture.
3.  **Code Synthesis**: A dedicated code generation engine takes this JSON schema and produces:
    *   `docker-compose.yml`
    *   `main.tf` (Terraform for AWS)
    *   Boilerplate Python application code (FastAPI) for each service.

## Technical Stack

*   **Vision Model**: `Qwen/Qwen3-VL-4B-Thinking-FP8`
*   **Inference Framework**: `vLLM` (optimized for GPU inference)
*   **Programming Language**: Python 3.11+
*   **Orchestration**: Docker, Docker Compose
*   **Infrastructure as Code**: Terraform
*   **Web Framework (Boilerplate)**: FastAPI

## Troubleshooting Memory Errors (8GB VRAM)

If you encounter `ValueError: No available memory for the cache blocks`, it means the model weights and the KV cache are exceeding your 8GB VRAM. The `Qwen3-VL-4B-Thinking-FP8` model weights take up approximately **5.2 GiB**, leaving very little room for the KV cache and system overhead.

### Recommended Fixes in `vision_processor.py`:

1.  **Reduce `max_model_len`**: I have set this to `1024`. If it still fails, try `512`. This is the most effective way to free up VRAM.
2.  **Adjust `gpu_memory_utilization`**: 
    *   If the error shows a negative value (e.g., `-0.6 GiB`), try **increasing** `gpu_memory_utilization` to `0.95`. This tells vLLM to use almost all available memory for the cache.
    *   **Crucial**: Close all other GPU-intensive applications (Web browsers, Discord, other AI tools) before running the script.
3.  **Use `bitsandbytes` (Alternative)**: If vLLM continues to fail, you can modify `vision_processor.py` to use the standard `transformers` library with `bitsandbytes` 4-bit quantization, which is even more memory-efficient than FP8 for 8GB cards.

### System Configuration:
Ensure your environment variable `VLLM_USE_V1=0` is set if you are using an older version of vLLM, as the V1 engine has different memory management.

## Setup and Installation

### Prerequisites

*   **Python 3.11+**
*   **NVIDIA GPU** with at least 8GB VRAM (e.g., RTX 4060)
*   **CUDA Toolkit** (compatible with your GPU and PyTorch)
*   **Docker** (for running generated `docker-compose.yml`)
*   **Terraform CLI** (for deploying generated `main.tf`)

### Installation Steps

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/schema-to-service.git
    cd schema-to-service
    ```

2.  **Create a virtual environment and activate it**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121 # Adjust cu121 for your CUDA version
    pip install vllm transformers qwen_vl_utils pyyaml fastapi uvicorn
    ```
    *Note: `vLLM` installation can be complex. Refer to the [vLLM documentation](https://docs.vllm.ai/en/latest/getting_started/installation.html) for troubleshooting.*

## Usage

To convert a whiteboard image into infrastructure code, run the `main.py` script:

```bash
python main.py <path_to_your_image.png> --output <output_directory_name>
```

**Example**:

```bash
python main.py my_whiteboard_diagram.jpg --output my_new_project
```

This will create a directory named `my_new_project` containing:

*   `docker-compose.yml`
*   `main.tf`
*   Subdirectories for each service (e.g., `fastapi-backend/`) with `main.py` and `Dockerfile`.

## Project Structure

```
. 
├── main.py                 # Main CLI entry point
├── vision_processor.py     # Handles image processing and Qwen3-VL inference
├── code_generator.py       # Generates docker-compose, Terraform, and boilerplate code
├── README.md               # Project documentation
├── requirements.txt        # Python dependencies (optional, can be generated)
└── generated_project/      # Example output directory
    ├── docker-compose.yml
    ├── main.tf
    ├── fastapi-backend/
    │   ├── main.py
    │   └── Dockerfile
    └── postgresql-db/
        └── ...
```

## Future Enhancements

*   Support for other cloud providers (Azure, GCP).
*   More sophisticated boilerplate generation (e.g., database models, API endpoints).
*   Interactive feedback loop for architecture refinement.
*   Support for different VLM models and quantization techniques.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
