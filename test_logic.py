import os
import json
from code_generator import CodeGenerator

def test_generation():
    print("🧪 Testing Code Generation Logic...")
    
    # Mock schema that might come from Qwen3-VL
    mock_schema = {
        "services": [
            {"name": "FastAPI Backend", "type": "FastAPI", "dependencies": ["PostgreSQL DB", "Redis Cache"]}
        ],
        "infrastructure": [
            {"name": "PostgreSQL DB", "type": "PostgreSQL"},
            {"name": "Redis Cache", "type": "Redis"}
        ]
    }
    
    output_dir = "test_output"
    generator = CodeGenerator(output_dir=output_dir)
    generator.generate_all(mock_schema)
    
    # Verify files
    expected_files = [
        "docker-compose.yml",
        "main.tf",
        "fastapi-backend/main.py",
        "fastapi-backend/Dockerfile"
    ]
    
    all_passed = True
    for f in expected_files:
        path = os.path.join(output_dir, f)
        if os.path.exists(path):
            print(f"✅ Found: {path}")
        else:
            print(f"❌ Missing: {path}")
            all_passed = False
            
    if all_passed:
        print("\n✨ Generation logic test PASSED!")
    else:
        print("\n❌ Generation logic test FAILED!")

if __name__ == "__main__":
    test_generation()
