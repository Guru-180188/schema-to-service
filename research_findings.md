# Research Findings: Qwen3-VL-4B-Thinking-FP8

## Model Overview
- **Model Name**: `Qwen/Qwen3-VL-4B-Thinking-FP8`
- **Key Features**: 
    - **Thinking Mechanism**: The model "thinks" before responding, which is crucial for complex reasoning like architecture analysis.
    - **Visual Coding Boost**: Specifically optimized for generating code (HTML/CSS/JS/Draw.io) from images.
    - **Spatial Perception**: Enhanced ability to understand object positions and connections (arrows, dependencies).
    - **VRAM Efficiency**: FP8 quantization allows it to run on consumer GPUs. 4B parameters in FP8 should fit comfortably in 8GB VRAM (approx. 4-5GB for weights + KV cache).

## Implementation Details
- **Inference Engines**: Supported by `vLLM` and `SGLang`.
- **vLLM Configuration**:
    - `gpu_memory_utilization`: 0.70 (recommended for 8GB VRAM to leave room for system/other tasks).
    - `trust_remote_code`: True.
    - `tensor_parallel_size`: 1 (for single GPU).
- **Dependencies**: `transformers >= 4.57.0`, `qwen_vl_utils`, `vllm`.

## Sample Images
- **Reference Image 1**: `/home/ubuntu/upload/search_images/WAqQGIBg5fST.png` (FastAPI + Redis Queue)
- **Reference Image 2**: `/home/ubuntu/upload/search_images/3Sp3vZctzxpg.png` (Microservices async example)
- **Reference Image 3**: `/home/ubuntu/upload/search_images/8.jpeg` (Whiteboard C4 model - very messy/realistic)

## Local Execution Strategy
1. **Environment**: Python 3.11, vLLM for inference.
2. **Logic**: 
    - Image -> Qwen3-VL (Thinking) -> JSON-like Architecture Description.
    - Architecture Description -> Code Generation Engine -> Files (docker-compose, Terraform, Python).
3. **VRAM Management**: Use `vLLM` with `fp8` support and limited `max_model_len` if necessary.
