# API Endpoint Design — May's Orders

## 1. Übersicht

| Methode | Pfad | Zweck |
|---------|------|-------|
| POST | `/orders` | Bestellung anlegen |
| GET | `/orders/{orderId}` | Bestellung abrufen |
| GET | `/orders` | Bestellungen listen (paginiert) |
| PATCH | `/orders/{orderId}/status` | Status einer Bestellung ändern |
| POST | `/delegated/orders` | RIS-Worker-Order (IAM + RIS-MO-OWNER/1; standardmäßig deaktiviert) |

### 2.0.1 RIS worker owner assertion (candidate contract)

`POST /delegated/orders` is an additive service path authenticated by API
Gateway `AWS_IAM`. It additionally requires `X-RIS-Owner-Assertion`, a compact
RS256 assertion verified with the configured public JWKS (`kid` supports an
overlap during key rotation). It binds the mapped owner, consumer and tenant,
RIS service actor, exact HTTP operation, order/work identifiers, stable
idempotency key, `jti`, short validity, and SHA-256 digest of the versioned
canonical operation/body envelope. The API rejects missing key configuration,
unsupported resolver versions, invalid signatures, altered request content,
and expired assertions. The order write, replay-`jti` consumption and
idempotency outcome use one conditional DynamoDB transaction. Exact operation
retries return the original order; changed identity, scope, operation, work,
order, or content conflicts.

This candidate route is disabled unless `RIS_MO_OWNER_ENABLED=true`, which is
not configured by default. Existing direct Cognito-JWT routes are unchanged.
Production activation is blocked pending authorized Cognito identity mapping,
caller IAM least-privilege policy, key custody/rotation/revocation, and approved
retention/deletion semantics. Replay/idempotency rows currently have no TTL;
no retention period is inferred. Do not enable the route before the retention
decision and provider rollout plan. Test private keys and mappings are synthetic
only.
| POST | `/delegated/orders` | RIS-Worker-Order (IAM + RIS-MO-OWNER/1; standardmäßig deaktiviert) |

### 2.0.1 RIS worker owner assertion (candidate contract)

`POST /delegated/orders` ist eine additive, service-authenticated route using
API Gateway `AWS_IAM`. It additionally requires the `X-RIS-Owner-Assertion`
compact RS256 assertion, verified against the configured public JWKS (`kid`
allows an overlap during controlled key rotation). The assertion binds the
resolved user/consumer/tenant, RIS service actor, operation, order/work IDs,
stable idempotency key, short validity, unique `jti`, and SHA-256 of the
versioned canonical operation/body envelope. The handler rejects absent key
configuration, unsupported resolver versions, digest mismatches and expired or
oversized assertions. Order write, `jti` consumption and idempotency outcome are
one conditional DynamoDB transaction; exact retries return the first order,
while changed owner/consumer/tenant/operation/order/work/body bindings conflict.

The route requires `RIS_MO_OWNER_ENABLED=true`; that flag is intentionally not
set by default. Direct Cognito-JWT routes and their owner resolution are
unchanged. Production activation remains blocked pending separate release,
key-custody/rotation/revocation, authorized resolver, caller IAM policy and
retention approvals. Replay/idempotency rows currently have no TTL; no retention
period is inferred, and the route must remain disabled until an approved
retention/deletion policy and migration plan exist. Local test key material is
synthetic and must never be deployed.

## 2. Endpoint-Spezifikation

### 2.1 `POST /orders`

**Auth:** erforderlich (Cognito JWT).

**Request-Body:**

```json
{
  "customer": {
    "name": "Max Mustermann",
    "email": "max@example.com"
  },
  "items": [
    { "sku": "SKU-1001", "quantity": 2, "unitPrice": 20 }
  ],
  "currency": "EUR",
  "orderType": "generic",
  "orderDescription": "ATS-Matching einer Stellenausschreibung mit einem Lebenslauf"
}
```

`orderType` ist **optional** (Default `generic`). Er beschreibt die gewünschte fachliche
Verarbeitung (Routing), **nicht** den Eigentümer oder die aufrufende Anwendung:
namespace-fähig (`ris.document.analyze`, `jobsearch.match`), ausschließlich Kleinbuchstaben,
Ziffern, Bindestrich und Punkt als Segmenttrenner, jedes Segment beginnt mit einem Buchstaben,
max. 128 Zeichen. Unbekannte Typen werden vom Worker abgelehnt (DLQ), nicht als `generic`
verarbeitet. (MO-RC4-P02E)

