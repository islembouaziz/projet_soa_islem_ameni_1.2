# SmartHome API Contract — Frontend Collaboration Guide

**Base URL:** `http://localhost:8001`  
**Swagger UI:** `http://localhost:8001/docs`  
**ReDoc:** `http://localhost:8001/redoc`

> [!IMPORTANT]
> **Authentication:** Protected endpoints require `Authorization: Bearer <access_token>` in the HTTP header.

---

## Error Response Format

All HTTP errors follow FastAPI's standard JSON format:

```json
{
  "detail": "Human-readable error description"
}
```

Validation errors (HTTP `422 Unprocessable Entity`):

```json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": ["body", "asking_price"],
      "msg": "Input should be greater than 0",
      "input": -100
    }
  ]
}
```

---

## 1. Authentication & Users (`/api/v1/auth`)

### `POST /api/v1/auth/register`
- **Auth:** Public
- **Roles:** `BUYER` or `SELLER`. Public registration cannot create administrators.
- **Request JSON:**
```json
{
  "email": "john@example.com",
  "username": "johndoe",
  "password": "StrongPassword123!",
  "full_name": "John Doe",
  "phone": "+1-555-0199",
  "role": "SELLER"
}
```
- **Response JSON (`201 Created`):**
```json
{
  "id": 4,
  "email": "john@example.com",
  "username": "johndoe",
  "full_name": "John Doe",
  "phone": "+1-555-0199",
  "role": "SELLER",
  "is_active": true,
  "created_at": "2026-11-27T12:00:00"
}
```

### `POST /api/v1/auth/login`
- **Auth:** Public
- **Demo Accounts (seeded automatically):**
  - Seller: `seller@smarthome.ai` / `SellerPassword123!`
  - Buyer: `buyer@smarthome.ai` / `BuyerPassword123!`
  - Admin: `admin@smarthome.ai` / `AdminPassword123!`
