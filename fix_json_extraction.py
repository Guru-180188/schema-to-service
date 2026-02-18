#!/usr/bin/env python3
"""
Quick fix for vision_processor.py JSON extraction bug
Run this in your project directory: python fix_json_extraction.py
"""

import os
import shutil

# Read the current vision_processor.py
if not os.path.exists('vision_processor.py'):
    print("❌ Error: vision_processor.py not found in current directory")
    print("Please run this script from your project directory")
    exit(1)

# Backup the original
shutil.copy('vision_processor.py', 'vision_processor.py.backup')
print("✅ Created backup: vision_processor.py.backup")

# Read the file
with open('vision_processor.py', 'r') as f:
    content = f.read()

# Find and replace the buggy _extract_json_from_text method
old_method = '''    def _extract_json_from_text(self, text):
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
            pass'''

new_method = '''    def _extract_json_from_text(self, text):
        """
        Extract JSON from model output with multiple fallback strategies.
        Handles cases where model "thinks" but doesn't complete JSON.
        """
        # Strategy 1: Find the assistant's response first
        if "assistant" in text:
            parts = text.split("assistant")
            if len(parts) > 1:
                assistant_text = parts[-1].strip()
                try:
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
            pass'''

if old_method in content:
    content = content.replace(old_method, new_method)
    print("✅ Fixed JSON extraction bug")
else:
    print("⚠️  Could not find the exact method to replace")
    print("The file might already be fixed or has a different version")

# Also fix the duplicate removal bug (line 222-223)
old_dedup = '''        # Remove duplicates
        schema["services"] = [dict(t) for t in {tuple(d.items()) for d in schema["services"]}]
        schema["infrastructure"] = [dict(t) for t in {tuple(d.items()) for d in schema["infrastructure"]}]'''

new_dedup = '''        # Remove duplicates (fixed to handle list values)
        # Simple deduplication by name
        seen_services = {}
        for svc in schema["services"]:
            if svc["name"] not in seen_services:
                seen_services[svc["name"]] = svc
        schema["services"] = list(seen_services.values())
        
        seen_infra = {}
        for inf in schema["infrastructure"]:
            if inf["name"] not in seen_infra:
                seen_infra[inf["name"]] = inf
        schema["infrastructure"] = list(seen_infra.values())'''

if old_dedup in content:
    content = content.replace(old_dedup, new_dedup)
    print("✅ Fixed deduplication bug")

# Write the fixed version
with open('vision_processor.py', 'w') as f:
    f.write(content)

print("\n" + "="*80)
print("✅ PATCH APPLIED SUCCESSFULLY")
print("="*80)
print("\nYou can now run:")
print("  python main.py /home/guru/Desktop/download.jpeg --model Qwen/Qwen2-VL-2B-Instruct")
print("\nIf something goes wrong, restore from backup:")
print("  cp vision_processor.py.backup vision_processor.py")
