"""
WhatsApp Business Manager and WABA Sync Services
Handles syncing data from Meta Graph API with duplicate prevention
"""
import requests
from datetime import datetime
from flask import current_app, session
from app.extensions import db
from app.models import BusinessManagerAccount, WhatsAppBusinessAccount, PhoneNumber

def sync_user_business_data(user_id, access_token):
    """
    Master sync function that syncs all business data for a user
    
    Args:
        user_id (str): User ID from session
        access_token (str): Meta OAuth access token
        
    Returns:
        dict: Sync results with counts and status
    """
    try:
        current_app.logger.info(f"🔄 Starting business data sync for user {user_id}")
        
        results = {
            'success': True,
            'business_managers_synced': 0,
            'wabas_synced': 0,
            'phone_numbers_synced': 0,
            'errors': []
        }
        
        # Step 1: Sync Business Manager accounts
        bm_result = sync_business_managers(user_id, access_token)
        if not bm_result['success']:
            results['success'] = False
            results['errors'].append(f"Business Manager sync failed: {bm_result.get('error', 'Unknown error')}")
            return results
            
        results['business_managers_synced'] = bm_result['synced_count']
        
        # Step 2: For each Business Manager, sync WABAs
        for bm_id in bm_result['business_manager_ids']:
            waba_result = sync_wabas_for_business_manager(user_id, bm_id, access_token)
            if waba_result['success']:
                results['wabas_synced'] += waba_result['synced_count']
                results['phone_numbers_synced'] += waba_result['phone_numbers_synced']
            else:
                results['errors'].append(f"WABA sync failed for BM {bm_id}: {waba_result.get('error', 'Unknown error')}")
        
        current_app.logger.info(f"✅ Business data sync completed for user {user_id}")
        current_app.logger.info(f"📊 Sync Results: {results['business_managers_synced']} BMs, {results['wabas_synced']} WABAs, {results['phone_numbers_synced']} phones")
        
        return results
        
    except Exception as e:
        current_app.logger.error(f"❌ Master sync error for user {user_id}: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'business_managers_synced': 0,
            'wabas_synced': 0,
            'phone_numbers_synced': 0,
            'errors': [str(e)]
        }

