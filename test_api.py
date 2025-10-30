#!/usr/bin/env python3
"""
Script de prueba para la API de Email Verifier
"""

import requests
import json

API_BASE = "http://localhost:5000"

def test_health():
    """Prueba el endpoint de salud"""
    print("🔍 Probando endpoint de salud...")
    response = requests.get(f"{API_BASE}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_single_email():
    """Prueba verificación de un email"""
    print("📧 Probando verificación de un email...")
    
    data = {
        "email": "test@gmail.com"
    }
    
    response = requests.post(
        f"{API_BASE}/verify/single",
        json=data,
        headers={'Content-Type': 'application/json'}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Email: {result['email']}")
        print(f"Status: {result['status']}")
        print(f"Score: {result['score']}/100")
        print(f"Provider: {result['provider']}")
        print("Details:")
        for detail in result['details']:
            print(f"  {detail}")
    else:
        print(f"Error: {response.json()}")
    print()

def test_multiple_emails():
    """Prueba verificación de múltiples emails"""
    print("📧 Probando verificación de múltiples emails...")
    
    data = {
        "emails": [
            "test@gmail.com",
            "test@outlook.com", 
            "invalid-email-format",
            "test@nonexistentdomain12345.com"
        ]
    }
    
    response = requests.post(
        f"{API_BASE}/verify",
        json=data,
        headers={'Content-Type': 'application/json'}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        
        print("Summary:")
        summary = result['summary']
        print(f"  Total: {summary['total']}")
        print(f"  Valid: {summary['valid']}")
        print(f"  Invalid: {summary['invalid']}")
        print(f"  Likely Valid: {summary['likely_valid']}")
        print(f"  Likely Invalid: {summary['likely_invalid']}")
        print(f"  Unknown: {summary['unknown']}")
        print()
        
        print("Results:")
        for i, email_result in enumerate(result['results'], 1):
            print(f"{i}. {email_result['email']}")
            print(f"   Status: {email_result['status']}")
            print(f"   Score: {email_result['score']}/100")
            print(f"   Provider: {email_result['provider']}")
            print()
    else:
        print(f"Error: {response.json()}")
    print()

def test_stats():
    """Prueba el endpoint de estadísticas"""
    print("📊 Probando estadísticas...")
    response = requests.get(f"{API_BASE}/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

if __name__ == "__main__":
    print("=" * 70)
    print("PRUEBA DE API EMAIL VERIFIER")
    print("=" * 70)
    print()
    
    try:
        test_health()
        test_single_email()
        test_multiple_emails()
        test_stats()
        
        print("✅ Todas las pruebas completadas")
        
    except requests.exceptions.ConnectionError:
        print("❌ Error: No se puede conectar a la API")
        print("Asegúrate de que el servidor esté ejecutándose:")
        print("  python api.py")
    except Exception as e:
        print(f"❌ Error durante las pruebas: {e}")
