# Email Verifier API

API REST para verificación de emails con soporte completo para Gmail y Outlook.

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

### Iniciar el servidor

```bash
python api.py
```

El servidor se ejecutará en `http://localhost:5000`

### Endpoints disponibles

#### 1. Verificar un email

**POST** `/verify/single`

```json
{
    "email": "test@gmail.com",
    "from_email": "remitente@example.com"  // opcional
}
```

**Respuesta:**
```json
{
    "email": "test@gmail.com",
    "status": "valid",
    "score": 85,
    "details": [
        "[OK] Syntax: Valid email format",
        "[OK] DNS: Domain exists",
        "[OK] MX: Found 5 MX record(s)",
        "[OK] SMTP: Connected and validated"
    ],
    "provider": "gmail",
    "smtp_response_code": 250,
    "smtp_response_message": "Recipient ok"
}
```

#### 2. Verificar múltiples emails

**POST** `/verify`

```json
{
    "emails": [
        "test@gmail.com",
        "test@outlook.com",
        "invalid-email-format"
    ],
    "from_email": "remitente@example.com"  // opcional
}
```

**Respuesta:**
```json
{
    "results": [
        {
            "email": "test@gmail.com",
            "status": "valid",
            "score": 85,
            "details": [...],
            "provider": "gmail",
            "smtp_response_code": 250,
            "smtp_response_message": "Recipient ok"
        },
        {
            "email": "test@outlook.com", 
            "status": "likely_valid",
            "score": 75,
            "details": [...],
            "provider": "outlook",
            "smtp_response_code": 250,
            "smtp_response_message": "Recipient ok"
        },
        {
            "email": "invalid-email-format",
            "status": "invalid",
            "score": 0,
            "details": ["[X] Syntax: Invalid email format"],
            "provider": null,
            "smtp_response_code": null,
            "smtp_response_message": null
        }
    ],
    "summary": {
        "total": 3,
        "valid": 1,
        "invalid": 1,
        "likely_valid": 1,
        "likely_invalid": 0,
        "unknown": 0
    }
}
```

#### 3. Estado de la API

**GET** `/health`

```json
{
    "status": "healthy",
    "service": "email-verifier-api",
    "version": "1.0.0"
}
```

#### 4. Estadísticas

**GET** `/stats`

```json
{
    "verifications_performed": 15,
    "provider_stats": {
        "gmail": 8,
        "outlook": 4,
        "yahoo": 2,
        "other": 1
    }
}
```

## Estados de verificación

- **`valid`**: Email válido y verificado
- **`likely_valid`**: Probablemente válido (score alto)
- **`unknown`**: No se puede determinar con certeza
- **`likely_invalid`**: Probablemente inválido
- **`invalid`**: Email inválido o rechazado

## Ejemplos de uso con curl

### Verificar un email

```bash
curl -X POST http://localhost:5000/verify/single \
     -H "Content-Type: application/json" \
     -d '{"email": "test@gmail.com"}'
```

### Verificar múltiples emails

```bash
curl -X POST http://localhost:5000/verify \
     -H "Content-Type: application/json" \
     -d '{"emails": ["test@gmail.com", "test@outlook.com"]}'
```

### Con email remitente personalizado

```bash
curl -X POST http://localhost:5000/verify/single \
     -H "Content-Type: application/json" \
     -d '{"email": "test@gmail.com", "from_email": "mi-empresa@mi-dominio.com"}'
```

## Pruebas

Ejecutar el script de pruebas:

```bash
python test_api.py
```

## Características

- ✅ Verificación completa de emails (sintaxis, DNS, MX, SMTP)
- ✅ Soporte específico para Gmail y Outlook
- ✅ Detección de emails desechables
- ✅ API REST con JSON
- ✅ Verificación en lote
- ✅ Estadísticas de uso
- ✅ Manejo de errores robusto
- ✅ Logging detallado

## Configuración

El servidor se ejecuta por defecto en:
- Host: `0.0.0.0` (todas las interfaces)
- Puerto: `5000`
- Modo debug: `True`

Para cambiar la configuración, modifica las últimas líneas de `api.py`.
