"""
Flowcharts Routes
Handles flowchart builder, AI generation, and testing
"""
from flask import render_template, request, jsonify, current_app, session
from app.flowcharts import bp
from app.flowcharts.models import FlowchartTemplate, TestPathwayChatLog
from app.flowcharts.services import generate_ai_flowchart, save_flowchart_template

@bp.route('/flow-builder')
def flow_builder():
    """Visual flowchart builder interface"""
    return render_template('flow_builder.html')

@bp.route('/ai-generator')
def ai_generator():
    """AI flowchart generation interface"""
    return render_template('ai_generator.html')

@bp.route('/generate-ai-flowchart', methods=['POST'])
def generate_flowchart():
    """Generate flowchart using AI"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Generate flowchart using AI
        result = generate_ai_flowchart(prompt)
        
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"❌ Generate flowchart error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/save-flowchart', methods=['POST'])
def save_flowchart():
    """Save flowchart template"""
    try:
        data = request.get_json()
        user_email = session.get('user_email', '')
        
        if not user_email:
            return jsonify({'error': 'User not authenticated'}), 401
        
        # Save flowchart
        result = save_flowchart_template(data, user_email)
        
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"❌ Save flowchart error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/test-pathway')
def test_pathway():
    """Flowchart testing interface"""
    return render_template('test_pathway.html')

@bp.route('/test-pathway/generate-response', methods=['POST'])
def generate_test_response():
    """Generate AI response for test pathway"""
    try:
        data = request.get_json()
        # Implement test response logic
        return jsonify({'response': 'Test response generated'})
        
    except Exception as e:
        current_app.logger.error(f"❌ Test response error: {str(e)}")
        return jsonify({'error': str(e)}), 500