`orderDescription` ist ein optionaler, menschlich lesbarer Bestelltext (1–1.024 Zeichen
nach Trimmen; Zeilenumbruch LF, Wagenrücklauf CR und Tabulator sind erlaubt). Er
beeinflusst weder Routing noch Preis-/Statusberechnung, ist **kein** Indexfeld und
**nicht** Teil der kompakten Listenprojektion (`GET /orders`). Nicht angegebene
Beschreibungen bleiben bei bestehenden Orders abwesend (kein Default, keine
Migration). Freitext kann personenbezogene Daten enthalten und wird in
Privacy-Inspect/-Export sowie Anonymisierung berücksichtigt. (MO-ORDER-DESCRIPTION-01)

**Validierung (400 VALIDATION_ERROR):**

- `customer.name`: Pflicht, nicht leer
- `customer.email`: Pflicht, gültiges E-Mail-Format
- `items`: Pflicht, mindestens 1 Position
- `items[].sku`: Pflicht
- `items[].quantity`: Ganzzahl ≥ 1
- `items[].unitPrice`: Ganzzahl ≥ 1 (Integer, keine Nachkommastellen)
- `currency`: Pflicht, 3 Zeichen (ISO-4217)
- `orderType`: optional, Default `generic`; Namensschema s. o.
- `orderDescription`: optional, nicht leer, String, max. 1.024 Zeichen nach Trimmen;
  TAB/LF/CR erlaubt; alle übrigen C0-/C1-/DEL-Steuerzeichen, Unicode-Zeilentrenner
  (U+2028/U+2029) und Surrogates werden abgelehnt
- Unbekannte Felder → 400 (strikte Validierung)

### 2.1.2 Agent-Ausführungsauftrag (A04–A06)

Eine native Agent-Order verwendet `orderType: "agent.execution"` und genau ein
nested `agentOrder`-Objekt gemäß Schema V1. In dieser Form sind Retail-Felder
(`customer`, `items`, `currency` und `orderDescription`) ausgeschlossen:

```json
{
  "orderType": "agent.execution",
  "agentOrder": {
    "schemaVersion": "1.0",
    "target": { "agentId": "addition_agent", "capability": "math.add" },
    "input": { "data": { "left": 17, "right": 25 } },
    "metadata": {
      "source": "ris-agent-ecosystem",
      "apiProfileRef": "profile-ref",
      "requestId": "request-123",
      "idempotencyKey": "request-123"
    }
  }
}
```

Für RIS OrderV1-Kompatibilität wird derselbe validierte Agent-Body stattdessen
als JSON in `orderDescription` getragen, zusammen mit dem bestehenden
`customer`, `items`- (genau eine Position im RIS-Vertrag) und `currency`-
Envelope. Mays prüft `orderDescription` auf Länge/Zeichen und validiert das
dekodierte Objekt erneut nach Agent-Order V1; beliebiger Freitext wird nicht als
Agent-Auftrag akzeptiert. Beide Formen erzeugen eine serverseitig persistierte
Agent-Order, die der Result-Consumer an Work-ID und Korrelations-ID bindet.

Der Agent-Body wird streng validiert und mit der verifizierten JWT-Owner-Identität
gespeichert. Client-Metadaten sind keine Autorisierung. Die optionale
`ORDER_DISPATCH_QUEUE_URL` ermöglicht den separaten Dispatch an RIS; Retail-
Orders bleiben auf ihrem vorhandenen SQS-Worker-Pfad. Dispatch bindet eine
serverseitige Work-ID an die gespeicherte Order. Resultate werden ausschließlich
über den internen, HMAC-signierten Consumer angenommen. Die öffentliche API hat
keine Result-Schreibroute. In der Detailantwort erscheint `agentOrder` nur für
den verifizierten Owner und in bereinigter Projektion; `processing` enthält nur
freigegebene Ergebnisfelder. Die kompakte Listenprojektion bleibt minimal.

Die optionale Order-Form wird in Privacy-Export als sichere Owner-Projektion
ausgegeben; `ANONYMIZE` entfernt Agent-Input, Ergebnisdaten, Dispatch-Bindung
und Identitätsattribute. Ein fehlendes Dispatch-Ziel oder ein Transportfehler
ändert nicht die Owner-Prüfung und begründet keine öffentliche Schreibbefugnis.

### 2.1.1 Eigene SKU-Konventionen (Empfehlung, nicht normativ)

