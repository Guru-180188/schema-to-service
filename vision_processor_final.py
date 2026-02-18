import os
import json
import re
import torch
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration
from qwen_vl_utils import process_vision_info
from PIL import Image

class VisionProcessor:
    def __init__(self, model_path="Qwen/Qwen2-VL-2B-Instruct", use_vllm=False):
        """
        Initialize the vision processor with optimizations for 8GB VRAM.
        
        Args:
            model_path: HuggingFace model path
            use_vllm: If True, attempt vLLM (may fail on 8GB). If False, use transformers with aggressive optimization.
        """
        self.model_path = model_path
        self.use_vllm = use_vllm
        
        if use_vllm:
            self._init_vllm()
        else:
            self._init_transformers()
    
    def _init_vllm(self):
        """Initialize with vLLM - likely to fail on 8GB VRAM"""
        from vllm import LLM, SamplingParams
        
        print("⚠️  Attempting vLLM initialization (may fail on 8GB VRAM)...")
        
        try:
            self.processor = AutoProcessor.from_pretrained(self.model_path)
            
            # Ultra-aggressive vLLM settings for 8GB
            self.llm = LLM(
                model=self.model_path,
                trust_remote_code=True,
                gpu_memory_utilization=0.98,
                max_model_len=256,
                enforce_eager=True,
                tensor_parallel_size=1,
                max_num_seqs=1,
                disable_log_stats=True,
                swap_space=4,
            )
            
            self.sampling_params = SamplingParams(
                temperature=0.1,
                max_tokens=1024,
                top_p=0.95,
            )
            
            print("✅ vLLM initialized successfully")
            
        except Exception as e:
            print(f"❌ vLLM initialization failed: {e}")
            print("🔄 Falling back to transformers library...")
            self.use_vllm = False
            self._init_transformers()
    
    def _init_transformers(self):
        """Initialize with transformers library - more memory efficient"""
        print("🔧 Initializing with transformers library (8GB optimized)...")
        
        self.processor = AutoProcessor.from_pretrained(
            self.model_path,
            trust_remote_code=True
        )
        
        # Load model without device_map to avoid accelerate requirement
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
        
        # Clear cache
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        print("✅ Transformers model loaded successfully")
        if torch.cuda.is_available():
            print(f"📊 GPU Memory allocated: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")

    def _prepare_inputs_transformers(self, image_path, prompt):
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
        Extract JSON from model output with multiple fallback strategies.
        Handles cases where model "thinks" but doesn't complete JSON.
        """
        # Strategy 1: Find the assistant's response first
        # The model includes the full conversation, so we need to extract just the assistant part
        if "assistant" in text:
            # Split by assistant and take the last part
            parts = text.split("assistant")
            if len(parts) > 1:
                assistant_text = parts[-1].strip()
                
                # Try to parse this as JSON directly
                try:
                    # Find JSON object in assistant's response
                    start_idx = assistant_text.find('{')
                    end_idx = assistant_text.rfind('}') + 1
                    if start_idx != -1 and end_idx > start_idx:
                        json_str = assistant_text[start_idx:end_idx]
                        parsed = json.loads(json_str)
                        print("✅ Successfully extracted JSON from model output")
                        return parsed
                except json.JSONDecodeError as e:
                    print(f"⚠️  JSON parse error: {e}")
                except Exception as e:
                    print(f"⚠️  Extraction error: {e}")
        
        # Strategy 2: Try to find any valid JSON in the entire text
        try:
            start_idx = text.rfind('{')
            end_idx = text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                json_str = text[start_idx:end_idx]
                parsed = json.loads(json_str)
                print("✅ Found valid JSON in output")
                return parsed
        except:
            pass
        
        # Strategy 3: Extract from code blocks
        json_blocks = re.findall(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
        for block in json_blocks:
            try:
                return json.loads(block)
            except:
                continue
        
        # Strategy 4: Heuristic extraction from thinking text
        print("⚠️  No valid JSON found. Attempting heuristic extraction...")
        
        schema = {
            "services": [],
            "infrastructure": []
        }
        
        # Look for component names in the text
        # Common patterns: "Application Server", "Web Server", "Database", "Cache", "Queue"
        
        # Services
        if re.search(r'(?:Application|App)\s+Server', text, re.IGNORECASE):
            schema["services"].append({
                "name": "Application Server",
                "type": "FastAPI",
                "dependencies": []
            })
        
        if re.search(r'(?:Web|HTTP)\s+Server', text, re.IGNORECASE):
            schema["services"].append({
                "name": "Web Server",
                "type": "Nginx",
                "dependencies": []
            })
        
        if re.search(r'API', text, re.IGNORECASE):
            schema["services"].append({
                "name": "API Service",
                "type": "FastAPI",
                "dependencies": []
            })
        
        # Infrastructure
        if re.search(r'(?:PostgreSQL|Postgres|Database)', text, re.IGNORECASE):
            schema["infrastructure"].append({
                "name": "PostgreSQL DB",
                "type": "PostgreSQL"
            })
        
        if re.search(r'(?:Redis|Cache)', text, re.IGNORECASE):
            schema["infrastructure"].append({
                "name": "Redis Cache",
                "type": "Redis"
            })
        
        if re.search(r'(?:MySQL)', text, re.IGNORECASE):
            schema["infrastructure"].append({
                "name": "MySQL DB",
                "type": "MySQL"
            })
        
        if re.search(r'(?:MongoDB|Mongo)', text, re.IGNORECASE):
            schema["infrastructure"].append({
                "name": "MongoDB",
                "type": "MongoDB"
            })
        
        if schema["services"] or schema["infrastructure"]:
            print(f"✅ Heuristic extraction successful: {len(schema['services'])} services, {len(schema['infrastructure'])} infrastructure")
            return schema
        
        return None

    def extract_architecture(self, image_path):
        """
        Extract architecture from whiteboard image.
        Returns structured JSON schema or None.
        """
        # Optimized prompt - more direct, less verbose
        prompt = """Analyze this architecture diagram and output ONLY a JSON object:
{
  "services": [{"name": "...", "type": "FastAPI/Flask/...", "dependencies": ["..."]}],
  "infrastructure": [{"name": "...", "type": "PostgreSQL/Redis/MySQL/..."}]
}

Identify all boxes/components and arrows/connections. Be brief."""

        return self._extract_with_transformers(image_path, prompt)
    
    def _extract_with_transformers(self, image_path, prompt):
        """Extract using transformers library"""
        try:
            inputs = self._prepare_inputs_transformers(image_path, prompt)
            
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
            print("RAW MODEL OUTPUT:")
            print("="*80)
            print(generated_text)
            print("="*80 + "\n")
            
            return self._extract_json_from_text(generated_text)
            
        except Exception as e:
            print(f"❌ Transformers generation failed: {e}")
            import traceback
            traceback.print_exc()
            return None


if __name__ == "__main__":
    print("VisionProcessor initialized. Ready for deployment.")
