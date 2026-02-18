# System Design: Schema-to-Service (Visual DevOps Agent)

The **Schema-to-Service** agent is designed to bridge the gap between conceptual system architecture (whiteboard drawings) and deployable infrastructure code. It leverages the **Qwen3-VL-4B-Thinking-FP8** model to perform deep visual reasoning, identifying components, dependencies, and data flows from hand-drawn diagrams.

## Technical Architecture

The system is composed of three primary layers: the **Vision Reasoning Layer**, the **Code Synthesis Layer**, and the **Orchestration Layer**.

| Layer | Component | Responsibility |
| :--- | :--- | :--- |
| **Vision Reasoning** | Qwen3-VL Inference | Processes the input image, "thinks" through the connections, and outputs a structured JSON representation of the architecture. |
| **Code Synthesis** | Template Engine | Translates the structured architecture into specific files: `docker-compose.yml`, Terraform scripts, and Python boilerplate. |
| **Orchestration** | CLI / Integration | Manages the end-to-end workflow, handles environment setup, and provides a user-friendly interface. |

## Data Flow

1.  **Input**: The user provides a path to a whiteboard photo.
2.  **Extraction**: The Vision Reasoning Layer uses a specialized prompt to force the model to identify nodes (services, databases, queues) and edges (dependencies, protocols).
3.  **Transformation**: The raw output is parsed into a standardized **Architecture Schema**.
4.  **Generation**: The Code Synthesis Layer iterates through the schema to generate:
    *   `docker-compose.yml` for local development.
    *   `main.tf` for cloud infrastructure (AWS/Azure/GCP).
    *   `app/` directory with FastAPI/Flask boilerplate.
5.  **Output**: A structured project directory ready for deployment.

## VRAM Optimization for RTX 4060 (8GB)

To ensure smooth operation on an 8GB VRAM GPU, the following optimizations are implemented:

*   **FP8 Quantization**: Utilizing the native FP8 weights of Qwen3-VL to reduce memory footprint by ~50% compared to BF16.
*   **vLLM Memory Management**: Setting `gpu_memory_utilization` to 0.75 to prevent OOM errors during peak inference.
*   **Context Window Limiting**: Restricting the maximum model length to 4096 tokens, which is sufficient for architecture descriptions.

## Architecture Schema (JSON)

The internal representation used for code generation follows this structure:

```json
{
  "services": [
    {
      "name": "api-gateway",
      "type": "FastAPI",
      "dependencies": ["user-db", "task-queue"]
    }
  ],
  "infrastructure": [
    {
      "name": "user-db",
      "type": "PostgreSQL"
    },
    {
      "name": "task-queue",
      "type": "Redis"
    }
  ]
}
```
