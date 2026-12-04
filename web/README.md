# HomiQ frontend

This is a dependency-free, responsive frontend for the existing SmartHome FastAPI service. It uses the live API for listings, photos, accounts, price predictions, favorites, and enquiries. It does not create demo listings in the browser.

## Run locally

Start the SmartHome backend first. From the repository root:

```powershell
cd smarthome
Copy-Item .env.example .env
docker compose up --build -d
```

Then, in a second terminal from the repository root:

```powershell
cd web
python -m http.server 5500
```

Open [http://localhost:5500](http://localhost:5500). The backend's example CORS settings already allow this origin. If the API is hosted elsewhere, use **API settings** in the page footer to change its base URL. The default is `http://localhost:8001`.

The backend's setup options, database requirements, demo accounts, and API documentation are in [`../smarthome/README.md`](../smarthome/README.md) and [`../smarthome/API_CONTRACT.md`](../smarthome/API_CONTRACT.md).

## Screenshots

These captures were rendered from the frontend at desktop and mobile sizes. The API was stopped during capture, so the home and catalogue views show the implemented connection/unavailable states instead of listing data.

- [Home, desktop](./screenshots/home.png)
- [Home, mobile](./screenshots/home-mobile.png)
- [Catalogue, desktop](./screenshots/catalogue.png)
- [Sign in](./screenshots/login.png)
- [Buyer registration](./screenshots/register.png)
- [Seller registration](./screenshots/register-seller.png)

## Backend endpoints used

| Feature | Endpoints |
| --- | --- |
| Browse, filter, sort, and view properties | `GET /api/v1/properties`, `GET /api/v1/properties/{id}` |
| Register, sign in, refresh, and edit profile | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET/PUT /api/v1/auth/me` |
| Publish and manage listings | `POST /api/v1/properties`, `PUT/DELETE /api/v1/properties/{id}` |
| Read and upload property photos | `GET /api/v1/properties/{id}/images`, `POST /api/v1/properties/{id}/images/upload` |
| Request model prices and review history | `POST /api/v1/predictions/predict`, `GET /api/v1/predictions/history` |
| Price advisor | `POST /api/v1/advisor/evaluate` |
| Save homes | `GET /api/v1/favorites/my`, `POST /api/v1/favorites`, `DELETE /api/v1/favorites/{property_id}` |
| Enquiries | `POST /api/v1/enquiries`, `GET /api/v1/enquiries/sent`, `GET /api/v1/enquiries/received`, `PATCH /api/v1/enquiries/{id}/read` |

## Current API limits surfaced in the UI

- There is no user count, user directory, or user-management endpoint. The admin workspace marks that metric unavailable; it can manage properties and view received enquiries.
- Property responses include an owner ID but no public seller profile, email, or phone. Buyers contact sellers through the enquiry endpoint.
- The property list endpoint has no bathroom filter or owner filter. Bathroom filtering loads live catalogue pages and filters them in the browser; seller listings are selected from the live catalogue by owner ID.
- The price model is trained on Ames, Iowa sales and uses USD and square feet. Fields that are not captured by listing forms use the backend schema's stated baseline values. Results are labeled as indicative estimates, not appraisals.

No backend, model, or SOAP files are changed by this frontend.