`items[].sku` ist ein **freier String** und wird nicht gegen einen Produktkatalog
geprüft. Das Feld `orderType` bleibt das Feld für Routing/Verarbeitung; `sku` ist
standardmäßig eine Positionskennung. Interne Consumer dürfen `sku` zusätzlich als
**informative Order-Art-Markierung** verwenden, wenn sie die Bedeutung selbst
definieren und dokumentieren.

Empfohlene Regeln für eigene Definitionen:

- Stabile, dokumentierte Konvention (z. B. Präfix/Namespace: `RIS-ATS-MATCHING`,
  `BASKET-X`); Bedeutung und Version in der Consumer-Integrationsdoku festhalten.
- Kurzer, druckbarer Text; keine Secrets, Tokens oder personenbezogenen Daten.
- Unbekannte/ältere SKUs fail-safe behandeln (kein Absturz, keine stille
  Fehlinterpretation); `sku` niemals für Autorisierung oder als Ersatz für
  `orderType` verwenden.
- Die API erzwingt nur „nicht leer“ (Whitespace-only → 400); sie trimmt den Wert
  nicht, und es gibt keine Katalog- oder Längenprüfung. Konventionen deshalb
  konservativ halten.
- Preis bleibt Pflicht: Auch eine reine Marker-Position braucht `quantity >= 1`
  und `unitPrice >= 1`; ein interner Platzhalterpreis muss dokumentiert sein.
- `items` ist nach dem Anlegen über die öffentliche API unveränderlich
  (`PATCH /orders/{id}/status` ändert nur den Status). Direkte Tabellenschreiber
  (z. B. RIS) müssen den dokumentierten Tabellenvertrag einhalten.

**Beispiel (informativ, kein Vertrag):** Ein interner Consumer A verwendet beim
Anlegen (oder als autorisierter direkter Tabellenschreiber) den SKU-Wert
`Benutze Bestellung auf Korb X` als Order-Art-Hinweis, führt seine Verarbeitung
aus und meldet seinen eigenen Zustand „wartet“ in seinem Verarbeitungsstatus —
nicht durch ein Umschreiben von `items` über die öffentliche API.

```json
"items": [
  {
    "sku": "Benutze Bestellung auf Korb X",
    "quantity": 1,
    "unitPrice": 199
  }
]
```

A liest den Wert, verarbeitet die Order und dokumentiert „wartet“ in seinem
eigenen Ergebnis/Status. Der Wert ist ein Beispiel für eine freie Konvention;
für maschinelle Verarbeitung ist ein kurzer, stabiler Token (z. B. `BASKET-X`)
statt eines Satzes empfehlenswert. (SKU-Empfehlung, 2026-11-24)

**Antwort 201:**

```json
{
  "orderId": "ord_2f4b1c9e...",
  "status": "PENDING",
  "orderType": "generic",
  "orderDescription": "ATS-Matching einer Stellenausschreibung mit einem Lebenslauf",
  "customer": { "name": "Max Mustermann", "email": "max@example.com" },
  "items": [ { "sku": "SKU-1001", "quantity": 2, "unitPrice": 20, "lineTotal": 40 } ],
  "currency": "EUR",
  "totalAmount": 40,
  "createdAt": "2026-08-17T12:00:00.000Z",
  "updatedAt": "2026-08-17T12:00:00.000Z"
}
```

**Semantik:** `totalAmount` = Σ (quantity × unitPrice). Server berechnet den Betrag, nie der Client.

**Eigentümer (MO-RC4-P02):** Jede Bestellung gehört genau einem Benutzer. Der Eigentümer
wird **ausschließlich** aus dem verifizierten JWT-Kontext gelesen (`sub` aus
`requestContext.authorizer.jwt.claims`) und dauerhaft gespeichert (`subjectId` + GSI2).
Der Request-Body kann keinen Eigentümer setzen: ein Feld `subjectId` ist ein unbekanntes
Feld und wird mit **400 `VALIDATION_ERROR`** abgelehnt. Fehlt die verifizierte Identität
(z. B. direkter Lambda-Invoke ohne Autorizer), antwortet der Handler mit
**401 `UNAUTHORIZED`** — es wird kein Ersatz-Eigentümer abgeleitet (fail-closed).
Zusätzlich muss der Consumer aus dem Token ableitbar sein (`iss` + `client_id` bzw. `aud`);
fehlt er, wird der Aufruf mit 401 abgelehnt (MO-RC4-P02A).

### 2.2 `GET /orders/{orderId}`

**Auth:** erforderlich.

**Pfad:** `orderId` (String, Format `ord_` + Alphanumerisch)

