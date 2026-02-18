import argparse
import sys
import os
from vision_processor import VisionProcessor
from code_generator import CodeGenerator

def check_gpu_available():
    """Check if GPU is available and has enough memory"""
    try:
        import torch
        if not torch.cuda.is_available():
            print("⚠️  WARNING: No CUDA GPU detected. This will be very slow on CPU.")
            return False
        
        gpu_mem = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        print(f"📊 Detected GPU: {torch.cuda.get_device_name(0)}")
        print(f"📊 Total VRAM: {gpu_mem:.1f} GB")
        
        if gpu_mem < 6:
            print(f"⚠️  WARNING: Only {gpu_mem:.1f}GB VRAM available. Minimum 6GB recommended.")
            print("💡 Consider using a smaller model or CPU offloading.")
        
        return True
    except ImportError:
        print("❌ PyTorch not installed. Please install: pip install torch")
        return False

def main():
    parser = argparse.ArgumentParser(
        description="Schema-to-Service: The Visual DevOps Agent",
        epilog="Example: python main.py diagram.jpg --output my_project --model Qwen/Qwen2-VL-2B-Instruct"
    )
    parser.add_argument("image", help="Path to the whiteboard architecture photo")
    parser.add_argument("--output", default="generated_project", help="Output directory for generated code")
    parser.add_argument(
        "--model", 
        default="Qwen/Qwen2-VL-2B-Instruct",  # Changed default to smaller model
        help="Hugging Face model path (default: Qwen2-VL-2B for 8GB VRAM)"
    )
    parser.add_argument(
        "--use-vllm",
        action="store_true",
        help="Use vLLM backend (not recommended for 8GB VRAM)"
    )
    parser.add_argument(
        "--skip-gpu-check",
        action="store_true",
        help="Skip GPU availability check"
    )
    
    args = parser.parse_args()

    # Validate image path
    if not os.path.exists(args.image):
        print(f"❌ Error: Image file not found at {args.image}")
        sys.exit(1)

    print("=" * 80)
    print("🚀 SCHEMA-TO-SERVICE: Visual DevOps Agent")
    print("=" * 80)
    print(f"📸 Processing image: {args.image}")
    print(f"📁 Output directory: {args.output}")
    print(f"🧠 Model: {args.model}")
    print(f"⚙️  Backend: {'vLLM' if args.use_vllm else 'Transformers (Recommended)'}")
    print("=" * 80 + "\n")
    
    # Check GPU
    if not args.skip_gpu_check:
        if not check_gpu_available():
            response = input("\n⚠️  Continue anyway? (y/n): ")
            if response.lower() != 'y':
                print("Exiting.")
                sys.exit(0)
        print()

    try:
        # 1. Initialize Vision Processor
        print(f"🔧 Loading model: {args.model}")
        print("   This may take 1-2 minutes on first run (downloading weights)...\n")
        
        vision = VisionProcessor(
            model_path=args.model,
            use_vllm=args.use_vllm
        )
        
        # 2. Extract Architecture
        print(f"\n📍 Analyzing architecture diagram...")
        print("   The model will 'think' through the components and connections...\n")
        
        schema = vision.extract_architecture(args.image)
        
        if not schema:
            print("\n" + "=" * 80)
            print("❌ EXTRACTION FAILED")
            print("=" * 80)
            print("\n💡 Troubleshooting tips:")
            print("   1. Ensure the image is clear and has good lighting")
            print("   2. Try a smaller model: --model Qwen/Qwen2-VL-2B-Instruct")
            print("   3. Check VRAM usage: nvidia-smi")
            print("   4. Close other GPU applications")
            print("   5. See VRAM_TROUBLESHOOTING.md for detailed solutions")
            sys.exit(1)
        
        # Display extracted schema
        print("\n" + "=" * 80)
        print("✅ ARCHITECTURE EXTRACTED SUCCESSFULLY")
        print("=" * 80)
        
        print(f"\n📦 Found {len(schema.get('services', []))} services:")
        for svc in schema.get('services', []):
            deps = ", ".join(svc.get('dependencies', [])) or "None"
            print(f"   • {svc['name']} ({svc['type']}) → depends on: {deps}")
        
        print(f"\n🏗️  Found {len(schema.get('infrastructure', []))} infrastructure components:")
        for infra in schema.get('infrastructure', []):
            print(f"   • {infra['name']} ({infra['type']})")
        
        # 3. Generate Code
        print("\n" + "=" * 80)
        print("🛠️  CODE GENERATION")
        print("=" * 80)
        print(f"\n📂 Generating project in: {args.output}/\n")
        
        generator = CodeGenerator(output_dir=args.output)
        generator.generate_all(schema)
        
        # 4. Success Summary
        print("\n" + "=" * 80)
        print("✨ SUCCESS! Your project is ready.")
        print("=" * 80)
        print(f"\n📁 Generated files in '{args.output}/':")
        print(f"   ├── docker-compose.yml     (Local orchestration)")
        print(f"   ├── main.tf                (Terraform for AWS)")
        
        for service in schema.get('services', []):
            name = service['name'].lower().replace(' ', '-')
            print(f"   └── {name}/")
            print(f"       ├── main.py          (FastAPI boilerplate)")
            print(f"       └── Dockerfile       (Container config)")
        
        print("\n🚀 Next steps:")
        print(f"   cd {args.output}")
        print("   docker-compose up          # Run locally")
        print("   terraform init && terraform apply  # Deploy to AWS")
        
        print("\n" + "=" * 80 + "\n")
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Exiting...")
        sys.exit(0)
        
    except Exception as e:
        print("\n" + "=" * 80)
        print("❌ AN ERROR OCCURRED")
        print("=" * 80)
        print(f"\n{type(e).__name__}: {e}")
        
        # Specific error handling
        if "CUDA out of memory" in str(e) or "No available memory" in str(e):
            print("\n💡 VRAM Error Detected. Solutions:")
            print("   1. Close GPU applications (browser, Discord)")
            print("   2. Use smaller model: --model Qwen/Qwen2-VL-2B-Instruct")
            print("   3. Don't use vLLM (remove --use-vllm flag)")
            print("   4. See VRAM_TROUBLESHOOTING.md for full guide")
        elif "No module named" in str(e):
            print("\n💡 Missing dependency. Install:")
            print("   pip install -r requirements.txt")
        else:
            print("\n💡 For help, see:")
            print("   - VRAM_TROUBLESHOOTING.md")
            print("   - README.md")
            print("   - GitHub issues")
        
        print("\n" + "=" * 80 + "\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
