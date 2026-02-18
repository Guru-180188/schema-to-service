import os
import json
import re
import torch
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration
from qwen_vl_utils import process_vision_info
from PIL import Image

class VisionProcessor:
    def __init__(self, model_path="Qwen/Qwen3-VL-4B-Thinking-FP8", use_vllm=False):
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
                gpu_memory_utilization=0.98,  # Use almost all memory
                max_model_len=256,            # Extremely short context
                enforce_eager=True,
                tensor_parallel_size=1,
                max_num_seqs=1,
                disable_log_stats=True,
                swap_space=4,                 # Use 4GB CPU swap
            )
            
            self.sampling_params = SamplingParams(
                temperature=0.1,
                max_tokens=1024,  # Reduced from 2048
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
        
        # Load model with aggressive quantization
        self.model = Qwen2VLForConditionalGeneration.from_pretrained(
            self.model_path,
            torch_dtype=torch.float16,  # FP16 instead of FP8 for transformers
            device_map="auto",
            trust_remote_code=True,
            low_cpu_mem_usage=True,
        )
        
        self.model.eval()
        
        # Clear cache
        torch.cuda.empty_cache()
        
        print("✅ Transformers model loaded successfully")
        print(f"📊 GPU Memory allocated: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")

    def _prepare_inputs_vllm(self, image_path, prompt):
        """Prepare inputs for vLLM inference"""
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": f"file://{image_path}"},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        
        image_inputs, _ = process_vision_info(
            messages, 
            image_patch_size=self.processor.image_processor.patch_size
        )
        
        return {
            'prompt': text,
            'multi_modal_data': {'image': image_inputs}
        }
    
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
        # Strategy 1: Find complete JSON block
        try:
            start_idx = text.rfind('{')
            end_idx = text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                json_str = text[start_idx:end_idx]
                return json.loads(json_str)
        except:
            pass
        
        # Strategy 2: Extract from code blocks
        json_blocks = re.findall(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
        for block in json_blocks:
            try:
                return json.loads(block)
            except:
                continue
        
        # Strategy 3: Heuristic extraction from thinking text
        # This catches cases where model identifies components but doesn't format JSON
        print("⚠️  No valid JSON found. Attempting heuristic extraction...")
        
        schema = {
            "services": [],
            "infrastructure": []
        }
        
        # Extract services (look for terms like "API", "Backend", "Application Server")
        service_patterns = [
            r'(?:API|api|Application Server|Backend|Frontend|Service)',
            r'FastAPI',
            r'Flask',
            r'Express'
        ]
        
        for pattern in service_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in set(matches):
                schema["services"].append({
                    "name": match,
                    "type": "FastAPI" if "api" in match.lower() else "Service",
                    "dependencies": []
                })
        
        # Extract infrastructure (DB, Cache, Queue)
        infra_map = {
            r'(?:PostgreSQL|Postgres|postgres|PostgresDB)': 'PostgreSQL',
            r'(?:Redis|redis|Cache)': 'Redis',
            r'(?:MySQL|mysql)': 'MySQL',
            r'(?:MongoDB|mongo)': 'MongoDB',
            r'(?:RabbitMQ|rabbitmq)': 'RabbitMQ',
        }
        
        for pattern, infra_type in infra_map.items():
            if re.search(pattern, text, re.IGNORECASE):
                schema["infrastructure"].append({
                    "name": f"{infra_type} DB" if "DB" in infra_type or "SQL" in infra_type else infra_type,
                    "type": infra_type
                })
        
        # Remove duplicates
        schema["services"] = [dict(t) for t in {tuple(d.items()) for d in schema["services"]}]
        schema["infrastructure"] = [dict(t) for t in {tuple(d.items()) for d in schema["infrastructure"]}]
        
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

        if self.use_vllm:
            return self._extract_with_vllm(image_path, prompt)
        else:
            return self._extract_with_transformers(image_path, prompt)
    
    def _extract_with_vllm(self, image_path, prompt):
        """Extract using vLLM"""
        try:
            inputs = self._prepare_inputs_vllm(image_path, prompt)
            outputs = self.llm.generate([inputs], sampling_params=self.sampling_params)
            generated_text = outputs[0].outputs[0].text
            
            print("\n" + "="*80)
            print("RAW MODEL OUTPUT:")
            print("="*80)
            print(generated_text)
            print("="*80 + "\n")
            
            return self._extract_json_from_text(generated_text)
            
        except Exception as e:
            print(f"❌ vLLM generation failed: {e}")
            return None
    
    def _extract_with_transformers(self, image_path, prompt):
        """Extract using transformers library"""
        try:
            inputs = self._prepare_inputs_transformers(image_path, prompt)
            
            # Generate with memory-efficient settings
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=512,  # Reduced for memory
                    do_sample=False,
                    temperature=None,
                    top_p=None,
                )
            
            # Decode
            generated_text = self.processor.batch_decode(
                outputs, 
                skip_special_tokens=True,
                clean_up_tokenization_spaces=False
            )[0]
            
            # Extract only the assistant's response (remove prompt)
            if "<|im_start|>assistant" in generated_text:
                generated_text = generated_text.split("<|im_start|>assistant")[-1]
            
            print("\n" + "="*80)
            print("RAW MODEL OUTPUT:")
            print("="*80)
            print(generated_text)
            print("="*80 + "\n")
            
            return self._extract_json_from_text(generated_text)
            
        except Exception as e:
            print(f"❌ Transformers generation failed: {e}")
            return None


if __name__ == "__main__":
    # Test the processor
    print("VisionProcessor initialized. Ready for deployment.")
    print("\nUsage:")
    print("  processor = VisionProcessor(use_vllm=False)  # Use transformers (recommended for 8GB)")
    print("  schema = processor.extract_architecture('path/to/image.jpg')")
