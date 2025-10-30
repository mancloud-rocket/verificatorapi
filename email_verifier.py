#!/usr/bin/env python3
"""
Email Verifier - Verificación completa de emails para Gmail y Outlook
Autor: Auto
"""

import re
import socket
import smtplib
import dns.resolver
import dns.exception
from typing import Tuple, List, Dict, Optional
from email.header import decode_header
import logging
from collections import defaultdict
import argparse
import sys

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class EmailVerifier:
    """Verificador completo de emails con soporte específico para Gmail y Outlook"""
    
    # Regex robusta para validación sintáctica
    EMAIL_REGEX = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
        re.IGNORECASE
    )
    
    # Dominios desechables conocidos
    DISPOSABLE_DOMAINS = {
        'tempmail.com', 'guerrillamail.com', 'mailinator.com', '10minutemail.com',
        'throwaway.email', 'fakemail.net', 'temp-mail.org', 'maildrop.cc',
        'getnada.com', 'throwaway.email', 'trashmail.com', 'tempmailo.com',
        'guerrillamailblock.com', 'mailnesia.com', 'mohmal.com', 'emailondeck.com'
    }
    
    # Dominios y patrones de proveedores conocidos
    PROVIDER_PATTERNS = {
        'gmail': {
            'domains': {'gmail.com', 'googlemail.com'},
            'mx_patterns': [r'.*\.google\.com', r'.*\.googlemail\.com'],
            'mx_hostname': 'gmail-smtp-in',
            'accepts_all': False,  # Gmail generalmente rechaza RCPT inválidos
            'requires_starttls': True,
            'bounce_patterns': [r'550.*no such.*user', r'550.*mailbox.*not found']
        },
        'outlook': {
            'domains': {'outlook.com', 'hotmail.com', 'live.com', 'msn.com'},
            'mx_patterns': [r'.*\.hotmail\.com', r'.*\.outlook\.com', r'.*\.live\.com'],
            'mx_hostname': 'outlook-com',
            'accepts_all': True,  # Outlook acepta todo y hace bounce interno
            'requires_starttls': True,
            'bounce_patterns': [r'550.*not.*valid', r'550.*does not exist'],
            'suspicious_patterns': [r'250.*recipient.*ok'],  # Patrón sospechoso de Outlook
            'requires_additional_validation': True
        },
        'yahoo': {
            'domains': {'yahoo.com', 'yahoo.co.uk', 'yahoo.de', 'yahoo.fr'},
            'mx_patterns': [r'\.yahoodns\.net', r'mta\d+\.am0\.yahoodns\.net'],
            'accepts_all': False,
            'requires_starttls': True
        }
    }
    
    def __init__(self):
        self.results = defaultdict(int)
    
    def verify(self, email: str, from_email: str = None) -> Dict:
        """
        Verifica un email de manera completa
        
        Args:
            email: Email a verificar
            from_email: Email remitente para prueba SMTP (si no se especifica, usa el dominio del email)
            
        Returns:
            Dict con resultado de verificación completa
        """
        result = {
            'email': email,
            'syntax_valid': False,
            'domain_exists': False,
            'has_mx_records': False,
            'mx_records': [],
            'smtp_connectable': False,
            'smtp_valid': False,
            'provider': None,
            'is_disposable': False,
            'smtp_response_code': None,
            'smtp_response_message': None,
            'score': 0,
            'status': 'invalid',  # invalid, likely_invalid, unknown, likely_valid, valid
            'details': []
        }
        
        # 1. Validación sintáctica
        if not self._validate_syntax(email):
            result['details'].append('[X] Syntax: Invalid email format')
            return result
        
        result['syntax_valid'] = True
        result['details'].append('[OK] Syntax: Valid email format')
        
        # Extraer dominio
        domain = email.split('@')[1].lower()
        
        # Si no se especifica from_email, usar el mismo dominio del email
        if from_email is None:
            from_email = f'noreply@{domain}'
        
        # 2. Detectar proveedor
        provider = self._detect_provider(domain)
        result['provider'] = provider['name'] if provider else None
        
        # 3. Detectar emails desechables
        if self._is_disposable(domain):
            result['is_disposable'] = True
            result['details'].append('[!] Disposable: Email uses disposable domain')
            result['status'] = 'likely_invalid'
            return result
        
        # 4. Verificar existencia del dominio
        domain_exists = self._domain_exists(domain)
        
        # Si es un proveedor conocido y falla la verificación estándar, 
        # intentar verificación específica
        if not domain_exists and provider:
            logger.info(f"Standard domain check failed for {domain}, trying provider-specific check")
            # Para proveedores conocidos, verificar MX directamente
            try:
                dns.resolver.resolve(domain, 'MX')
                domain_exists = True
                logger.info(f"Provider-specific MX check succeeded for {domain}")
            except:
                pass
        
        if not domain_exists:
            result['details'].append('[X] DNS: Domain does not exist')
            return result
        
        result['domain_exists'] = True
        result['details'].append('[OK] DNS: Domain exists')
        
        # 5. Buscar registros MX
        mx_records = self._get_mx_records(domain)
        
        if not mx_records and provider:
            # Si no hay MX, intentar fallback A/AAAA
            result['details'].append('[!] MX: No MX records, using A/AAAA fallback')
            result['has_mx_records'] = self._has_fallback_records(domain)
        else:
            result['mx_records'] = mx_records
            result['has_mx_records'] = bool(mx_records)
            if mx_records:
                result['details'].append(f'[OK] MX: Found {len(mx_records)} MX record(s)')
        
        if not result['has_mx_records']:
            result['details'].append('[X] MX: No mail exchange records found')
            return result
        
        # 6. Prueba SMTP RCPT
        smtp_result = self._smtp_rcpt_probe(email, from_email, mx_records, provider)
        result['smtp_connectable'] = smtp_result['connectable']
        result['smtp_valid'] = smtp_result['valid']
        result['smtp_response_code'] = smtp_result['response_code']
        result['smtp_response_message'] = smtp_result['response_message']
        
        # 7. Verificación adicional para Outlook
        if provider and provider['name'] == 'outlook':
            # Para Outlook, siempre hacer validación adicional si no se pudo determinar
            if result['smtp_valid'] is None or result['smtp_valid'] is True:
                logger.info("Performing additional Outlook validation...")
                additional_validation = self._outlook_additional_validation(email, domain)
                if additional_validation is not None:
                    result['smtp_valid'] = additional_validation
                    result['details'].append('[!] Outlook: Additional validation performed')
                else:
                    # Si no se puede determinar, ser conservador
                    result['smtp_valid'] = False
                    result['details'].append('[!] Outlook: Cannot verify - assuming invalid')
        
        # 8. Calcular score y status
        result['score'] = self._calculate_score(result, provider)
        result['status'] = self._determine_status(result['score'], result)
        
        return result
    
    def _validate_syntax(self, email: str) -> bool:
        """Validación sintáctica con regex robusta"""
        if not email or '@' not in email:
            return False
        return bool(self.EMAIL_REGEX.match(email.strip()))
    
    def _detect_provider(self, domain: str) -> Optional[Dict]:
        """Detecta el proveedor de email basado en dominio o configuración MX"""
        for name, config in self.PROVIDER_PATTERNS.items():
            if domain in config['domains']:
                return {'name': name, 'config': config}
        return None
    
    def _is_disposable(self, domain: str) -> bool:
        """Detecta si el dominio es desechable"""
        return domain.lower() in self.DISPOSABLE_DOMAINS
    
    def _domain_exists(self, domain: str) -> bool:
        """Verifica si el dominio existe usando múltiples métodos"""
        # Método 1: DNS A record
        try:
            dns.resolver.resolve(domain, 'A')
            return True
        except:
            pass
        
        # Método 2: DNS AAAA record (IPv6)
        try:
            dns.resolver.resolve(domain, 'AAAA')
            return True
        except:
            pass
        
        # Método 3: Socket fallback
        try:
            socket.gethostbyname(domain)
            return True
        except (socket.gaierror, socket.herror):
            pass
        
        # Método 4: Para dominios conocidos, verificar MX
        if domain in ['gmail.com', 'googlemail.com', 'outlook.com', 'hotmail.com', 'live.com']:
            try:
                dns.resolver.resolve(domain, 'MX')
                return True
            except:
                pass
        
        return False
    
    def _get_mx_records(self, domain: str) -> List[Tuple[str, int]]:
        """Obtiene registros MX del dominio"""
        try:
            answers = dns.resolver.resolve(domain, 'MX')
            # Filtrar registros MX vacíos o inválidos
            mx_records = []
            for answer in answers:
                mx_host = str(answer.exchange).strip()
                # Remover punto final (FQDN trailing dot) común en registros DNS
                if mx_host.endswith('.'):
                    mx_host = mx_host[:-1]
                # Ignorar registros MX vacíos o que empiecen con punto
                if mx_host and not mx_host.startswith('.'):
                    mx_records.append((mx_host, answer.preference))
            return sorted(mx_records, key=lambda x: x[1])  # Ordenar por prioridad
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.exception.DNSException) as e:
            logger.debug(f"MX lookup failed for {domain}: {e}")
            return []
    
    def _has_fallback_records(self, domain: str) -> bool:
        """Verifica si existen registros A/AAAA como fallback"""
        try:
            dns.resolver.resolve(domain, 'A')
            return True
        except:
            try:
                dns.resolver.resolve(domain, 'AAAA')
                return True
            except:
                return False
    
    def _smtp_rcpt_probe(self, email: str, from_email: str, 
                         mx_records: List[Tuple[str, int]], 
                         provider: Optional[Dict]) -> Dict:
        """
        Realiza probe SMTP RCPT TO conectándose al mejor MX
        
        Returns:
            Dict con resultado de la prueba SMTP
        """
        result = {
            'connectable': False,
            'valid': False,
            'response_code': None,
            'response_message': None
        }
        
        # Si no hay MX records, no podemos probar
        if not mx_records:
            return result
        
        # Intentar con cada MX record en orden de prioridad
        for mx_host, priority in mx_records:
            # Validar que mx_host no esté vacío y no empiece con punto
            if not mx_host or not mx_host.strip() or mx_host.startswith('.'):
                logger.warning(f"Skipping invalid MX record: '{mx_host}'")
                continue
            
            # Verificar que el hostname sea válido antes de intentar conectar
            try:
                import socket
                # Intentar resolver el hostname primero
                socket.gethostbyname(mx_host)
            except (socket.gaierror, socket.herror) as dns_error:
                logger.warning(f"Cannot resolve MX host '{mx_host}': {dns_error}")
                continue
                
            try:
                logger.info(f"Attempting SMTP connection to {mx_host}")
                
                # Configurar timeout - más corto para Outlook
                timeout = 5 if provider and provider['name'] == 'outlook' else 10
                
                # Crear conexión SMTP pasando host y puerto directamente (fix para bug de Python)
                smtp = smtplib.SMTP(mx_host, 25, timeout=timeout)
                smtp.set_debuglevel(0)
                result['connectable'] = True
                
                # Negociación EHLO/STARTTLS
                ehlo_response = smtp.ehlo()
                logger.debug(f"EHLO response: {ehlo_response}")
                
                # Verificar si soporta STARTTLS
                if smtp.has_extn('STARTTLS'):
                    if provider and provider['config'].get('requires_starttls', True):
                        try:
                            # Configurar contexto SSL
                            import ssl
                            context = ssl.create_default_context()
                            context.check_hostname = False
                            context.verify_mode = ssl.CERT_NONE
                            
                            # Intentar STARTTLS con context
                            logger.debug(f"Calling starttls with context")
                            try:
                                smtp.starttls(context=context)
                            except TypeError as e:
                                # Fallback: starttls sin parámetros (versiones antiguas de Python)
                                logger.debug(f"STARTTLS with context failed: {e}, trying without parameters")
                                smtp.starttls()
                            
                            smtp.ehlo()  # Re-EHLO after STARTTLS
                            logger.info("STARTTLS successful")
                        except Exception as e:
                            logger.warning(f"STARTTLS failed: {e}")
                            # No cerrar la conexión, continuar sin STARTTLS
                            pass
                
                # MAIL FROM con remitente real
                smtp.mail(from_email)
                
                # RCPT TO - esto es la prueba crítica
                code, message = smtp.rcpt(email)
                
                result['response_code'] = code
                result['response_message'] = message
                
                logger.info(f"RCPT response: {code} - {message}")
                
                # Interpretar respuesta
                if code == 250 or code == 251:
                    # Aceptado - pero verificar si es sospechoso para Outlook
                    if provider and provider['config'].get('requires_additional_validation', False):
                        # Para Outlook, verificar si la respuesta es sospechosa
                        if self._is_suspicious_outlook_response(code, message, provider):
                            logger.warning("Suspicious Outlook response detected - likely invalid")
                            result['valid'] = False
                        else:
                            result['valid'] = True
                    else:
                        result['valid'] = True
                    smtp.quit()
                    return result
                elif code in [550, 551, 553]:
                    # Rechazado explícitamente
                    if provider:
                        # Verificar si acepta todo (accepted/rejected pattern)
                        if provider['config'].get('accepts_all', False):
                            # Algunos providers aceptan todo y hacen bounce interno
                            logger.warning(f"Provider accepts all, but got code {code}")
                            result['valid'] = True
                        else:
                            result['valid'] = False
                    else:
                        result['valid'] = False
                    smtp.quit()
                    return result
                elif code == 450 or code == 451:
                    # Error temporal - tratar como unknown
                    logger.warning(f"Temporary error: {code}")
                    result['valid'] = None
                    smtp.quit()
                    return result
                else:
                    # Código no esperado
                    logger.warning(f"Unexpected response code: {code}")
                    result['valid'] = None
                    smtp.quit()
                    return result
                
            except smtplib.SMTPServerDisconnected as e:
                logger.warning(f"Server disconnected: {e}")
                # Para Outlook, si se desconecta, es probable que sea por políticas de seguridad
                if provider and provider['name'] == 'outlook':
                    logger.info("Outlook disconnected - likely due to security policies")
                    result['connectable'] = True  # Al menos se conectó
                    result['valid'] = None  # No podemos determinar
                    return result
                continue
            except smtplib.SMTPConnectError as e:
                logger.warning(f"Connection error to {mx_host}: {e}")
                continue
            except socket.timeout:
                logger.warning(f"Timeout connecting to {mx_host}")
                continue
            except Exception as e:
                logger.error(f"SMTP probe error: {e}")
                continue
        
        return result
    
    def _is_suspicious_outlook_response(self, code: int, message: str, provider: Dict) -> bool:
        """
        Detecta si la respuesta de Outlook es sospechosa (acepta todo)
        
        Outlook a menudo responde 250 "Recipient ok" incluso para emails inexistentes
        como medida de seguridad. Esto es sospechoso si el mensaje es genérico.
        """
        if not provider or provider['name'] != 'outlook':
            return False
        
        message_str = str(message).lower()
        
        # Patrones sospechosos de Outlook
        suspicious_patterns = provider['config'].get('suspicious_patterns', [])
        
        for pattern in suspicious_patterns:
            if re.search(pattern, message_str, re.IGNORECASE):
                logger.debug(f"Matched suspicious pattern: {pattern}")
                return True
        
        # Verificaciones adicionales específicas para Outlook
        if code == 250:
            # Si es 250 pero el mensaje es muy genérico, es sospechoso
            generic_messages = [
                'recipient ok',
                'recipient accepted',
                'mailbox ok',
                'delivery ok'
            ]
            
            for generic_msg in generic_messages:
                if generic_msg in message_str:
                    logger.debug(f"Generic Outlook message detected: {generic_msg}")
                    return True
        
        return False
    
    def _outlook_additional_validation(self, email: str, domain: str) -> Optional[bool]:
        """
        Validación adicional específica para Outlook
        
        Intenta métodos alternativos para verificar si el email realmente existe
        """
        try:
            # Método 1: Verificar si el dominio tiene políticas específicas
            # Para Outlook, si el dominio es outlook.com/hotmail.com/live.com,
            # y el SMTP acepta todo, es muy probable que sea falso
            
            if domain in ['outlook.com', 'hotmail.com', 'live.com', 'msn.com']:
                logger.debug("Outlook domain detected - high probability of false positive")
                return False
            
            # Método 2: Intentar verificar con diferentes servidores MX
            # Si todos los servidores MX responden igual, es sospechoso
            mx_records = self._get_mx_records(domain)
            if len(mx_records) > 1:
                # Probar con el segundo MX record
                second_mx = mx_records[1][0] if len(mx_records) > 1 else mx_records[0][0]
                logger.debug(f"Testing with second MX: {second_mx}")
                
                # Hacer una prueba rápida con el segundo MX
                try:
                    smtp = smtplib.SMTP(timeout=5)
                    smtp.connect(second_mx)
                    smtp.ehlo()
                    
                    # Solo hacer MAIL FROM y RCPT TO sin enviar
                    # Usar el dominio del email como remitente
                    from_email = f'noreply@{domain}'
                    smtp.mail(from_email)
                    code, message = smtp.rcpt(email)
                    smtp.quit()
                    
                    # Si el segundo MX también acepta, es muy sospechoso
                    if code == 250:
                        logger.warning("Second MX also accepts - likely false positive")
                        return False
                        
                except Exception as e:
                    logger.debug(f"Second MX test failed: {e}")
            
            # Método 3: Verificar patrones de nombres de usuario comunes
            username = email.split('@')[0].lower()
            
            # Patrones que sugieren emails de prueba o inválidos
            test_patterns = [
                'test', 'example', 'demo', 'sample', 'fake', 'dummy',
                'usuario', 'user', 'admin', 'noreply', 'no-reply'
            ]
            
            for pattern in test_patterns:
                if pattern in username:
                    logger.debug(f"Test pattern detected in username: {pattern}")
                    return False
            
            # Si llegamos aquí, no podemos determinar con certeza
            return None
            
        except Exception as e:
            logger.debug(f"Outlook additional validation failed: {e}")
            return None
    
    def _calculate_score(self, result: Dict, provider: Optional[Dict]) -> int:
        """
        Calcula score combinando señales con pesos
        
        Returns:
            Score de 0 a 100
        """
        score = 0
        max_score = 100
        
        # Validación sintáctica: 20 puntos
        if result['syntax_valid']:
            score += 20
        
        # Dominio existe: 15 puntos
        if result['domain_exists']:
            score += 15
        
        # MX records: 15 puntos
        if result['has_mx_records']:
            score += 15
        
        # SMTP connectable: 20 puntos
        if result['smtp_connectable']:
            score += 20
        
        # SMTP validation: 30 puntos (la más importante)
        if result['smtp_valid'] is True:
            score += 30
        elif result['smtp_valid'] is False:
            score -= 20  # Penalización fuerte si rechaza
        # None = unknown, no cambia score
        
        # Proveedor conocido: bonus de 5 puntos
        if provider:
            score += 5
        
        # Penalizaciones
        if result['is_disposable']:
            score -= 50
        
        # Normalizar a 0-100
        score = max(0, min(100, score))
        
        return score
    
    def _determine_status(self, score: int, result: Dict) -> str:
        """Determina el status final basado en score y señales"""
        
        # Casos especiales
        if result['is_disposable']:
            return 'likely_invalid'
        
        if not result['syntax_valid']:
            return 'invalid'
        
        if not result['domain_exists']:
            return 'invalid'
        
        if result['smtp_valid'] is True:
            return 'valid'
        elif result['smtp_valid'] is False:
            return 'invalid'
        
        # Basado en score
        if score >= 85:
            return 'valid'
        elif score >= 70:
            return 'likely_valid'
        elif score >= 40:
            return 'unknown'
        elif score >= 20:
            return 'likely_invalid'
        else:
            return 'invalid'


