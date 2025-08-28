"""
Meta Graph API integration for WhatsApp Business API
"""
import json
import requests
from datetime import datetime
from flask import current_app
from app.extensions import db
from app.models import WhatsAppTemplate

def get_meta_access_token():
    """Get Meta access token from config"""
    return current_app.config.get('META_ACCESS_TOKEN')

def create_template_on_meta(waba_id, template_data):
    """Create template on Meta via Graph API"""
    try:
        access_token = get_meta_access_token()
        if not access_token:
            return {'success': False, 'error': 'No Meta access token configured'}
        
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        
        payload = {
            'name': template_data['name'],
            'category': template_data['category'],
            'language': template_data['language'],
            'components': template_data['components']
        }
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        current_app.logger.info(f"🚀 Submitting template '{template_data['name']}' to Meta API")
        current_app.logger.debug(f"📋 Template payload: {json.dumps(payload, indent=2)}")
        
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            current_app.logger.info(f"✅ Template submitted to Meta successfully: {result}")
            return {
                'success': True,
                'meta_template_id': result.get('id'),
                'status': result.get('status', 'PENDING')
            }
        else:
            error_data = response.json() if response.content else {}
            error_message = error_data.get('error', {}).get('message', f'HTTP {response.status_code}')
            current_app.logger.error(f"❌ Meta API error: {error_message}")
            return {
                'success': False,
                'error': f'Meta API error: {error_message}',
                'details': error_data
            }
            
    except Exception as e:
        current_app.logger.error(f"❌ Error creating template on Meta: {str(e)}")
        return {'success': False, 'error': f'Request failed: {str(e)}'}

def refresh_templates_from_meta(waba_id, user_id):
    """Refresh template statuses from Meta API"""
    try:
        access_token = get_meta_access_token()
        if not access_token:
            return {'success': False, 'error': 'No Meta access token configured'}
        
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        params = {
            'access_token': access_token,
            'fields': 'name,status,language,category,components'
        }
        
        current_app.logger.info(f"🔄 Fetching templates from Meta API for WABA {waba_id}")
        
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            meta_data = response.json()
            meta_templates = meta_data.get('data', [])
            
            current_app.logger.info(f"📋 Found {len(meta_templates)} templates on Meta")
            
            # Update local database with Meta statuses
            updated_count = 0
            for meta_template in meta_templates:
                template_name = meta_template.get('name')
                template_status = meta_template.get('status')
                
                # Find matching local template
                local_template = WhatsAppTemplate.query.filter_by(
                    name=template_name,
                    waba_id=waba_id,
                    user_id=user_id
                ).first()
                
                if local_template and local_template.status != template_status:
                    current_app.logger.info(f"🔄 Updating {template_name}: {local_template.status} → {template_status}")
                    local_template.status = template_status
                    local_template.updated_at = datetime.utcnow()
                    updated_count += 1
            
            # Retry commit with connection handling
            max_retries = 3
            for retry in range(max_retries):
                try:
                    db.session.commit()
                    break
                except Exception as e:
                    current_app.logger.warning(f"⚠️ Database commit attempt {retry + 1} failed: {str(e)}")
                    db.session.rollback()
                    if retry < max_retries - 1:
                        db.session.close()  # Reset connection
                    else:
                        raise
            
            return {
                'success': True,
                'total_meta_templates': len(meta_templates),
                'updated_templates': updated_count,
                'templates': meta_templates
            }
        else:
            error_data = response.json() if response.content else {}
            error_message = error_data.get('error', {}).get('message', f'HTTP {response.status_code}')
            current_app.logger.error(f"❌ Meta API refresh error: {error_message}")
            return {
                'success': False,
                'error': f'Meta API error: {error_message}',
                'details': error_data
            }
            
    except Exception as e:
        current_app.logger.error(f"❌ Error refreshing templates from Meta: {str(e)}")
        return {'success': False, 'error': f'Request failed: {str(e)}'}

def refresh_single_template_from_meta(waba_id, user_id, template_name):
    """Refresh single template status from Meta API"""
    try:
        access_token = get_meta_access_token()
        if not access_token:
            return {'success': False, 'error': 'No Meta access token configured'}
        
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        params = {
            'access_token': access_token,
            'name': template_name,
            'fields': 'name,status,language,category,components'
        }
        
        current_app.logger.info(f"🔄 Refreshing template '{template_name}' from Meta API")
        
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            meta_data = response.json()
            meta_templates = meta_data.get('data', [])
            
            if meta_templates:
                meta_template = meta_templates[0]
                template_status = meta_template.get('status')
                
                # Update local template
                local_template = WhatsAppTemplate.query.filter_by(
                    name=template_name,
                    waba_id=waba_id,
                    user_id=user_id
                ).first()
                
                if local_template:
                    current_app.logger.info(f"🔄 Updating {template_name}: {local_template.status} → {template_status}")
                    local_template.status = template_status
                    local_template.updated_at = datetime.utcnow()
                    db.session.commit()
                    
                    return {
                        'success': True,
                        'template': meta_template,
                        'updated': True
                    }
                else:
                    return {'success': False, 'error': 'Template not found in local database'}
            else:
                return {'success': False, 'error': 'Template not found in Meta API'}
        else:
            error_data = response.json() if response.content else {}
            error_message = error_data.get('error', {}).get('message', f'HTTP {response.status_code}')
            return {
                'success': False,
                'error': f'Meta API error: {error_message}',
                'details': error_data
            }
            
    except Exception as e:
        current_app.logger.error(f"❌ Error refreshing template from Meta: {str(e)}")
        return {'success': False, 'error': f'Request failed: {str(e)}'}