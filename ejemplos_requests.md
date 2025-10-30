# Ejemplos de Requests HTTP para Email Verifier API

## 1. Verificar un email

```bash
curl -X POST https://tu-api.railway.app/verify/single \
     -H "Content-Type: application/json" \
     -d '{"email": "test@gmail.com"}'
```

```bash
curl -X POST https://tu-api.railway.app/verify/single \
     -H "Content-Type: application/json" \
     -d '{
       "email": "test@gmail.com",
       "from_email": "mi-empresa@mi-dominio.com"
     }'
```

## 2. Verificar múltiples emails (array)

```bash
curl -X POST https://tu-api.railway.app/verify \
     -H "Content-Type: application/json" \
     -d '{
       "emails": [
         "test@gmail.com",
         "test@outlook.com",
         "invalid-email-format"
       ]
     }'
```

## 3. Verificar emails separados por comas

```bash
curl -X POST https://tu-api.railway.app/verify/comma \
     -H "Content-Type: application/json" \
     -d '{
       "emails": "test@gmail.com,test@outlook.com,invalid-email-format"
     }'
```

## 4. Con JavaScript/Fetch

```javascript
// Un email
fetch('https://tu-api.railway.app/verify/single', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    email: 'test@gmail.com'
  })
})
.then(response => response.json())
.then(data => console.log(data));

// Múltiples emails
fetch('https://tu-api.railway.app/verify', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    emails: ['test@gmail.com', 'test@outlook.com']
  })
})
.then(response => response.json())
.then(data => console.log(data));

// Emails separados por comas
fetch('https://tu-api.railway.app/verify/comma', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    emails: 'test@gmail.com,test@outlook.com'
  })
})
.then(response => response.json())
.then(data => console.log(data));
```

## 5. Con Python requests

```python
import requests

# Un email
response = requests.post('https://tu-api.railway.app/verify/single', 
                        json={'email': 'test@gmail.com'})
print(response.json())

# Múltiples emails
response = requests.post('https://tu-api.railway.app/verify', 
                        json={'emails': ['test@gmail.com', 'test@outlook.com']})
print(response.json())

# Emails separados por comas
response = requests.post('https://tu-api.railway.app/verify/comma', 
                        json={'emails': 'test@gmail.com,test@outlook.com'})
print(response.json())
```

## 6. Con Postman

**URL**: `https://tu-api.railway.app/verify/single`
**Method**: `POST`
**Headers**: `Content-Type: application/json`
**Body** (raw JSON):
```json
{
  "email": "test@gmail.com"
}
```

## 7. Health Check

```bash
curl https://tu-api.railway.app/health
```

## 8. Estadísticas

```bash
curl https://tu-api.railway.app/stats
```

## Respuesta típica:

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

## Estados posibles:

- `valid`: Email válido y verificado
- `likely_valid`: Probablemente válido (score alto)
- `unknown`: No se puede determinar con certeza
- `likely_invalid`: Probablemente inválido
- `invalid`: Email inválido o rechazado
- `error`: Error durante la verificación