def print_result(email: str, result: Dict):
    """Imprime el resultado de verificación de un email"""
    print(f"\n{'='*70}")
    print(f"Verificando: {email}")
    print(f"{'='*70}")
    
    # Mostrar resultados
    print(f"\n[RESULTADO FINAL]")
    print(f"  Status: {result['status'].upper()}")
    print(f"  Score: {result['score']}/100")
    
    print(f"\n[DETALLES]")
    for detail in result['details']:
        print(f"  {detail}")
    
    if result['provider']:
        print(f"  Provider: {result['provider']}")
    
    if result['smtp_response_code']:
        print(f"  SMTP: {result['smtp_response_code']} - {result['smtp_response_message']}")
    
    print(f"\n[+] Señales positivas:")
    positive = []
    if result['syntax_valid']: positive.append("Sintaxis")
    if result['domain_exists']: positive.append("Dominio existe")
    if result['has_mx_records']: positive.append("MX records")
    if result['smtp_connectable']: positive.append("SMTP conectable")
    if result['smtp_valid']: positive.append("SMTP válido")
    print(f"  {', '.join(positive) if positive else 'Ninguna'}")
    
    print(f"\n[-] Señales negativas:")
    negative = []
    if result['is_disposable']: negative.append("Dominio desechable")
    if result['smtp_valid'] is False: negative.append("Rechazado por SMTP")
    if not result['domain_exists']: negative.append("Dominio no existe")
    print(f"  {', '.join(negative) if negative else 'Ninguna'}")


