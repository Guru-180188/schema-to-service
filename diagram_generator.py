import os
from graphviz import Digraph
from PIL import Image, ImageDraw, ImageFont

class DiagramGenerator:
    """Generate visual architecture diagrams from schema"""
    
    def __init__(self, output_dir="output"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def generate_graphviz_diagram(self, schema, filename="architecture_diagram"):
        """
        Generate a professional architecture diagram using Graphviz
        
        Args:
            schema: The architecture schema dict
            filename: Output filename (without extension)
        
        Returns:
            Path to generated PNG file
        """
        dot = Digraph(comment='System Architecture', format='png')
        
        # Set graph attributes for better appearance
        dot.attr(rankdir='TB')  # Top to bottom
        dot.attr('node', shape='box', style='rounded,filled', fontname='Arial')
        dot.attr('graph', bgcolor='white', pad='0.5', nodesep='0.8', ranksep='1.0')
        
        # Add services (applications/APIs)
        services = schema.get('services', [])
        for i, service in enumerate(services):
            name = service['name']
            svc_type = service.get('type', 'Service')
            
            # Choose color based on type
            if 'API' in svc_type or 'FastAPI' in svc_type:
                color = '#4CAF50'  # Green for APIs
            elif 'Web' in name or 'Frontend' in name:
                color = '#2196F3'  # Blue for web/frontend
            else:
                color = '#FF9800'  # Orange for other services
            
            label = f"{name}\\n({svc_type})"
            dot.node(f'service_{i}', label, fillcolor=color, fontcolor='white')
        
        # Add infrastructure (databases, caches, queues)
        infrastructure = schema.get('infrastructure', [])
        for i, infra in enumerate(infrastructure):
            name = infra['name']
            infra_type = infra.get('type', 'Infrastructure')
            
            # Choose shape and color based on type
            if 'PostgreSQL' in infra_type or 'MySQL' in infra_type or 'DB' in name:
                color = '#9C27B0'  # Purple for databases
                shape = 'cylinder'
            elif 'Redis' in infra_type or 'Cache' in name:
                color = '#F44336'  # Red for cache
                shape = 'cylinder'
            elif 'Queue' in name or 'RabbitMQ' in infra_type:
                color = '#FF5722'  # Deep orange for queues
                shape = 'box'
            else:
                color = '#607D8B'  # Gray for other infrastructure
                shape = 'box'
            
            label = f"{name}\\n({infra_type})"
            dot.node(f'infra_{i}', label, fillcolor=color, fontcolor='white', shape=shape)
        
        # Add dependencies (arrows between components)
        for i, service in enumerate(services):
            dependencies = service.get('dependencies', [])
            for dep in dependencies:
                # Find the dependency in infrastructure or other services
                for j, infra in enumerate(infrastructure):
                    if infra['name'] == dep or dep in infra['name']:
                        dot.edge(f'service_{i}', f'infra_{j}', label='uses')
                
                # Check if dependency is another service
                for j, other_service in enumerate(services):
                    if i != j and (other_service['name'] == dep or dep in other_service['name']):
                        dot.edge(f'service_{i}', f'service_{j}', label='calls')
        
        # Add a legend
        with dot.subgraph(name='cluster_legend') as legend:
            legend.attr(label='Legend', fontsize='10', style='dashed')
            legend.node('legend_api', 'API Service', fillcolor='#4CAF50', fontcolor='white')
            legend.node('legend_web', 'Web Service', fillcolor='#2196F3', fontcolor='white')
            legend.node('legend_db', 'Database', fillcolor='#9C27B0', fontcolor='white', shape='cylinder')
            legend.node('legend_cache', 'Cache', fillcolor='#F44336', fontcolor='white', shape='cylinder')
        
        # Render to file
        output_path = os.path.join(self.output_dir, filename)
        dot.render(output_path, cleanup=True)
        
        png_path = f"{output_path}.png"
        print(f"📊 Generated architecture diagram: {png_path}")
        return png_path
    
    def generate_simple_diagram(self, schema, filename="architecture_simple.png"):
        """
        Generate a simple diagram using PIL (fallback if Graphviz fails)
        
        Args:
            schema: The architecture schema dict
            filename: Output filename
        
        Returns:
            Path to generated PNG file
        """
        # Calculate image size based on number of components
        services = schema.get('services', [])
        infrastructure = schema.get('infrastructure', [])
        
        num_components = len(services) + len(infrastructure)
        width = 800
        height = max(600, num_components * 100 + 200)
        
        # Create image
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to use a nice font
        try:
            font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            font_normal = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        except:
            font_title = ImageFont.load_default()
            font_normal = ImageFont.load_default()
        
        # Draw title
        draw.text((20, 20), "System Architecture Diagram", fill='black', font=font_title)
        
        y_offset = 80
        
        # Draw services
        if services:
            draw.text((20, y_offset), "Services:", fill='#4CAF50', font=font_title)
            y_offset += 40
            
            for service in services:
                name = service['name']
                svc_type = service.get('type', 'Service')
                
                # Draw box
                draw.rectangle([40, y_offset, 400, y_offset + 60], outline='#4CAF50', fill='#E8F5E9', width=2)
                draw.text((60, y_offset + 10), name, fill='black', font=font_normal)
                draw.text((60, y_offset + 35), f"Type: {svc_type}", fill='gray', font=font_normal)
                
                y_offset += 80
        
        # Draw infrastructure
        if infrastructure:
            y_offset += 20
            draw.text((20, y_offset), "Infrastructure:", fill='#9C27B0', font=font_title)
            y_offset += 40
            
            for infra in infrastructure:
                name = infra['name']
                infra_type = infra.get('type', 'Infrastructure')
                
                # Draw box
                draw.rectangle([40, y_offset, 400, y_offset + 60], outline='#9C27B0', fill='#F3E5F5', width=2)
                draw.text((60, y_offset + 10), name, fill='black', font=font_normal)
                draw.text((60, y_offset + 35), f"Type: {infra_type}", fill='gray', font=font_normal)
                
                y_offset += 80
        
        # Add footer
        draw.text((20, height - 40), "Generated by Schema-to-Service", fill='gray', font=font_normal)
        
        # Save image
        output_path = os.path.join(self.output_dir, filename)
        img.save(output_path)
        
        print(f"📊 Generated simple diagram: {output_path}")
        return output_path
    
    def generate_all_diagrams(self, schema):
        """Generate all available diagram formats"""
        diagrams = []
        
        # Try Graphviz first (better quality)
        try:
            path = self.generate_graphviz_diagram(schema)
            diagrams.append(path)
        except Exception as e:
            print(f"⚠️  Could not generate Graphviz diagram: {e}")
        
        # Always generate simple diagram as backup
        try:
            path = self.generate_simple_diagram(schema)
            diagrams.append(path)
        except Exception as e:
            print(f"⚠️  Could not generate simple diagram: {e}")
        
        return diagrams


if __name__ == "__main__":
    # Test with sample schema
    sample_schema = {
        "services": [
            {"name": "API Gateway", "type": "FastAPI", "dependencies": ["User DB", "Redis Cache"]},
            {"name": "Auth Service", "type": "FastAPI", "dependencies": ["User DB"]}
        ],
        "infrastructure": [
            {"name": "User DB", "type": "PostgreSQL"},
            {"name": "Redis Cache", "type": "Redis"}
        ]
    }
    
    generator = DiagramGenerator(output_dir="test_diagrams")
    diagrams = generator.generate_all_diagrams(sample_schema)
    print(f"\n✅ Generated {len(diagrams)} diagrams:")
    for d in diagrams:
        print(f"   - {d}")