- **Request JSON:**
```json
{
  "email": "seller@smarthome.ai",
  "password": "SellerPassword123!"
}
```
- **Response JSON (`200 OK`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### `POST /api/v1/auth/refresh`
- **Auth:** Public (requires valid `refresh_token`)
- **Request JSON:** `{"refresh_token": "..."}`
- **Response JSON (`200 OK`):** Same as `/login`.

### `GET /api/v1/auth/me` & `PUT /api/v1/auth/me`
- **Auth:** Bearer Token required
- **`PUT` Request JSON:**
```json
{
  "full_name": "Johnathan Doe",
  "phone": "+1-555-0188"
}
```

---

## 2. Properties & Catalogue (`/api/v1/properties`)

### `GET /api/v1/properties`
- **Auth:** Public (reads from PostgreSQL replica when configured)
- **Query Parameters:**
  - `page` (int, default `1`)
  - `page_size` (int, default `12`, max `100`)
  - `property_type` (`APARTMENT`, `HOUSE`, `VILLA`, `STUDIO`, `PENTHOUSE`)
  - `location` (string, partial match, e.g. `CollgCr`)
  - `min_price`, `max_price` (float)
  - `min_surface`, `max_surface` (float, sq ft)
  - `min_bedrooms`, `max_bedrooms` (int)
  - `status` (`AVAILABLE`, `PENDING`, `SOLD`, `WITHDRAWN`)
  - `search` (string, searches title, description, location)
  - `is_demo` (bool)
  - `sort_by` (`created_at`, `asking_price`, `surface`, `bedrooms`)
  - `sort_order` (`asc`, `desc`)
- **Response JSON (`200 OK`):**
```json
{
  "items": [
    {
      "id": 1,
      "title": "Modern Family Residence in College Creek",
      "description": "Spacious two-story family home...",
      "property_type": "HOUSE",
      "location": "CollgCr",
      "address": "412 Oakwood Ave, Ames, IA",
      "surface": 1950.0,
      "bedrooms": 4,
      "bathrooms": 3,
      "asking_price": 245000.0,
      "predicted_price": 240196.0,
      "status": "AVAILABLE",
      "is_demo": true,
      "overall_qual": 8,
      "year_built": 2008,
      "garage_cars": 2,
      "lot_area": 9500.0,
      "has_central_air": true,
      "total_basement_sf": 950.0,
      "owner_id": 2,
      "created_at": "2026-11-27T12:00:00",
      "updated_at": "2026-11-27T12:00:00",
      "images": [
        {
          "id": 1,
          "image_url": "https://images.unsplash.com/photo-1568605114967-8130f3a36994?auto=format&fit=crop&w=1200&q=80",
          "caption": "Modern Family Residence in College Creek - Photo 1",
          "is_primary": true,
          "order": 0
        }
      ]
    }
  ],
  "total": 25,
  "page": 1,
  "page_size": 12,
  "total_pages": 3
}
```

### `GET /api/v1/properties/{property_id}`
- **Auth:** Public

### `POST /api/v1/properties`
- **Auth:** Bearer Token (`SELLER` or `ADMIN` role required)
- **Request JSON:**
```json
{
  "title": "Sunny 3-Bedroom Villa",
  "description": "Recently renovated villa with garden.",
  "property_type": "VILLA",
  "location": "NridgHt",
  "address": "99 Maple St, Ames, IA",
  "surface": 2600,
  "bedrooms": 3,
  "bathrooms": 3,
  "asking_price": 325000,
  "overall_qual": 8,
  "year_built": 2015,
  "garage_cars": 2,
  "lot_area": 11000,
  "has_central_air": true,
  "total_basement_sf": 1200,
  "images": [
    {
      "image_url": "https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=80",
      "caption": "Front view",
      "is_primary": true,
      "order": 0
    }
  ]
}
```

### `PUT /api/v1/properties/{property_id}` & `DELETE /api/v1/properties/{property_id}`
- **Auth:** Bearer Token (Owner or `ADMIN`)

### `POST /api/v1/properties/{property_id}/images` & `GET /api/v1/properties/{property_id}/images`
- **Auth:** `POST` requires Owner or `ADMIN`; `GET` is Public.

### `POST /api/v1/properties/{property_id}/images/upload`
- **Auth:** Owner or `ADMIN`
- **Content type:** `multipart/form-data`, file field named `file`; optional `caption` and `is_primary` query parameters.
- **Accepted files:** JPEG, PNG, WebP, or GIF, up to 10 MiB. The response contains an `/uploads/...` URL.

---

## 3. ML Price Predictions (`/api/v1/predictions`)

### `POST /api/v1/predictions/predict`
- **Auth:** Public. If `property_id` is supplied, the caller must own that listing or be an `ADMIN`.
- **Request JSON:**
```json
{
  "OverallQual": 7,
  "GrLivArea": 1800,
  "TotalBsmtSF": 900,
  "YearBuilt": 2005,
  "YrSold": 2010,
  "GarageCars": 2,
  "FullBath": 2,
  "TotRmsAbvGrd": 8,
  "Fireplaces": 1,
  "LotArea": 9000,
  "Neighborhood": "CollgCr",
  "ExterQual": "Gd",
  "KitchenQual": "Gd",
  "property_id": null
}
```
- **Response JSON (`200 OK`):**
```json
{
  "id": 26,
  "predicted_price": 215432.5,
  "model_name": "RandomForest",
  "model_version": "sha256:artifact-fingerprint",
  "property_id": null,
  "summary": {
    "house_age": 5,
    "total_sf": 2700,
    "price_per_sqft": 79.79,
    "overall_qual": 7,
    "neighborhood": "CollgCr"
  },
  "created_at": "2026-11-27T12:05:00"
}
```

### `GET /api/v1/predictions/history`
- **Auth:** Public
- **Query Parameters:** `property_id` (optional), `limit` (default `50`)

---

## 4. AI Price Advisor (`/api/v1/advisor`)

### `POST /api/v1/advisor/evaluate`
- **Auth:** Public
- **Request JSON:**
```json
{
  "property_id": 1,
  "asking_price": 280000,
  "OverallQual": 8,
  "GrLivArea": 1950,
  "TotalBsmtSF": 950,
  "YearBuilt": 2008,
  "Neighborhood": "CollgCr"
}
```
- **Response JSON (`200 OK`):**
```json
{
  "asking_price": 280000.0,
  "predicted_price": 240196.0,
  "similar_properties_avg": 238500.0,
  "similar_properties_count": 7,
  "evaluation": "ABOVE_MARKET",
  "evaluation_label": "Price above estimated market value",
  "price_difference_pct": 16.57,
  "recommendation": "Your asking price ($280,000) is 16.6% above the ML estimated market value ($240,196)...",
  "suggested_price_range": {
    "min": 225784.24,
    "max": 254607.76
  },
  "feature_importance": [
    {
      "feature": "num__OverallQual",
      "importance": 28450.12,
      "direction": "positive",
      "shap_value": 28450.12
    }
  ],
  "shap_available": true,
  "disclaimer": "This evaluation is based on a Random Forest model trained on the Ames, Iowa housing dataset..."
}
```

---

## 5. Favorites (`/api/v1/favorites`)

- **`POST /api/v1/favorites`** (Auth required) — Body: `{"property_id": 1}`
- **`GET /api/v1/favorites/my`** (Auth required) — Returns user's saved favorites with property summary.
- **`DELETE /api/v1/favorites/{property_id}`** (Auth required) — Removes favorite.

---

## 6. Enquiries (`/api/v1/enquiries`)

- **`POST /api/v1/enquiries`** (Auth required) — Body: `{"property_id": 1, "subject": "Viewing request", "message": "I would like to schedule a tour this weekend."}`
- **`GET /api/v1/enquiries/sent`** (Auth required) — Enquiries sent by current user.
- **`GET /api/v1/enquiries/received`** (Auth required) — Enquiries received by property owner.
- **`PATCH /api/v1/enquiries/{enquiry_id}/read`** (Auth required, owner/admin) — Body: `{"is_read": true}`

---

## 7. SOAP/XML Integration (`/api/v1/soap` & Port `7000`)

- **Java JAX-WS Endpoint:** `http://localhost:7000/HousePriceService`
- **WSDL:** `http://localhost:7000/HousePriceService?wsdl`
- **Operations:** `predictPrice(houseFeatures)`, `getStatus()`, `getDatasetStats()`
- **SmartHome REST-to-SOAP Bridge:**
  - `GET /api/v1/soap/status` — Checks Java SOAP service reachability.
  - `POST /api/v1/soap/predict` — Sends SOAP/XML envelope to Java service and returns parsed prediction.
