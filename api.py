#!/usr/bin/env python3
"""
API REST para Email Verifier
Autor: Auto
"""

from flask import Flask, request, jsonify
from email_verifier import EmailVerifier
import logging
from typing import List, Dict, Union
import traceback

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Instancia global del verificador
verifier = EmailVerifier()

def safe_serialize(obj):
    """Convierte objetos no serializables a JSON a strings"""
    if isinstance(obj, bytes):
        return obj.decode('utf-8', errors='replace')
    return obj

@app.route('/health', methods=['GET'])
def health_check():
    """Endpoint de salud de la API"""
    return jsonify({
        'status': 'healthy',
        'service': 'email-verifier-api',
        'version': '1.0.0'
    })

@app.route('/verify', methods=['POST'])
def verify_email():
    """
    Verifica un email o lista de emails
    
    Body JSON:
    {
        "emails": ["email1@example.com", "email2@example.com"] o "email@example.com",
        "from_email": "remitente@example.com" (opcional)
    }
    
    Returns:
    {
        "results": [
            {
                "email": "email@example.com",
                "status": "valid|invalid|likely_valid|likely_invalid|unknown",
                "score": 85,
                "details": ["[OK] Syntax: Valid email format", ...],
                "provider": "gmail",
                "smtp_response_code": 250,
                "smtp_response_message": "Recipient ok"
            }
        ],
        "summary": {
            "total": 2,
            "valid": 1,
            "invalid": 0,
            "likely_valid": 1,
            "likely_invalid": 0,
            "unknown": 0
        }
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        # Obtener emails
        emails = data.get('emails')
        if not emails:
            return jsonify({'error': 'No emails provided'}), 400
        
        # Convertir a lista si es un string
        if isinstance(emails, str):
            emails = [emails]
        elif not isinstance(emails, list):
            return jsonify({'error': 'emails must be a string or list'}), 400
        
        # Obtener from_email opcional
        from_email = data.get('from_email')
        
        # Verificar cada email
        results = []
        summary = {
            'total': len(emails),
            'valid': 0,
            'invalid': 0,
            'likely_valid': 0,
            'likely_invalid': 0,
            'unknown': 0
        }
        
        for email in emails:
            try:
                logger.info(f"Verifying email: {email}")
                result = verifier.verify(email, from_email)
                
                # Agregar al resumen
                status = result.get('status', 'unknown')
                if status in summary:
                    summary[status] += 1
                
                # Formatear resultado para la API
                api_result = {
                    'email': result['email'],
                    'status': result['status'],
                    'score': result['score'],
                    'details': result['details'],
                    'provider': result['provider'],
                    'smtp_response_code': result['smtp_response_code'],
                    'smtp_response_message': safe_serialize(result['smtp_response_message'])
                }
                
                results.append(api_result)
                
            except Exception as e:
                logger.error(f"Error verifying {email}: {e}")
                # Agregar resultado de error
                error_result = {
                    'email': email,
                    'status': 'error',
                    'score': 0,
                    'details': [f'[ERROR] Verification failed: {str(e)}'],
                    'provider': None,
                    'smtp_response_code': None,
                    'smtp_response_message': None
                }
                results.append(error_result)
                summary['unknown'] += 1
        
        return jsonify({
            'results': results,
            'summary': summary
        })
        
    except Exception as e:
        logger.error(f"API error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@app.route('/verify/single', methods=['POST'])
def verify_single_email():
    """
    Verifica un solo email (endpoint simplificado)
    
    Body JSON:
    {
        "email": "email@example.com",
        "from_email": "remitente@example.com" (opcional)
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        email = data.get('email')
        if not email:
            return jsonify({'error': 'No email provided'}), 400
        
        from_email = data.get('from_email')
        
        logger.info(f"Verifying single email: {email}")
        result = verifier.verify(email, from_email)
        
        # Formatear resultado
        api_result = {
            'email': result['email'],
            'status': result['status'],
            'score': result['score'],
            'details': result['details'],
            'provider': result['provider'],
            'smtp_response_code': result['smtp_response_code'],
            'smtp_response_message': safe_serialize(result['smtp_response_message'])
        }
        
        return jsonify(api_result)
        
    except Exception as e:
        logger.error(f"API error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@app.route('/verify/comma', methods=['POST'])
def verify_emails_comma():
    """
    Verifica emails separados por comas
    
    Body JSON:
    {
        "emails": "email1@example.com,email2@example.com,email3@example.com",
        "from_email": "remitente@example.com" (opcional)
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        emails_str = data.get('emails')
        if not emails_str:
            return jsonify({'error': 'No emails provided'}), 400
        
        # Convertir string separado por comas a lista
        emails = [email.strip() for email in emails_str.split(',') if email.strip()]
        
        if not emails:
            return jsonify({'error': 'No valid emails found'}), 400
        
        from_email = data.get('from_email')
        
        # Usar la misma lógica que /verify
        results = []
        summary = {
            'total': len(emails),
            'valid': 0,
            'invalid': 0,
            'likely_valid': 0,
            'likely_invalid': 0,
            'unknown': 0
        }
        
        for email in emails:
            try:
                logger.info(f"Verifying email: {email}")
                result = verifier.verify(email, from_email)
                
                # Agregar al resumen
                status = result.get('status', 'unknown')
                if status in summary:
                    summary[status] += 1
                
                # Formatear resultado para la API
                api_result = {
                    'email': result['email'],
                    'status': result['status'],
                    'score': result['score'],
                    'details': result['details'],
                    'provider': result['provider'],
                    'smtp_response_code': result['smtp_response_code'],
                    'smtp_response_message': safe_serialize(result['smtp_response_message'])
                }
                
                results.append(api_result)
                
            except Exception as e:
                logger.error(f"Error verifying {email}: {e}")
                # Agregar resultado de error
                error_result = {
                    'email': email,
                    'status': 'error',
                    'score': 0,
                    'details': [f'[ERROR] Verification failed: {str(e)}'],
                    'provider': None,
                    'smtp_response_code': None,
                    'smtp_response_message': None
                }
                results.append(error_result)
                summary['unknown'] += 1
        
        return jsonify({
            'results': results,
            'summary': summary
        })
        
    except Exception as e:
        logger.error(f"API error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@app.route('/stats', methods=['GET'])
def get_stats():
    """Obtiene estadísticas del verificador"""
    return jsonify({
        'verifications_performed': len(verifier.results),
        'provider_stats': dict(verifier.results)
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({'error': 'Method not allowed'}), 405

if __name__ == '__main__':
    import os
    
    # Obtener puerto del entorno (para deploy) o usar 5000 por defecto
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    
    print("=" * 70)
    print("EMAIL VERIFIER API - Servidor REST")
    print("=" * 70)
    print()
    print("Endpoints disponibles:")
    print("  POST /verify          - Verificar lista de emails")
    print("  POST /verify/single   - Verificar un email")
    print("  GET  /health          - Estado de la API")
    print("  GET  /stats           - Estadísticas")
    print()
    print("Ejemplos de uso:")
    print("  curl -X POST http://localhost:5000/verify/single \\")
    print("       -H 'Content-Type: application/json' \\")
    print("       -d '{\"email\": \"test@gmail.com\"}'")
    print()
    print("  curl -X POST http://localhost:5000/verify \\")
    print("       -H 'Content-Type: application/json' \\")
    print("       -d '{\"emails\": [\"test@gmail.com\", \"test@outlook.com\"]}'")
    print()
    print("=" * 70)
    
    app.run(host='0.0.0.0', port=port, debug=debug)