def sync_business_managers(user_id, access_token):
    """
    Sync Business Manager accounts from Meta API
    
    Args:
        user_id (str): User ID
        access_token (str): Meta OAuth access token
        
    Returns:
        dict: Sync results with business manager IDs
    """
    try:
        current_app.logger.info(f"🔄 Syncing Business Managers for user {user_id}")
        
        # Call Meta Graph API to get Business Manager accounts
        url = f"https://graph.facebook.com/v18.0/me/businesses"
        params = {
            'access_token': access_token,
            'fields': 'id,name,verification_status,created_time'
        }
        
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            error_msg = f"Meta API error: {response.status_code} - {response.text}"
            current_app.logger.error(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        
        data = response.json()
        business_managers = data.get('data', [])
        
        current_app.logger.info(f"📡 Found {len(business_managers)} Business Managers from Meta API")
        
        synced_count = 0
        business_manager_ids = []
        
        for bm_data in business_managers:
            bm_id = bm_data['id']
            bm_name = bm_data.get('name', f"Business Manager {bm_id}")
            
            try:
                # Use PostgreSQL UPSERT (ON CONFLICT) for atomic duplicate prevention
                from sqlalchemy.dialects.postgresql import insert
                
                stmt = insert(BusinessManagerAccount).values(
                    id=bm_id,
                    name=bm_name,
                    user_id=str(user_id),
                    created_at=datetime.utcnow(),
                    last_synced=datetime.utcnow()
                )
                
                # On conflict, update name and last_synced
                stmt = stmt.on_conflict_do_update(
                    index_elements=['id'],
                    set_=dict(
                        name=stmt.excluded.name,
                        last_synced=stmt.excluded.last_synced
                    )
                )
                
                db.session.execute(stmt)
                current_app.logger.info(f"✅ Upserted Business Manager: {bm_name} (ID: {bm_id})")
                
                business_manager_ids.append(bm_id)
                synced_count += 1
                
            except Exception as inner_e:
                current_app.logger.error(f"❌ Error upserting Business Manager {bm_id}: {str(inner_e)}")
                db.session.rollback()
                # Try the traditional check-and-update approach as fallback
                try:
                    existing_bm = BusinessManagerAccount.query.filter_by(id=bm_id).first()
                    if existing_bm:
                        existing_bm.name = bm_name
                        existing_bm.last_synced = datetime.utcnow()
                        current_app.logger.info(f"📝 Fallback: Updated existing Business Manager: {bm_name} (ID: {bm_id})")
                    else:
                        new_bm = BusinessManagerAccount()
                        new_bm.id = bm_id
                        new_bm.name = bm_name
                        new_bm.user_id = str(user_id)
                        new_bm.created_at = datetime.utcnow()
                        new_bm.last_synced = datetime.utcnow()
                        db.session.add(new_bm)
                        current_app.logger.info(f"➕ Fallback: Created new Business Manager: {bm_name} (ID: {bm_id})")
                    
                    business_manager_ids.append(bm_id)
                    synced_count += 1
                except Exception as fallback_e:
                    current_app.logger.error(f"❌ Fallback also failed for {bm_id}: {str(fallback_e)}")
                    continue
        
        db.session.commit()
        
        return {
            'success': True,
            'synced_count': synced_count,
            'business_manager_ids': business_manager_ids
        }
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Business Manager sync error: {str(e)}")
        return {'success': False, 'error': str(e)}

def sync_wabas_for_business_manager(user_id, business_manager_id, access_token):
    """
    Sync WhatsApp Business Accounts for a specific Business Manager
    
    Args:
        user_id (str): User ID
        business_manager_id (str): Business Manager ID
        access_token (str): Meta OAuth access token
        
    Returns:
        dict: Sync results with WABA count
    """
    try:
        current_app.logger.info(f"🔄 Syncing WABAs for Business Manager {business_manager_id}")
        
        # Call Meta Graph API to get WABAs (using owned_whatsapp_business_accounts instead of client_)
        url = f"https://graph.facebook.com/v18.0/{business_manager_id}/owned_whatsapp_business_accounts"
        params = {
            'access_token': access_token,
            'fields': 'id,name,account_review_status,business_verification_status,owner_business_info'
        }
        
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            error_msg = f"WABA API error: {response.status_code} - {response.text}"
            current_app.logger.error(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        
        data = response.json()
        wabas = data.get('data', [])
        
        current_app.logger.info(f"📡 Found {len(wabas)} WABAs for Business Manager {business_manager_id}")
        
        synced_count = 0
        phone_numbers_synced = 0
        
        for waba_data in wabas:
            waba_id = waba_data['id']
            waba_name = waba_data.get('name', f"WABA {waba_id}")
            business_name = None
            
            # Extract business name if available
            owner_info = waba_data.get('owner_business_info', {})
            if owner_info:
                business_name = owner_info.get('name', waba_name)
            
            try:
                # Use PostgreSQL UPSERT (ON CONFLICT) for atomic duplicate prevention
                from sqlalchemy.dialects.postgresql import insert
                
                stmt = insert(WhatsAppBusinessAccount).values(
                    waba_id=waba_id,
                    name=waba_name,
                    user_id=str(user_id),
                    business_manager_id=business_manager_id,
                    business_name=business_name,
                    created_at=datetime.utcnow(),
                    last_synced=datetime.utcnow()
                )
                
                # On conflict on unique constraint (waba_id, user_id), update name and last_synced
                stmt = stmt.on_conflict_do_update(
                    constraint='unique_waba_user',
                    set_=dict(
                        name=stmt.excluded.name,
                        business_name=stmt.excluded.business_name,
                        last_synced=stmt.excluded.last_synced
                    )
                )
                
                db.session.execute(stmt)
                current_app.logger.info(f"✅ Upserted WABA: {waba_name} (ID: {waba_id})")
                synced_count += 1
                
            except Exception as inner_e:
                current_app.logger.error(f"❌ Error upserting WABA {waba_id}: {str(inner_e)}")
                # Fallback to traditional approach
                try:
                    existing_waba = WhatsAppBusinessAccount.query.filter_by(
                        waba_id=waba_id,
                        user_id=user_id
                    ).first()
                    
                    if existing_waba:
                        existing_waba.name = waba_name
                        existing_waba.business_manager_id = business_manager_id
                        existing_waba.business_name = business_name
                        existing_waba.last_synced = datetime.utcnow()
                        current_app.logger.info(f"📝 Fallback: Updated existing WABA: {waba_name} (ID: {waba_id})")
                    else:
                        new_waba = WhatsAppBusinessAccount()
                        new_waba.waba_id = waba_id
                        new_waba.name = waba_name
                        new_waba.business_manager_id = business_manager_id
                        new_waba.user_id = str(user_id)
                        new_waba.business_name = business_name
                        new_waba.created_at = datetime.utcnow()
                        new_waba.last_synced = datetime.utcnow()
                        db.session.add(new_waba)
                        current_app.logger.info(f"➕ Fallback: Created new WABA: {waba_name} (ID: {waba_id})")
                    
                    synced_count += 1
                except Exception as fallback_e:
                    current_app.logger.error(f"❌ WABA fallback also failed for {waba_id}: {str(fallback_e)}")
                    continue
            
            # Sync phone numbers for this WABA
            phone_result = sync_phone_numbers_for_waba(user_id, waba_id, access_token)
            if phone_result['success']:
                phone_numbers_synced += phone_result['synced_count']
        
        db.session.commit()
        
        return {
            'success': True,
            'synced_count': synced_count,
            'phone_numbers_synced': phone_numbers_synced
        }
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ WABA sync error for BM {business_manager_id}: {str(e)}")
        return {'success': False, 'error': str(e)}

def sync_phone_numbers_for_waba(user_id, waba_id, access_token):
    """
    Sync phone numbers for a specific WABA
    
    Args:
        user_id (str): User ID
        waba_id (str): WhatsApp Business Account ID
        access_token (str): Meta OAuth access token
        
    Returns:
        dict: Sync results with phone number count
    """
    try:
        current_app.logger.info(f"🔄 Syncing phone numbers for WABA {waba_id}")
        
        # Get the WABA internal ID
        waba_record = WhatsAppBusinessAccount.query.filter_by(
            waba_id=waba_id,
            user_id=user_id
        ).first()
        
        if not waba_record:
            error_msg = f"WABA record not found: {waba_id}"
            current_app.logger.error(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        
        current_app.logger.info(f"📋 WABA record found: internal_id={waba_record.waba_internal_id}, waba_id={waba_record.waba_id}")
        
        # Call Meta Graph API to get phone numbers
        url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
        params = {
            'access_token': access_token,
            'fields': 'id,verified_name,display_phone_number,quality_rating,status,name_status'
        }
        
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            error_msg = f"Phone numbers API error: {response.status_code} - {response.text}"
            current_app.logger.error(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        
        data = response.json()
        phone_numbers = data.get('data', [])
        
        current_app.logger.info(f"📡 Found {len(phone_numbers)} phone numbers for WABA {waba_id}")
        current_app.logger.info(f"🔍 Phone numbers data: {phone_numbers}")
        
        synced_count = 0
        
        for phone_data in phone_numbers:
            phone_id = phone_data['id']
            display_phone = phone_data.get('display_phone_number', '')
            verified_name = phone_data.get('verified_name', '')
            status = phone_data.get('status', 'UNKNOWN')
            verification_status = phone_data.get('name_status', 'UNKNOWN')
            
            try:
                current_app.logger.info(f"📱 Processing phone: {phone_id} -> {display_phone} for WABA internal_id={waba_record.waba_internal_id}")
                
                # Use PostgreSQL UPSERT (ON CONFLICT) for atomic duplicate prevention
                from sqlalchemy.dialects.postgresql import insert
                
                stmt = insert(PhoneNumber).values(
                    id=phone_id,
                    phone_number_id=phone_id,
                    display_phone_number=display_phone,
                    verified_name=verified_name,
                    status=status,
                    verification_status=verification_status,
                    waba_internal_id=waba_record.waba_internal_id,
                    user_id=str(user_id),
                    created_at=datetime.utcnow(),
                    last_synced=datetime.utcnow()
                )
                
                # On conflict (unique constraint on id or phone_number_id), update fields
                stmt = stmt.on_conflict_do_update(
                    index_elements=['id'],
                    set_=dict(
                        display_phone_number=stmt.excluded.display_phone_number,
                        verified_name=stmt.excluded.verified_name,
                        status=stmt.excluded.status,
                        verification_status=stmt.excluded.verification_status,
                        last_synced=stmt.excluded.last_synced
                    )
                )
                
                db.session.execute(stmt)
                current_app.logger.info(f"✅ Upserted phone: {display_phone} (ID: {phone_id}) successfully")
                
            except Exception as inner_e:
                current_app.logger.error(f"❌ Error upserting phone {phone_id}: {str(inner_e)}")
                # Fallback to traditional approach
                try:
                    existing_phone = PhoneNumber.query.filter_by(
                        id=phone_id,
                        waba_internal_id=waba_record.waba_internal_id
                    ).first()
                    
                    if existing_phone:
                        existing_phone.display_phone_number = display_phone
                        existing_phone.verified_name = verified_name
                        existing_phone.status = status
                        existing_phone.verification_status = verification_status
                        existing_phone.last_synced = datetime.utcnow()
                        current_app.logger.info(f"📝 Fallback: Updated existing phone: {display_phone} (ID: {phone_id})")
                    else:
                        new_phone = PhoneNumber()
                        new_phone.id = phone_id
                        new_phone.phone_number_id = phone_id
                        new_phone.display_phone_number = display_phone
                        new_phone.verified_name = verified_name
                        new_phone.status = status
                        new_phone.verification_status = verification_status
                        new_phone.waba_internal_id = waba_record.waba_internal_id
                        new_phone.user_id = str(user_id)
                        new_phone.created_at = datetime.utcnow()
                        new_phone.last_synced = datetime.utcnow()
                        db.session.add(new_phone)
                        current_app.logger.info(f"➕ Fallback: Created new phone: {display_phone} (ID: {phone_id})")
                    
                except Exception as fallback_e:
                    current_app.logger.error(f"❌ Phone fallback also failed for {phone_id}: {str(fallback_e)}")
                    continue
            
            # Update WABA record with primary phone number if not set
            if not waba_record.phone_number and display_phone:
                waba_record.phone_number = display_phone
                waba_record.phone_number_id = phone_id
                current_app.logger.info(f"📞 Set primary phone for WABA {waba_id}: {display_phone}")
            
            synced_count += 1
        
        # Wrap commit in try/except with detailed logging
        try:
            db.session.commit()
            current_app.logger.info(f"✅ Phone numbers commit successful for WABA {waba_id}: {synced_count} phones synced")
        except Exception as commit_error:
            db.session.rollback()
            current_app.logger.error(f"❌ Phone numbers commit failed for WABA {waba_id}: {str(commit_error)}")
            return {'success': False, 'error': f'Commit failed: {str(commit_error)}'}
        
        return {
            'success': True,
            'synced_count': synced_count
        }
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Phone number sync error for WABA {waba_id}: {str(e)}")
        return {'success': False, 'error': str(e)}

def get_user_business_summary(user_id):
    """
    Get a summary of user's synced business data
    
    Args:
        user_id (str): User ID
        
    Returns:
        dict: Summary of business data
    """
    try:
        # Count Business Managers
        bm_count = BusinessManagerAccount.query.filter_by(user_id=user_id).count()
        
        # Count WABAs
        waba_count = WhatsAppBusinessAccount.query.filter_by(user_id=user_id).count()
        
        # Count Phone Numbers
        phone_count = PhoneNumber.query.filter_by(user_id=user_id).count()
        
        # Get most recent sync time
        latest_sync = db.session.query(db.func.max(WhatsAppBusinessAccount.last_synced)).filter_by(user_id=user_id).scalar()
        
        return {
            'business_managers': bm_count,
            'wabas': waba_count,
            'phone_numbers': phone_count,
            'last_sync': latest_sync.isoformat() if latest_sync else None
        }
        
    except Exception as e:
        current_app.logger.error(f"❌ Error getting business summary for user {user_id}: {str(e)}")
        return {
            'business_managers': 0,
            'wabas': 0,
            'phone_numbers': 0,
            'last_sync': None
        }