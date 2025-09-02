"""
Flowcharts Routes
Handles flowchart builder, AI generation, and testing
"""
from flask import render_template, request, jsonify, current_app, session
from app.flowcharts import bp
from app.models import FlowchartTemplate, TestPathwayChatLog
from app.flowcharts.services import generate_ai_flowchart, save_flowchart_template

@bp.route('/flow-builder')
def flow_builder():
    """Visual flowchart builder interface"""
    from flask import session
    from app.models import FlowchartTemplate
    from app.whatsapp.services import get_waba_options_for_user, get_active_waba_id
    from app.models import WhatsAppBusinessAccount, PhoneNumber
    from app.extensions import db
    
    user_id = session.get('user_id')
    selected_waba_id = session.get('waba_id')  # Get selected WABA from session
    flowchart_id = None
    phone_number = None
    waba_id = None
    
    if user_id:
        try:
            # If there's a selected WABA in session, filter by both user_id AND waba_id
            if selected_waba_id:
                # Get the most recent saved flowchart for this user AND selected WABA
                recent_flowchart = FlowchartTemplate.query.filter_by(
                    user_id=user_id,
                    waba_id=selected_waba_id,
                    is_saved=True
                ).order_by(FlowchartTemplate.updated_at.desc()).first()
                
                if recent_flowchart:
                    flowchart_id = recent_flowchart.id
                    phone_number = recent_flowchart.display_phone_number
                    waba_id = recent_flowchart.waba_id
                    current_app.logger.info(f"✅ Loading flowchart {flowchart_id} for user {user_id} and WABA {selected_waba_id}")
                else:
                    current_app.logger.info(f"📝 No saved flowchart found for user {user_id} and WABA {selected_waba_id}")
                    
                # If no flowchart found for this WABA, try to get phone number from WABA directly
                if not phone_number:
                    try:
                        # Get WABA internal ID first, then find phone number
                        from app.models import WhatsAppBusinessAccount
                        waba_record = WhatsAppBusinessAccount.query.filter_by(waba_id=selected_waba_id).first()
                        if waba_record:
                            phone_record = PhoneNumber.query.filter_by(
                                waba_internal_id=waba_record.waba_internal_id
                            ).first()
                            if phone_record:
                                phone_number = phone_record.display_phone_number
                                current_app.logger.info(f"✅ Using phone number {phone_number} from WABA {selected_waba_id}")
                    except Exception as phone_error:
                        current_app.logger.warning(f"⚠️ Could not get phone number for WABA {selected_waba_id}: {phone_error}")
            else:
                # Fallback: No WABA selected, get most recent flowchart for user
                recent_flowchart = FlowchartTemplate.query.filter_by(
                    user_id=user_id,
                    is_saved=True
                ).order_by(FlowchartTemplate.updated_at.desc()).first()
                
                if recent_flowchart:
                    flowchart_id = recent_flowchart.id
                    phone_number = recent_flowchart.display_phone_number
                    waba_id = recent_flowchart.waba_id
                    current_app.logger.info(f"✅ Loading most recent flowchart {flowchart_id} for user {user_id} (no WABA selected)")
                else:
                    current_app.logger.info(f"📝 No saved flowchart found for user {user_id}")
                
        except Exception as e:
            current_app.logger.error(f"❌ Error loading flowchart: {str(e)}")
    
    return render_template('flow_builder.html', 
                         flowchart_id=flowchart_id,
                         phone_number=phone_number,
                         pathway_id=flowchart_id,
                         api_key='Present',
                         user_email=session.get('user_email', 'Unknown'),
                         selected_waba_id=selected_waba_id)

@bp.route('/ai-generator')
def ai_generator():
    """AI flowchart generation interface"""
    return render_template('ai_generator.html')

@bp.route('/generate-ai-flowchart', methods=['POST'])
def generate_flowchart():
    """Generate flowchart using AI"""
    try:
        data = request.get_json()
        goal = data.get('goal', '')
        use_case = data.get('use_case', '')
        model = data.get('model', 'openai/gpt-4o-mini')
        
        # Use use_case as the main prompt since it contains the full prompt
        prompt = use_case or goal
        
        if not prompt:
            return jsonify({'error': 'Goal or use case is required'}), 400
        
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
    from flask import request, session, current_app
    from app.models import FlowchartTemplate
    import json
    
    # Get pathway_id from query parameters
    pathway_id = request.args.get('pathway_id')
    if not pathway_id:
        current_app.logger.error("❌ Test Pathway: No pathway_id provided")
        return "Error: No pathway ID provided", 400
    
    # Get current user ID from session
    current_user_id = session.get('user_id')
    if not current_user_id:
        current_app.logger.error("❌ Test Pathway: User not authenticated")
        return "Error: User not authenticated", 401
    
    # Load flowchart from database
    flowchart = FlowchartTemplate.query.filter_by(
        id=pathway_id,
        user_id=current_user_id
    ).first()
    
    if not flowchart:
        current_app.logger.error(f"❌ Test Pathway: Flowchart {pathway_id} not found for user {current_user_id}")
        return "Error: Flowchart not found", 404
    
    current_app.logger.info(f"✅ Test Pathway: Loading flowchart {pathway_id} for user {current_user_id}")
    
    # Parse flowchart data
    try:
        flowchart_data = json.loads(flowchart.flowchart_json) if flowchart.flowchart_json else {}
    except json.JSONDecodeError:
        current_app.logger.error(f"❌ Test Pathway: Invalid JSON in flowchart {pathway_id}")
        flowchart_data = {}
    
    return render_template('test_pathway.html', 
                         flowchart=flowchart,
                         flowchart_data=flowchart_data,
                         pathway_id=pathway_id,
                         phone_number=flowchart.display_phone_number or "+1234567890",
                         waba_id=flowchart.waba_id or "default_waba",
                         user_email=flowchart.user_email or session.get('user_email', 'test@example.com'))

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
        
        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            current_app.logger.warning(f"❌ API: No user in session")
            return jsonify({'error': 'User not authenticated'}), 401

        # Ensure user ID is string for consistent comparison
        current_user_id = str(current_user_id).strip()

        current_app.logger.info(f"🔍 API: Loading flowchart {flowchart_id} for user {current_user_id}")

        # Query the flowchart using direct filter_by instead of session.get
        flowchart = FlowchartTemplate.query.filter_by(id=flowchart_id).first()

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
                'flowchart_json': flowchart_data,
                'is_saved': flowchart.is_saved,
                'created_at': flowchart.created_at.isoformat() if flowchart.created_at else None,
                'updated_at': flowchart.updated_at.isoformat() if flowchart.updated_at else None
            }
        })

    except Exception as e:
        current_app.logger.error(f"❌ API: Error loading flowchart {flowchart_id}: {str(e)}")
        return jsonify({'error': 'Failed to load flowchart'}), 500