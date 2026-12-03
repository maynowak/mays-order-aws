# API Documentation — May's Orders

> Detaillierte Felddefinitionen: siehe `api/endpoints.md`.
> Test-Spezifikation: siehe `api/test-cases.md`.

## 1. Basis

- **Basis-URL:** wird beim Terraform-Deployment vergeben (API Gateway Invoke URL, Woche 2).
- **Auth:** `Authorization: Bearer <Cognito-Access-Token>` (JWT).
- **Format:** JSON; Beträge als Ganzzahl in Cent (Entscheidung offen, Woche 2 finalisiert).

## 2. Operationen (Kurzübersicht)

| Methode | Pfad | Auth | Erfolg | Fehler |
|---------|------|------|--------|--------|
| POST | `/orders` | ✅ | 201 | 400, 401, 500 |
| POST | `/delegated/orders` | AWS_IAM SigV4 + RIS-MO-OWNER/1 | 201 | 400, 401, 409, 500 |
| GET | `/orders/{orderId}` | ✅ | 200 | 400, 401, 404, 500 |
| GET | `/orders?limit=&nextToken=` | ✅ | 200 | 400, 401, 500 |
| PATCH | `/orders/{orderId}/status` | ✅ | 200 | 400, 401, 404, 409, 500 |

## 3. Request-/Response-Schemas (vgl. endpoints.md)

### Order-Objekt

```json
{
  "orderId": "ord_<id>",
  "status": "PENDING",
  "orderType": "generic",
  "orderDescription": "Optionaler Bestelltext",
  "customer": { "name": "string", "email": "string" },
  "items": [ { "sku": "string", "quantity": 1, "unitPrice": 1999, "lineTotal": 3998 } ],
  "currency": "EUR",
  "totalAmount": 3998,
  "createdAt": "ISO-8601",
  "updatedAt": "ISO-8601"
}
```

## 4. Statuswerte

`PENDING`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`

## 5. Konsistenz-Regeln

- `POST /orders` bleibt Cognito-JWT-authentifiziert. Die additive RIS-Route
  `/delegated/orders` verlangt SigV4 und die signierte Assertion im Header
  `X-RIS-Owner-Assertion`; sie leitet kein Benutzer-JWT weiter. Der verifizierte
  IAM-Principal ist exakt auf einen Consumer konfiguriert und muss mit der
  signierten Assertion übereinstimmen.
- Delegierte Wiederholungen mit identischer Owner-/Consumer-/Operation-/Body-
  Bindung sind atomar idempotent. ERASE/ANONYMIZE ersetzen eine aktive Bindung
  atomar durch einen hash-only Tombstone; dieser behält einen pseudonymen
  Idempotency-Key-Hash, aber keine Owner-, Consumer- oder Order-Felder.

- Server berechnet `totalAmount` (nie der Client).
- `orderDescription` ist optional (max. 1.024 Zeichen nach Trimmen); fehlt das Feld im
  Request, bleibt es auch im gespeicherten Item und in der Antwort abwesend.
- `items[].sku` ist ein freier, nicht kataloggeprüfter String. Eigene SKU-Konventionen
  (z. B. als informative Order-Art-Markierung) sind Consumer-Verträge und kein
  Routing-Ersatz für `orderType` (siehe `endpoints.md` §2.1.1).
- Statusübergänge: nur gemäß Transition Matrix (`order-lifecycle/transition-rules.md`).
- Alle Datumsangaben in UTC (ISO-8601).
- Response bei Listen: kompakte Order-Darstellung + `nextToken`.
