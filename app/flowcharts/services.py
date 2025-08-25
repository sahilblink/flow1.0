"""
Flowcharts Services
Business logic for flowchart generation and management
"""
import json
import uuid
from datetime import datetime
from flask import current_app
from app.extensions import db
from app.flowcharts.models import FlowchartTemplate

def generate_ai_flowchart(prompt):
    """Generate flowchart using AI (OpenRouter)"""
    try:
        # Get OpenRouter API key
        api_key = current_app.config.get('OPENROUTER_API_KEY')
        
        if not api_key or api_key in ['your-openrouter-key-here', '']:
            return {'success': False, 'error': 'OpenRouter API key not configured'}
        
        # For now, return a sample flowchart
        # In production, this would call the OpenRouter API
        sample_flowchart = {
            "nodes": [
                {
                    "id": "start",
                    "type": "greeting",
                    "data": {"label": "Welcome! How can I help you today?"},
                    "position": {"x": 100, "y": 100}
                },
                {
                    "id": "response",
                    "type": "response",
                    "data": {"label": "Thank you for your message!"},
                    "position": {"x": 100, "y": 200}
                }
            ],
            "edges": [
                {
                    "id": "edge-1",
                    "source": "start",
                    "target": "response"
                }
            ]
        }
        
        current_app.logger.info(f"✅ Generated AI flowchart for prompt: {prompt[:50]}")
        
        return {
            'success': True,
            'flowchart': sample_flowchart,
            'message': 'Flowchart generated successfully'
        }
        
    except Exception as e:
        current_app.logger.error(f"❌ AI flowchart generation error: {str(e)}")
        return {'success': False, 'error': str(e)}

def save_flowchart_template(data, user_email):
    """Save flowchart template to database"""
    try:
        flowchart_json = data.get('flowchart_json', '{}')
        name = data.get('name', f'Flowchart {datetime.utcnow().strftime("%Y-%m-%d %H:%M")}')
        description = data.get('description', '')
        
        # Create new flowchart template
        template = FlowchartTemplate(
            id=str(uuid.uuid4()),
            user_email=user_email,
            name=name,
            description=description,
            flowchart_json=flowchart_json if isinstance(flowchart_json, str) else json.dumps(flowchart_json),
            is_saved=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(template)
        db.session.commit()
        
        current_app.logger.info(f"✅ Saved flowchart: {name} for user: {user_email}")
        
        return {
            'success': True,
            'id': template.id,
            'message': 'Flowchart saved successfully'
        }
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Save flowchart error: {str(e)}")
        return {'success': False, 'error': str(e)}