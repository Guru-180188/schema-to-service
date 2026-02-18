"""
Schema-to-Service: Vision Processor
Transforms whiteboard architecture diagrams into structured schemas
"""
import os
import json
import re
import torch
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration
from qwen_vl_utils import process_vision_info
from PIL import Image


class VisionProcessor:
    """
    Visual DevOps Agent - Extracts architecture from whiteboard photos
    
    Features:
    - Visual Coding Boost: Interprets hand-drawn diagrams
    - OCR Integration: Reads messy handwriting and labels
    - Spatial Perception: Understands arrows = dependencies
    - Thinking Mechanism: Reasons through connections before output
    """
    
    def __init__(self, model_path="Qwen/Qwen2-VL-2B-Instruct", use_vllm=False):
        self.model_path = model_path
        self.use_vllm = use_vllm
        
        if use_vllm:
            self._init_vllm()
        else:
            self._init_transformers()
    
    def _init_vllm(self):
        """Initialize with vLLM (may fail on 8GB VRAM)"""
        from vllm import LLM, SamplingParams
        
        print("⚠️  Attempting vLLM initialization...")
        
        try:
            self.processor = AutoProcessor.from_pretrained(self.model_path)
            self.llm = LLM(
                model=self.model_path,
                trust_remote_code=True,
                gpu_memory_utilization=0.98,
                max_model_len=256,
                enforce_eager=True,
            )
            self.sampling_params = SamplingParams(temperature=0.1, max_tokens=1024)
            print("✅ vLLM initialized")
        except Exception as e:
            print(f"❌ vLLM failed: {e}")
            print("🔄 Falling back to transformers...")
            self.use_vllm = False
            self._init_transformers()
    
    def _init_transformers(self):
        """Initialize with transformers (optimized for 8GB VRAM)"""
        print("🔧 Initializing with transformers library (8GB optimized)...")
        
        self.processor = AutoProcessor.from_pretrained(
            self.model_path,
            trust_remote_code=True
        )
        
        # Load model WITHOUT device_map to avoid accelerate requirement
        self.model = Qwen2VLForConditionalGeneration.from_pretrained(
            self.model_path,
            torch_dtype=torch.float16,
            trust_remote_code=True,
            low_cpu_mem_usage=True,
        )
        
        # Manually move to GPU
        if torch.cuda.is_available():
            self.model = self.model.to('cuda')
        
        self.model.eval()
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        print("✅ Transformers model loaded successfully")
        if torch.cuda.is_available():
            print(f"📊 GPU Memory allocated: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")

    def _prepare_inputs(self, image_path, prompt):
        """Prepare inputs for transformers inference"""
        image = Image.open(image_path).convert('RGB')
        
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        
        # Apply chat template
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        
        # Process vision info
        image_inputs, video_inputs = process_vision_info(messages)
        
        # Prepare inputs for model
        inputs = self.processor(
            text=[text],
            images=image_inputs,
            videos=video_inputs,
            padding=True,
            return_tensors="pt",
        )
        
        return inputs.to(self.model.device)

    def _extract_json_from_text(self, text):
        """
        Extract JSON from model output.
        
        The model output includes the full conversation:
        "system\nYou are...\nuser\n...\nassistant\n{JSON}"
        
        We need to extract just the assistant's JSON response.
        """
        # Strategy 1: Extract assistant's response
        if "assistant" in text.lower():
            # Split and get everything after "assistant"
            parts = re.split(r'assistant', text, flags=re.IGNORECASE)
            if len(parts) > 1:
                assistant_response = parts[-1].strip()
                
                # Find JSON object
                json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', assistant_response, re.DOTALL)
                if json_match:
                    try:
                        json_str = json_match.group(0)
                        parsed = json.loads(json_str)
                        print("✅ Successfully extracted JSON from assistant response")
                        return parsed
                    except json.JSONDecodeError as e:
                        print(f"⚠️  JSON parse error: {e}")
        
        # Strategy 2: Find any valid JSON in entire text
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if json_match:
            try:
                json_str = json_match.group(0)
                parsed = json.loads(json_str)
                print("✅ Found valid JSON in output")
                return parsed
            except:
                pass
        
        # Strategy 3: Heuristic extraction (fallback)
        print("⚠️  No valid JSON found. Using heuristic extraction...")
        return self._heuristic_extraction(text)
    
    def _heuristic_extraction(self, text):
        """
        Extract components using pattern matching when JSON parsing fails.
        This uses Spatial Perception to find components even in messy output.
        """
        schema = {"services": [], "infrastructure": []}
        
        # Extract services
        service_patterns = {
            r'(?i)(?:fastapi|api)\s*(?:backend|service)?': ('API Service', 'FastAPI'),
            r'(?i)(?:web|http)\s*server': ('Web Server', 'Nginx'),
            r'(?i)application\s*server': ('Application Server', 'FastAPI'),
            r'(?i)frontend': ('Frontend', 'React'),
        }
        
        for pattern, (name, svc_type) in service_patterns.items():
            if re.search(pattern, text):
                schema["services"].append({
                    "name": name,
                    "type": svc_type,
                    "dependencies": []
                })
        
        # Extract infrastructure
        infra_patterns = {
            r'(?i)postgres(?:ql)?': ('PostgreSQL DB', 'PostgreSQL'),
            r'(?i)redis': ('Redis Cache', 'Redis'),
            r'(?i)mysql': ('MySQL DB', 'MySQL'),
            r'(?i)mongodb': ('MongoDB', 'MongoDB'),
            r'(?i)(?:database|db)': ('Database', 'PostgreSQL'),
        }
        
        for pattern, (name, infra_type) in infra_patterns.items():
            if re.search(pattern, text):
                # Check if not already added
                if not any(inf['type'] == infra_type for inf in schema["infrastructure"]):
                    schema["infrastructure"].append({
                        "name": name,
                        "type": infra_type
                    })
        
        if schema["services"] or schema["infrastructure"]:
            print(f"✅ Heuristic extraction: {len(schema['services'])} services, "
                  f"{len(schema['infrastructure'])} infrastructure components")
            return schema
        
        return None

    def extract_architecture(self, image_path):
        """
        Main entry point: Extract architecture from whiteboard photo.
        
        Uses Visual Coding Boost to:
        1. Identify boxes/components (FastAPI, PostgreSQL, Redis)
        2. Understand spatial relationships (arrows = dependencies)
        3. Generate structured JSON schema
        
        Args:
            image_path: Path to whiteboard photo
            
        Returns:
            dict: Structured schema with services and infrastructure
        """
        # Enhanced prompt for whiteboard interpretation
        prompt = """You are analyzing a hand-drawn system architecture diagram from a whiteboard.

Your task:
1. Identify ALL boxes/components (services like "FastAPI", "API", databases like "PostgreSQL", caches like "Redis")
2. Identify arrows showing dependencies (arrow from A to B means A depends on B)
3. Output ONLY a JSON object with this EXACT structure:

{
  "services": [
    {"name": "Service Name", "type": "FastAPI/Flask/Express/...", "dependencies": ["Component1", "Component2"]}
  ],
  "infrastructure": [
    {"name": "Infrastructure Name", "type": "PostgreSQL/Redis/MySQL/MongoDB/..."}
  ]
}

IMPORTANT:
- If you see "FastAPI" or "API" → that's a service with type "FastAPI"
- If you see "PostgreSQL", "Postgres", "DB" → that's infrastructure with type "PostgreSQL"  
- If you see "Redis" or "Cache" → that's infrastructure with type "Redis"
- An arrow from component A to B means A depends on B (add B to A's dependencies list)
- Output ONLY the JSON, nothing else

Now analyze the diagram:"""

        try:
            inputs = self._prepare_inputs(image_path, prompt)
            
            # Generate with memory-efficient settings
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=512,
                    do_sample=False,
                )
            
            # Decode
            generated_text = self.processor.batch_decode(
                outputs, 
                skip_special_tokens=True,
                clean_up_tokenization_spaces=False
            )[0]
            
            print("\n" + "="*80)
            print("🧠 MODEL OUTPUT (Thinking Process):")
            print("="*80)
            print(generated_text)
            print("="*80 + "\n")
            
            return self._extract_json_from_text(generated_text)
            
        except Exception as e:
            print(f"❌ Vision processing failed: {e}")
            import traceback
            traceback.print_exc()
            return None


if __name__ == "__main__":
    print("Schema-to-Service Vision Processor")
    print("Transforms whiteboard diagrams into infrastructure code")
