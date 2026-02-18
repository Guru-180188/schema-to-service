import os
import yaml

class CodeGenerator:
    def __init__(self, output_dir="output"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # Initialize diagram generator
        try:
            from diagram_generator import DiagramGenerator
            self.diagram_gen = DiagramGenerator(output_dir=output_dir)
        except ImportError:
            print("⚠️  Diagram generator not available (missing dependencies)")
            self.diagram_gen = None

    def generate_all(self, schema):
        """Generate all outputs: code + diagrams"""
        self.generate_docker_compose(schema)
        self.generate_terraform(schema)
        self.generate_boilerplate(schema)
        
        # Generate visual diagrams
        if self.diagram_gen:
            try:
                diagrams = self.diagram_gen.generate_all_diagrams(schema)
                return diagrams
            except Exception as e:
                print(f"⚠️  Could not generate diagrams: {e}")
        
        return []

    def generate_docker_compose(self, schema):
        compose = {"version": "3.8", "services": {}}
        
        # Add infrastructure (DBs, Redis, etc.)
        for infra in schema.get("infrastructure", []):
            name = infra["name"].lower().replace(" ", "-")
            itype = infra["type"].lower()
            
            if "postgres" in itype:
                compose["services"][name] = {
                    "image": "postgres:latest",
                    "environment": ["POSTGRES_PASSWORD=password"]
                }
            elif "redis" in itype:
                compose["services"][name] = {
                    "image": "redis:alpine"
                }
            else:
                compose["services"][name] = {
                    "image": f"{itype}:latest"
                }

        # Add services (FastAPI, etc.)
        for service in schema.get("services", []):
            name = service["name"].lower().replace(" ", "-")
            compose["services"][name] = {
                "build": f"./{name}",
                "depends_on": [d.lower().replace(" ", "-") for d in service.get("dependencies", [])]
            }

        with open(os.path.join(self.output_dir, "docker-compose.yml"), "w") as f:
            yaml.dump(compose, f, default_flow_style=False)

    def generate_terraform(self, schema):
        tf_content = 'provider "aws" {\n  region = "us-east-1"\n}\n\n'
        
        for infra in schema.get("infrastructure", []):
            name = infra["name"].lower().replace(" ", "_")
            itype = infra["type"].lower()
            
            if "postgres" in itype:
                tf_content += f'resource "aws_db_instance" "{name}" {{\n  engine = "postgres"\n  instance_class = "db.t3.micro"\n  allocated_storage = 20\n}}\n\n'
            elif "redis" in itype:
                tf_content += f'resource "aws_elasticache_cluster" "{name}" {{\n  engine = "redis"\n  node_type = "cache.t3.micro"\n  num_cache_nodes = 1\n}}\n\n'

        with open(os.path.join(self.output_dir, "main.tf"), "w") as f:
            f.write(tf_content)

    def generate_boilerplate(self, schema):
        for service in schema.get("services", []):
            name = service["name"].lower().replace(" ", "-")
            s_dir = os.path.join(self.output_dir, name)
            os.makedirs(s_dir, exist_ok=True)
            
            # Simple FastAPI boilerplate
            app_code = "from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get('/')\ndef read_root():\n    return {'message': 'Hello from " + name + "'}\n"
            
            with open(os.path.join(s_dir, "main.py"), "w") as f:
                f.write(app_code)
            
            dockerfile = "FROM python:3.11-slim\nWORKDIR /app\nCOPY . .\nRUN pip install fastapi uvicorn\nCMD [\"uvicorn\", \"main:app\", \"--host\", \"0.0.0.0\", \"--port\", \"8000\"]\n"
            with open(os.path.join(s_dir, "Dockerfile"), "w") as f:
                f.write(dockerfile)

if __name__ == "__main__":
    # Test with sample schema
    sample_schema = {
        "services": [{"name": "API", "type": "FastAPI", "dependencies": ["DB"]}],
        "infrastructure": [{"name": "DB", "type": "PostgreSQL"}]
    }
    gen = CodeGenerator()
    gen.generate_all(sample_schema)
    print("Sample code generated in ./output")
