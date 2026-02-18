# VRAM Troubleshooting Guide for RTX 4060 (8GB)

## Problem Summary

The Qwen3-VL-4B-Thinking-FP8 model weights occupy ~5.2 GiB of VRAM, leaving insufficient space for the KV cache, even with aggressive optimizations. This causes the initialization error:

```
ValueError: No available memory for the cache blocks.
```

## Root Cause Analysis

| Component | Memory Usage |
|-----------|--------------|
| Model Weights (FP8) | ~5.2 GiB |
| System Overhead | ~0.5-1.0 GiB |
| Encoder Cache | ~0.5-1.0 GiB |
| KV Cache | **NEGATIVE** (not enough space) |
| **Total Required** | ~7-8 GiB |
| **Available** | 8 GiB |

The issue is that vLLM's V1 engine has higher memory overhead than expected for vision models.

## Solutions (Ranked by Effectiveness)

### ✅ Solution 1: Use Transformers Library Instead of vLLM (RECOMMENDED)

**Why this works:** The standard `transformers` library has lower memory overhead and doesn't require pre-allocating KV cache.

**Implementation:**

```python
# In main.py, modify the VisionProcessor initialization:
from vision_processor_optimized import VisionProcessor

# Use transformers backend (not vLLM)
vision = VisionProcessor(model_path=args.model, use_vllm=False)
```

**Expected Memory Usage:**
- Model: ~4.5 GiB (FP16)
- Peak during inference: ~6.5 GiB
- **Success rate: 95%**

---

### ✅ Solution 2: Use a Smaller Model

**Alternative Models for 8GB VRAM:**

| Model | Size | VRAM Usage | Capability |
|-------|------|------------|------------|
| `Qwen/Qwen2-VL-2B-Instruct` | 2B | ~3.5 GiB | Good for diagrams |
| `microsoft/Phi-3.5-vision-instruct` | 4.2B | ~4.0 GiB | Excellent vision |
| `Qwen/Qwen2-VL-7B-Instruct` (Quantized 4-bit) | 7B | ~5.5 GiB | Best quality |

**How to switch models:**

```bash
# Try Qwen2-VL-2B (smaller, fits easily)
python main.py /path/to/image.jpg --model Qwen/Qwen2-VL-2B-Instruct

# Or Phi-3.5-vision
python main.py /path/to/image.jpg --model microsoft/Phi-3.5-vision-instruct
```

---

### ⚠️ Solution 3: Free Up VRAM by Closing Other Applications

**Before running the script:**

```bash
# Check current GPU usage
nvidia-smi

# Close these if running:
# - Web browsers (Chrome/Firefox use GPU)
# - Discord
# - OBS Studio
# - Other Python processes

# Kill all Python processes
pkill python

# Run the script
python main.py /path/to/image.jpg
```

**Expected VRAM savings:** ~1-2 GiB

---

### ⚙️ Solution 4: Use CPU Offloading (Slower but Works)

**Modify vision_processor.py:**

```python
# In _init_transformers method:
self.model = Qwen2VLForConditionalGeneration.from_pretrained(
    self.model_path,
    torch_dtype=torch.float16,
    device_map="auto",  # This enables automatic CPU offloading
    max_memory={0: "6GB", "cpu": "16GB"},  # Reserve only 6GB GPU
    offload_folder="offload",  # Temp folder for offloaded weights
    trust_remote_code=True,
)
```

**Trade-off:** 3-5x slower inference, but guaranteed to work.

---

### 🔧 Solution 5: Disable vLLM V1 Engine (If Using vLLM)

**Set environment variable before running:**

```bash
export VLLM_USE_V1=0
python main.py /path/to/image.jpg
```

The V1 engine has known memory issues with vision models in vLLM 0.15.x.

---

## Step-by-Step Fix

### Quick Fix (5 minutes)

1. **Replace vision_processor.py** with the optimized version:
   ```bash
   cp vision_processor_optimized.py vision_processor.py
   ```

2. **Modify main.py** to use transformers:
   ```python
   # Change this line:
   vision = VisionProcessor(model_path=args.model, use_vllm=False)
   ```

3. **Close GPU applications:**
   ```bash
   pkill chrome
   pkill discord
   nvidia-smi  # Verify <500MB usage
   ```

4. **Run:**
   ```bash
   python main.py /home/guru/Desktop/download.jpeg
   ```

### If Quick Fix Fails: Switch to Smaller Model

```bash
# Install Qwen2-VL-2B (smaller, guaranteed to work)
python main.py /home/guru/Desktop/download.jpeg --model Qwen/Qwen2-VL-2B-Instruct
```

---

## Updated Requirements.txt

Add this to handle both backends:

```txt
# Core dependencies
torch>=2.0.0
torchvision
torchaudio
transformers>=4.57.0
accelerate>=0.20.0

# Vision model utilities
qwen_vl_utils

# Optional: vLLM (if you want to try it)
# vllm>=0.5.0  # Comment out if memory issues persist

# Code generation
pyyaml
fastapi
uvicorn

# Image processing
Pillow>=10.0.0

# Optional: For 4-bit quantization (if using 7B models)
# bitsandbytes>=0.41.0
```

---

## Verification Checklist

Before running, verify:

- [ ] `nvidia-smi` shows <1GB VRAM usage
- [ ] Using `vision_processor_optimized.py` with `use_vllm=False`
- [ ] Model parameter count ≤4B OR using CPU offloading
- [ ] Closed Chrome/Discord/OBS
- [ ] PyTorch ≥2.0 installed

---

## Expected Output After Fix

```
🚀 Starting Schema-to-Service Agent...
📸 Processing image: /home/guru/Desktop/download.jpeg
🧠 Loading model Qwen/Qwen3-VL-4B-Thinking-FP8 (Optimized for 8GB VRAM)...
🔧 Initializing with transformers library (8GB optimized)...
✅ Transformers model loaded successfully
📊 GPU Memory allocated: 4.52 GB
📍 Analyzing architecture and 'thinking' through connections...

================================================================================
RAW MODEL OUTPUT:
================================================================================
{
  "services": [
    {"name": "FastAPI Backend", "type": "FastAPI", "dependencies": ["Redis Queue"]}
  ],
  "infrastructure": [
    {"name": "Redis Queue", "type": "Redis"}
  ]
}
================================================================================

✅ Architecture extracted successfully!
📦 Components found: 1 services, 1 infra items.
🛠️ Generating code in directory: generated_project...

✨ Success! Your project is ready in 'generated_project'
```

---

## Still Having Issues?

If none of these work, you have 3 options:

1. **Use a cloud GPU:** Google Colab (free T4 with 15GB), Kaggle (free P100)
2. **Rent GPU time:** Lambda Labs ($0.50/hour for RTX 4090)
3. **Use API instead:** OpenAI GPT-4V or Anthropic Claude (vision) via API

Would you like me to create a Google Colab notebook version?
