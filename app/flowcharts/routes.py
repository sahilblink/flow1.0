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

@bp.route('/api/flowchart/<flowchart_id>', methods=['GET'])
def api_get_flowchart(flowchart_id):
    """Get flowchart by ID with user-only filtering"""
    try:
        import json
        from app.flowcharts.models import FlowchartTemplate
        from app.extensions import db

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Ensure user ID is string for consistent comparison
        current_user_id = str(current_user_id).strip()

        current_app.logger.info(f"🔍 API: Loading flowchart {flowchart_id} for user {current_user_id}")

        # Query the flowchart using only the flowchart ID
        flowchart = db.session.get(FlowchartTemplate, flowchart_id)

        if not flowchart:
            current_app.logger.warning(f"❌ API: Flowchart {flowchart_id} not found")
            return jsonify({'error': 'Flowchart not found'}), 404

        # Ensure flowchart user_id is also string for comparison
        flowchart_user_id = str(flowchart.user_id).strip() if flowchart.user_id else None

        # Check if the flowchart.user_id matches the current session's user ID
        if flowchart_user_id != current_user_id:
            current_app.logger.warning(f"❌ API: Access denied - Flowchart {flowchart_id} belongs to user '{flowchart_user_id}', not '{current_user_id}'")
            return jsonify({'error': 'Access denied'}), 403

        current_app.logger.info(f"✅ API: Flowchart {flowchart_id} access granted for user {current_user_id}")

        # Parse flowchart JSON data
        try:
            flowchart_data = json.loads(flowchart.flowchart_json)
        except json.JSONDecodeError as e:
            current_app.logger.error(f"❌ API: Invalid JSON in flowchart {flowchart_id}: {str(e)}")
            return jsonify({'error': 'Invalid flowchart data'}), 500

        return jsonify({
            'success': True,
            'flowchart': {
                'id': flowchart.id,
                'name': flowchart.name,
                'user_id': flowchart.user_id,
                'data': flowchart_data,
                'is_saved': flowchart.is_saved,
                'created_at': flowchart.created_at.isoformat() if flowchart.created_at else None,
                'updated_at': flowchart.updated_at.isoformat() if flowchart.updated_at else None
            }
        })

    except Exception as e:
        current_app.logger.error(f"❌ API: Error loading flowchart {flowchart_id}: {str(e)}")
        return jsonify({'error': 'Failed to load flowchart'}), 500