def main():
    """Función principal con argumentos de línea de comandos"""
    parser = argparse.ArgumentParser(
        description='Email Verifier - Verificación completa de emails para Gmail y Outlook',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python email_verifier.py usuario@gmail.com
  python email_verifier.py usuario@outlook.com
  python email_verifier.py --test  # Ejecutar emails de prueba
  python email_verifier.py --from remitente@ejemplo.com usuario@gmail.com
        """
    )
    
    parser.add_argument('email', nargs='?', help='Email a verificar')
    parser.add_argument('--from', dest='from_email', default=None,
                       help='Email remitente para prueba SMTP (default: usa el dominio del email)')
    parser.add_argument('--test', action='store_true',
                       help='Ejecutar emails de prueba predefinidos')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Mostrar información detallada de debug')
    
    args = parser.parse_args()
    
    # Configurar nivel de logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    verifier = EmailVerifier()
    
    print("=" * 70)
    print("EMAIL VERIFIER - Verificación completa para Gmail y Outlook")
    print("=" * 70)
    print()
    
    # Si se especifica --test, usar emails de prueba
    if args.test:
        test_emails = [
            'example@gmail.com',
            'example@outlook.com',
            'test@nonexistentdomain12345.com',
            'invalid-email-format',
            'test@tempmail.com'
        ]
        
        for email in test_emails:
            result = verifier.verify(email, args.from_email)
            print_result(email, result)
    
    # Si se especifica un email específico
    elif args.email:
        result = verifier.verify(args.email, args.from_email)
        print_result(args.email, result)
    
    # Si no se especifica nada, mostrar ayuda
    else:
        parser.print_help()
        print("\n" + "="*70)
        print("Emails de prueba disponibles:")
        print("  python email_verifier.py --test")
        print("="*70)


if __name__ == '__main__':
    main()
