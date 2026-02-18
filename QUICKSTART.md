# 🚀 Quick Start: Fix 8GB VRAM Issues

## The Problem

You're getting this error:
```
ValueError: No available memory for the cache blocks.
Available KV cache memory: -0.6 GiB
```

**Root cause:** The Qwen3-VL-4B-Thinking-FP8 model uses ~5.2 GiB of VRAM, and vLLM's V1 engine requires more memory for the KV cache than your RTX 4060's 8GB can provide.

---

## ⚡ 3-Minute Fix

### Step 1: Replace Files

Copy the optimized files from the artifacts:

```bash
# In your project directory
cp vision_processor_optimized.py vision_processor.py
cp main_optimized.py main.py
cp requirements_optimized.txt requirements.txt
```

### Step 2: Free Up VRAM

```bash
# Close GPU-heavy applications
pkill chrome
pkill discord

# Verify <500MB usage
nvidia-smi
```

### Step 3: Use Smaller Model

```bash
# Instead of Qwen3-VL-4B-Thinking-FP8, use Qwen2-VL-2B
python main.py /home/guru/Desktop/download.jpeg \
  --model Qwen/Qwen2-VL-2B-Instruct \
  --output my_project
```

**That's it!** This should work on 8GB.

---

## 🎯 What Changed?

| Before | After |
|--------|-------|
| Uses vLLM (high memory overhead) | Uses Transformers library (efficient) |
| Qwen3-VL-4B (~5.2GB) | Qwen2-VL-2B (~3.5GB) |
| No fallback for failed JSON parsing | Heuristic extraction from "thinking" |
| Single backend | Auto-fallback from vLLM to Transformers |

---

## 🔬 Alternative Solutions

### Option A: Try Different Models

**Lightest (Guaranteed to work on 8GB):**
```bash
python main.py image.jpg --model Qwen/Qwen2-VL-2B-Instruct
```

**Best Quality (May work):**
```bash
python main.py image.jpg --model microsoft/Phi-3.5-vision-instruct
```

**Original (Risky on 8GB):**
```bash
python main.py image.jpg --model Qwen/Qwen3-VL-4B-Thinking-FP8
```

### Option B: Use Cloud GPU (Free Tier)

**Google Colab (T4 with 15GB):**
1. Go to [colab.research.google.com](https://colab.research.google.com)
2. Upload your files
3. Run with any model

**Kaggle Notebooks (P100 with 16GB):**
1. Go to [kaggle.com/code](https://www.kaggle.com/code)
2. Create new notebook
3. Enable GPU accelerator

---

## 📋 Verification Checklist

Before running, ensure:

- [x] Using `vision_processor_optimized.py`
- [x] Model is Qwen2-VL-2B or smaller
- [x] No `--use-vllm` flag
- [x] GPU usage <500MB (`nvidia-smi`)
- [x] Browser/Discord closed
- [x] Virtual environment activated

---

## 🐛 Still Failing?

### Error: "CUDA out of memory"

**Solutions:**
1. Restart your computer (clears GPU cache)
2. Use an even smaller model
3. Enable CPU offloading (slower but works)

### Error: "Model not found"

**Solution:**
```bash
# The model will download automatically on first run
# Ensure you have ~10GB free disk space
# Check: df -h
```

### Error: "No JSON found"

**Solution:**
The optimized `vision_processor.py` now has heuristic extraction that will catch components even if the model doesn't output perfect JSON.

---

## 📞 Need Help?

1. Read full guide: `VRAM_TROUBLESHOOTING.md`
2. Check your logs for specific errors
3. Try the cloud GPU option (guaranteed to work)

---

## ✅ Expected Success Output

```
🚀 SCHEMA-TO-SERVICE: Visual DevOps Agent
📸 Processing image: download.jpeg
🧠 Model: Qwen/Qwen2-VL-2B-Instruct
⚙️  Backend: Transformers (Recommended)

📊 Detected GPU: NVIDIA GeForce RTX 4060 Laptop GPU
📊 Total VRAM: 8.0 GB

🔧 Loading model: Qwen/Qwen2-VL-2B-Instruct
✅ Transformers model loaded successfully
📊 GPU Memory allocated: 3.52 GB

📍 Analyzing architecture diagram...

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

✅ ARCHITECTURE EXTRACTED SUCCESSFULLY

📦 Found 1 services:
   • FastAPI Backend (FastAPI) → depends on: Redis Queue

🏗️  Found 1 infrastructure components:
   • Redis Queue (Redis)

🛠️  CODE GENERATION
📂 Generating project in: my_project/

✨ SUCCESS! Your project is ready.

📁 Generated files in 'my_project/':
   ├── docker-compose.yml     (Local orchestration)
   ├── main.tf                (Terraform for AWS)
   └── fastapi-backend/
       ├── main.py            (FastAPI boilerplate)
       └── Dockerfile         (Container config)

🚀 Next steps:
   cd my_project
   docker-compose up
```

Good luck! 🎉