**Antwort 200:** Order-Objekt wie oben (einschließlich `orderDescription`, falls vorhanden).

**Fehler:**
- 404 `ORDER_NOT_FOUND` — Order existiert nicht **oder** gehört einem anderen Owner/Consumer
- 400 `VALIDATION_ERROR` — ungültiges `orderId`-Format
- 401 `UNAUTHORIZED` — fehlende/ungültige Identität

**Autorisierung (MO-RC4-P02H-A):** Zugriff nur, wenn `order.subjectId == JWT.sub`
**und** `order.consumerId == verifizierter Consumer`. Legacy-Orders ohne vollständige
Identität liefern 404 (fail-closed, keine Migration).

### 2.3 `GET /orders`

**Auth:** erforderlich.

**Query-Parameter (alle optional):**

| Parameter | Typ | Standard | Zweck |
|-----------|-----|----------|-------|
| `limit` | int | 20 | Max. Anzahl Items (1–100) |
| `nextToken` | string | – | Pagination-Token (nicht öffentliche Order-ID) |

**Antwort 200:**

```json
{
  "orders": [ { "orderId": "...", "status": "PENDING", "customer": { "name": "..." }, "totalAmount": 40, "createdAt": "...", "updatedAt": "..." } ],
  "nextToken": "eyJ...",
  "count": 20
}
```

`nextToken` fehlt, wenn keine weiteren Seiten existieren.

**Autorisierung (MO-RC4-P02H-A):** Die Liste enthält ausschließlich Orders des
verifizierten Owners **und** Consumers (GSI2-Partition `SUBJECT#<sub>` plus
Consumer-Prüfung). Fremde Orders erscheinen nicht. `nextToken` ist ein GSI2-Cursor;
alte GSI1-Token werden mit **400 `VALIDATION_ERROR`** abgelehnt. Ohne Identität: **401**.

### 2.4 `PATCH /orders/{orderId}/status`

**Auth:** erforderlich.

**Request-Body:**

```json
{ "status": "CONFIRMED" }
```

**Validierung:**
- `status` Pflicht, muss ein gültiger Statuswert sein (`PENDING|CONFIRMED|PROCESSING|SHIPPED|DELIVERED|CANCELLED`)

**Antwort 200:** aktualisiertes Order-Objekt (neuer `status`, neuer `updatedAt`).

**Fehler:**
- 404 `ORDER_NOT_FOUND`
- 400 `VALIDATION_ERROR` (ungültiger Status-String)
- 409 `INVALID_TRANSITION` (Transition nicht erlaubt, enthält `currentStatus` + `requestedStatus`)
- 409 `CONFLICTED_UPDATE` (Conditional-Check verloren → konkurrierendes Update hat gewonnen)
- 404 `ORDER_NOT_FOUND` — fremde/legacy Order (die Owner- und Consumer-Bedingung ist Teil
  derselben Conditional-Expression; ein fremder Storno schlägt fehl und verändert nichts)
- 401 `UNAUTHORIZED` — fehlende/ungültige Identität

## 3. Fehlerformat (einheitlich)

```json
{
  "error": {
    "code": "INVALID_TRANSITION",
    "message": "Transition from PROCESSING to CANCELLED is not allowed",
    "details": { "currentStatus": "PROCESSING", "requestedStatus": "CANCELLED" }
  }
}
```

| HTTP | Code | Bedeutung |
|------|------|-----------|
| 400 | `VALIDATION_ERROR` | Request validiert nicht |
| 401 | `UNAUTHORIZED` | Fehlendes/ungültiges Token |
| 403 | `FORBIDDEN` | Authentifiziert, aber nicht berechtigt |
| 404 | `ORDER_NOT_FOUND` | Order existiert nicht |
| 409 | `INVALID_TRANSITION` | Statusübergang ungültig |
| 409 | `CONFLICTED_UPDATE` | Konkurrierendes Update (Conditional Check verloren) |
| 500 | `INTERNAL_ERROR` | Unerwarteter Fehler (nur generisch nach außen) |

## 4. Offene API-Entscheidungen (Woche 1/2)

| Frage | Stand |
|-------|-------|
| `GET /orders` Sortierung (createdAt absteigend) | Fix: absteigend |
| Vollständige Order-Objekte vs. kompakte Liste | Fix: kompakte Liste (Sparsamkeit) |
| `POST /orders` Response 201 inkl. Location-Header | Entscheidung offen, in API-Dokumentation Woche 2 finalisiert |
