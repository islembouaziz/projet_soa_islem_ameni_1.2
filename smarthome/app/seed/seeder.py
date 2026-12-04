"""
SmartHome — Idempotent Demo Data Seeder
Populates PostgreSQL with 25 realistic demo properties (apartments, villas, houses,
studios, penthouses), demo users (SELLER, BUYER, ADMIN), curated real-estate images,
and ML price predictions on first startup.
"""

import json
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.models.property import Property, PropertyType, PropertyStatus
from app.models.property_image import PropertyImage
from app.models.prediction import Prediction
from app.services.auth import hash_password
from app.ml.predictor import predictor
from app.config import settings

# Curated, reliable royalty-free Unsplash architectural/real-estate images by property type.
# Each URL is a real, high-resolution Unsplash photo matching the property category.
PROPERTY_IMAGES = {
    PropertyType.VILLA: [
        "https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=1200&q=80",
    ],
    PropertyType.HOUSE: [
        "https://images.unsplash.com/photo-1568605114967-8130f3a36994?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1570129477492-45c003edd2be?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1583608205776-bfd35f0d9f83?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?auto=format&fit=crop&w=1200&q=80",
    ],
    PropertyType.APARTMENT: [
        "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1493809842364-78817add7ffb?auto=format&fit=crop&w=1200&q=80",
    ],
    PropertyType.PENTHOUSE: [
        "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1600566753376-12c8ab7fb75b?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=1200&q=80",
    ],
    PropertyType.STUDIO: [
        "https://images.unsplash.com/photo-1536376072261-38c75010e6c9?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1554995207-c18c203602cb?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1505691938895-1758d7feb511?auto=format&fit=crop&w=1200&q=80",
    ],
}

DEMO_PROPERTIES = [
    {
        "title": "Modern Family Residence in College Creek",
        "description": "Spacious two-story family home featuring an open-concept kitchen, hardwood floors, finished basement, and landscaped backyard near parks and schools.",
        "property_type": PropertyType.HOUSE,
        "location": "CollgCr",
        "address": "412 Oakwood Ave, Ames, IA",
        "surface": 1950,
        "bedrooms": 4,
        "bathrooms": 3,
        "overall_qual": 8,
        "year_built": 2008,
        "garage_cars": 2,
        "lot_area": 9500,
        "total_basement_sf": 950,
        "price_offset": 1.02,
    },
    {
        "title": "Luxury Executive Villa in Northridge Heights",
        "description": "Architectural masterpiece with double-height foyer, gourmet chef's kitchen, granite countertops, three-car garage, and private patio.",
        "property_type": PropertyType.VILLA,
        "location": "NridgHt",
        "address": "108 Summit Ridge Dr, Ames, IA",
        "surface": 3400,
        "bedrooms": 5,
        "bathrooms": 4,
        "overall_qual": 9,
        "year_built": 2014,
        "garage_cars": 3,
        "lot_area": 14200,
        "total_basement_sf": 1600,
        "price_offset": 1.05,
    },
    {
        "title": "Cozy Downtown Apartment Near Campus",
        "description": "Bright 2-bedroom apartment with updated appliances, central air conditioning, and walking-distance access to shops and transit.",
        "property_type": PropertyType.APARTMENT,
        "location": "SWISU",
        "address": "215 Welch Ave Apt 4B, Ames, IA",
        "surface": 980,
        "bedrooms": 2,
        "bathrooms": 1,
        "overall_qual": 6,
        "year_built": 1998,
        "garage_cars": 1,
        "lot_area": 4200,
        "total_basement_sf": 0,
        "price_offset": 0.96,
    },
    {
        "title": "Charming Craftsman Home in Old Town",
        "description": "Classic Craftsman architecture with original woodwork, renovated kitchen, sun porch, and detached two-car garage on a tree-lined street.",
        "property_type": PropertyType.HOUSE,
        "location": "OldTown",
        "address": "734 Kellogg Ave, Ames, IA",
        "surface": 1520,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 6,
        "year_built": 1955,
        "garage_cars": 2,
        "lot_area": 7200,
        "total_basement_sf": 760,
        "price_offset": 0.94,
    },
    {
        "title": "Contemporary Villa in Stone Bridge",
        "description": "Stunning custom villa overlooking greenbelt trails, featuring floor-to-ceiling windows, spa master bath, and smart home automation.",
        "property_type": PropertyType.VILLA,
        "location": "StoneBr",
        "address": "89 Stone Bridge Way, Ames, IA",
        "surface": 3100,
        "bedrooms": 4,
        "bathrooms": 4,
        "overall_qual": 9,
        "year_built": 2016,
        "garage_cars": 3,
        "lot_area": 12800,
        "total_basement_sf": 1400,
        "price_offset": 1.08,
    },
    {
        "title": "Sunny 1-Bedroom Studio Loft in Somerset",
        "description": "Efficient modern studio loft with high ceilings, stainless steel appliances, in-unit laundry, and dedicated parking.",
        "property_type": PropertyType.STUDIO,
        "location": "Somerst",
        "address": "302 Stange Rd Unit 12, Ames, IA",
        "surface": 680,
        "bedrooms": 1,
        "bathrooms": 1,
        "overall_qual": 7,
        "year_built": 2012,
        "garage_cars": 1,
        "lot_area": 3000,
        "total_basement_sf": 0,
        "price_offset": 0.99,
    },
    {
        "title": "Suburban Ranch House in North Ames",
        "description": "Single-level living at its finest! Newly remodeled kitchen, spacious living room with fireplace, and large fenced yard.",
        "property_type": PropertyType.HOUSE,
        "location": "NAmes",
        "address": "1420 Carroll Ave, Ames, IA",
        "surface": 1480,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 6,
        "year_built": 1982,
        "garage_cars": 2,
        "lot_area": 8800,
        "total_basement_sf": 900,
        "price_offset": 1.00,
    },
    {
        "title": "Skyline Penthouse in Somerset Village",
        "description": "Top-floor penthouse offering panoramic views, private wraparound terrace, designer kitchen, and private elevator access.",
        "property_type": PropertyType.PENTHOUSE,
        "location": "Somerst",
        "address": "500 Somerset Blvd PH-1, Ames, IA",
        "surface": 2350,
        "bedrooms": 3,
        "bathrooms": 3,
        "overall_qual": 9,
        "year_built": 2018,
        "garage_cars": 2,
        "lot_area": 5500,
        "total_basement_sf": 0,
        "price_offset": 1.10,
    },
    {
        "title": "Spacious Family Home in Gilbert",
        "description": "Move-in ready 4-bedroom home in the sought-after Gilbert school district with open dining area, deck, and finished lower level.",
        "property_type": PropertyType.HOUSE,
        "location": "Gilbert",
        "address": "204 Meadow Ln, Ames, IA",
        "surface": 1820,
        "bedrooms": 4,
        "bathrooms": 3,
        "overall_qual": 7,
        "year_built": 2004,
        "garage_cars": 2,
        "lot_area": 9200,
        "total_basement_sf": 850,
        "price_offset": 0.98,
    },
    {
        "title": "Starter Home in Edwards Neighborhood",
        "description": "Affordable and well-maintained 2-bedroom home with updated roof, fresh exterior paint, and convenient access to Highway 30.",
        "property_type": PropertyType.HOUSE,
        "location": "Edwards",
        "address": "618 Dotson Dr, Ames, IA",
        "surface": 1050,
        "bedrooms": 2,
        "bathrooms": 1,
        "overall_qual": 5,
        "year_built": 1974,
        "garage_cars": 1,
        "lot_area": 6800,
        "total_basement_sf": 550,
        "price_offset": 0.91,
    },
    {
        "title": "Garden Apartment in Bloomington",
        "description": "Ground-floor garden apartment with private patio, open living/dining space, walk-in closets, and community clubhouse.",
        "property_type": PropertyType.APARTMENT,
        "location": "Blmngtn",
        "address": "112 Bloomington Rd Apt 103, Ames, IA",
        "surface": 1150,
        "bedrooms": 2,
        "bathrooms": 2,
        "overall_qual": 7,
        "year_built": 2007,
        "garage_cars": 1,
        "lot_area": 4500,
        "total_basement_sf": 0,
        "price_offset": 1.01,
    },
    {
        "title": "Estate Villa in Northridge",
        "description": "Expansive luxury estate featuring a home theater, wine cellar, heated 3-car garage, and mature wooded lot.",
        "property_type": PropertyType.VILLA,
        "location": "NoRidge",
        "address": "15 Northridge Pkwy, Ames, IA",
        "surface": 3650,
        "bedrooms": 5,
        "bathrooms": 4,
        "overall_qual": 10,
        "year_built": 2011,
        "garage_cars": 3,
        "lot_area": 16000,
        "total_basement_sf": 1800,
        "price_offset": 1.04,
    },
    {
        "title": "Renovated Bungalow in Brookside",
        "description": "Charming bungalow steps from Brookside Park, featuring quartz countertops, refinished oak floors, and cozy fireplace.",
        "property_type": PropertyType.HOUSE,
        "location": "BrkSide",
        "address": "325 9th St, Ames, IA",
        "surface": 1240,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 6,
        "year_built": 1962,
        "garage_cars": 1,
        "lot_area": 6400,
        "total_basement_sf": 620,
        "price_offset": 0.95,
    },
    {
        "title": "Modern 3-Bedroom Apartment in Sawyer West",
        "description": "Contemporary apartment with balcony, granite island, energy-efficient HVAC, and covered parking.",
        "property_type": PropertyType.APARTMENT,
        "location": "SawyerW",
        "address": "890 Ontario St Unit 305, Ames, IA",
        "surface": 1380,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 7,
        "year_built": 2010,
        "garage_cars": 2,
        "lot_area": 5000,
        "total_basement_sf": 0,
        "price_offset": 1.03,
    },
    {
        "title": "Woodland Retreat House in Timberland",
        "description": "Private wooded setting with wrap-around cedar deck, vaulted ceilings, stone fireplace, and walk-out basement.",
        "property_type": PropertyType.HOUSE,
        "location": "Timber",
        "address": "44 Timberland Dr, Ames, IA",
        "surface": 2250,
        "bedrooms": 4,
        "bathrooms": 3,
        "overall_qual": 8,
        "year_built": 2006,
        "garage_cars": 2,
        "lot_area": 11500,
        "total_basement_sf": 1100,
        "price_offset": 1.00,
    },
    {
        "title": "Compact Urban Studio in Meadow Village",
        "description": "Low-maintenance studio ideal for students or young professionals, featuring updated flooring and modern kitchenette.",
        "property_type": PropertyType.STUDIO,
        "location": "MeadowV",
        "address": "120 Meadow Ave Unit 8, Ames, IA",
        "surface": 590,
        "bedrooms": 1,
        "bathrooms": 1,
        "overall_qual": 5,
        "year_built": 1995,
        "garage_cars": 1,
        "lot_area": 2800,
        "total_basement_sf": 0,
        "price_offset": 0.90,
    },
    {
        "title": "Classic Two-Story in Crawford",
        "description": "Elegant traditional home with formal dining room, sun-filled family room, and mature backyard trees.",
        "property_type": PropertyType.HOUSE,
        "location": "Crawfor",
        "address": "512 Ash Ave, Ames, IA",
        "surface": 2050,
        "bedrooms": 4,
        "bathrooms": 3,
        "overall_qual": 7,
        "year_built": 1992,
        "garage_cars": 2,
        "lot_area": 9800,
        "total_basement_sf": 980,
        "price_offset": 0.97,
    },
    {
        "title": "Corner Penthouse Suite in Northridge Heights",
        "description": "Exclusive top-floor residence with 10-foot ceilings, chef's kitchen, fireplace, and sweeping views.",
        "property_type": PropertyType.PENTHOUSE,
        "location": "NridgHt",
        "address": "220 Northridge Cir PH-4, Ames, IA",
        "surface": 2600,
        "bedrooms": 3,
        "bathrooms": 3,
        "overall_qual": 9,
        "year_built": 2017,
        "garage_cars": 2,
        "lot_area": 6000,
        "total_basement_sf": 0,
        "price_offset": 1.12,
    },
    {
        "title": "Practical Family Home in Sawyer",
        "description": "Solid 3-bedroom home with fenced yard, finished rec room in basement, and oversized 2-car garage.",
        "property_type": PropertyType.HOUSE,
        "location": "Sawyer",
        "address": "1105 16th St, Ames, IA",
        "surface": 1350,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 5,
        "year_built": 1978,
        "garage_cars": 2,
        "lot_area": 7900,
        "total_basement_sf": 750,
        "price_offset": 0.98,
    },
    {
        "title": "Bright 2-Bedroom Apartment in Northwest Ames",
        "description": "Quiet residential apartment with spacious bedrooms, updated bath, and close proximity to shopping centers.",
        "property_type": PropertyType.APARTMENT,
        "location": "NWAmes",
        "address": "1804 Grand Ave Apt 202, Ames, IA",
        "surface": 1180,
        "bedrooms": 2,
        "bathrooms": 2,
        "overall_qual": 6,
        "year_built": 2001,
        "garage_cars": 1,
        "lot_area": 4800,
        "total_basement_sf": 0,
        "price_offset": 0.99,
    },
    {
        "title": "Golf Course Villa in Veenker",
        "description": "Backs directly onto Veenker Memorial Golf Course! Custom woodwork, sunroom, and pristine landscaping.",
        "property_type": PropertyType.VILLA,
        "location": "Veenker",
        "address": "14 Fairway Dr, Ames, IA",
        "surface": 2850,
        "bedrooms": 4,
        "bathrooms": 3,
        "overall_qual": 8,
        "year_built": 2003,
        "garage_cars": 3,
        "lot_area": 13200,
        "total_basement_sf": 1350,
        "price_offset": 1.06,
    },
    {
        "title": "Peaceful Home in Clear Creek",
        "description": "Secluded neighborhood feel with large deck, open kitchen, and generous storage throughout.",
        "property_type": PropertyType.HOUSE,
        "location": "ClearCr",
        "address": "77 Clear Creek Ct, Ames, IA",
        "surface": 1760,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 7,
        "year_built": 1997,
        "garage_cars": 2,
        "lot_area": 10500,
        "total_basement_sf": 880,
        "price_offset": 1.01,
    },
    {
        "title": "Modern Townhouse-Style Apartment in Mitchell",
        "description": "Two-level apartment with private entrance, attached garage, and modern open-plan main floor.",
        "property_type": PropertyType.APARTMENT,
        "location": "Mitchel",
        "address": "401 Mitchell Dr Unit B, Ames, IA",
        "surface": 1420,
        "bedrooms": 3,
        "bathrooms": 2,
        "overall_qual": 6,
        "year_built": 2005,
        "garage_cars": 2,
        "lot_area": 5200,
        "total_basement_sf": 400,
        "price_offset": 0.95,
    },
    {
        "title": "Executive Residence in Somerset",
        "description": "Immaculate 4-bedroom residence with formal study, gourmet kitchen, and professionally landscaped yard.",
        "property_type": PropertyType.HOUSE,
        "location": "Somerst",
        "address": "625 Somerset Pkwy, Ames, IA",
        "surface": 2450,
        "bedrooms": 4,
        "bathrooms": 3,
        "overall_qual": 8,
        "year_built": 2012,
        "garage_cars": 3,
        "lot_area": 10200,
        "total_basement_sf": 1150,
        "price_offset": 1.03,
    },
    {
        "title": "Cozy Villa in Northpark Villa",
        "description": "Low-maintenance luxury villa with main-floor master suite, vaulted great room, and private courtyard.",
        "property_type": PropertyType.VILLA,
        "location": "NPkVill",
        "address": "29 Northpark Ln, Ames, IA",
        "surface": 2100,
        "bedrooms": 3,
        "bathrooms": 3,
        "overall_qual": 7,
        "year_built": 2009,
        "garage_cars": 2,
        "lot_area": 7400,
        "total_basement_sf": 900,
        "price_offset": 1.00,
    },
]


def seed_demo_data(db: Session) -> None:
    """
    Idempotent seeder:
    - Creates demo users (ADMIN, SELLER, BUYER) if not already present.
    - Creates 25 demo properties if no `is_demo=True` properties exist in PostgreSQL.
    - Runs ML price prediction on each property and stores Prediction records.
    - Attaches 2-3 real estate images per property.
    """
    print("[SEED] Checking demo data...")

    # 1. Ensure demo users exist
    demo_users = [
        {
            "email": "admin@smarthome.ai",
            "username": "admin",
            "password": "AdminPassword123!",
            "full_name": "SmartHome Admin",
            "phone": "+1-555-0100",
            "role": UserRole.ADMIN,
        },
        {
            "email": "seller@smarthome.ai",
            "username": "demo_seller",
            "password": "SellerPassword123!",
            "full_name": "Alex Morgan (Demo Seller)",
            "phone": "+1-555-0101",
            "role": UserRole.SELLER,
        },
        {
            "email": "buyer@smarthome.ai",
            "username": "demo_buyer",
            "password": "BuyerPassword123!",
            "full_name": "Jordan Lee (Demo Buyer)",
            "phone": "+1-555-0102",
            "role": UserRole.BUYER,
        },
    ]

    seller_user = None
    for u_data in demo_users:
        existing = db.query(User).filter(User.email == u_data["email"]).first()
        if not existing:
            user = User(
                email=u_data["email"],
                username=u_data["username"],
                hashed_password=hash_password(u_data["password"]),
                full_name=u_data["full_name"],
                phone=u_data["phone"],
                role=u_data["role"],
                is_active=True,
            )
            db.add(user)
            db.flush()
            existing = user
            print(f"  [SEED] Created user: {u_data['email']} ({u_data['role'].value})")
        if u_data["role"] == UserRole.SELLER:
            seller_user = existing

    db.commit()

    # 2. Check if demo properties already exist (idempotent check)
    existing_demo_count = db.query(Property).filter(Property.is_demo == True).count()
    if existing_demo_count > 0:
        print(f"  [SEED] {existing_demo_count} demo properties already exist. Skipping seed.")
        return

    print(f"  [SEED] Seeding {len(DEMO_PROPERTIES)} demo properties...")

    seed_properties = DEMO_PROPERTIES[:max(0, settings.SEED_PROPERTY_COUNT)]
    for idx, p_data in enumerate(seed_properties):
        ml_features = {
            "OverallQual": p_data["overall_qual"],
            "GrLivArea": p_data["surface"],
            "TotalBsmtSF": p_data["total_basement_sf"],
            "YearBuilt": p_data["year_built"],
            "YrSold": 2010,
            "GarageCars": p_data["garage_cars"],
            "FullBath": p_data["bathrooms"],
            "HalfBath": 0,
            "BsmtFullBath": 0,
            "BsmtHalfBath": 0,
            "TotRmsAbvGrd": max(4, p_data["bedrooms"] + 3),
            "Fireplaces": 1 if p_data["overall_qual"] >= 7 else 0,
            "LotArea": p_data["lot_area"],
            "GarageArea": p_data["garage_cars"] * 240,
            "Neighborhood": p_data["location"],
            "ExterQual": "Ex" if p_data["overall_qual"] >= 9 else ("Gd" if p_data["overall_qual"] >= 7 else "TA"),
            "KitchenQual": "Ex" if p_data["overall_qual"] >= 9 else ("Gd" if p_data["overall_qual"] >= 7 else "TA"),
        }

        predicted_price = None
        prediction_was_generated = False
        if predictor.is_loaded:
            try:
                predicted_price, _ = predictor.predict(ml_features)
                prediction_was_generated = True
            except Exception as exc:
                print(f"  [SEED] Warning: ML prediction failed for '{p_data['title']}': {exc}")

        if predicted_price is None:
            # Reasonable fallback if model wasn't loaded
            predicted_price = round(p_data["surface"] * (110 + p_data["overall_qual"] * 12), 2)

        asking_price = round(predicted_price * p_data["price_offset"], -2)

        prop = Property(
            title=p_data["title"],
            description=p_data["description"],
            property_type=p_data["property_type"],
            location=p_data["location"],
            address=p_data["address"],
            surface=p_data["surface"],
            bedrooms=p_data["bedrooms"],
            bathrooms=p_data["bathrooms"],
            asking_price=asking_price,
            predicted_price=predicted_price,
            status=PropertyStatus.AVAILABLE,
            is_demo=True,
            overall_qual=p_data["overall_qual"],
            year_built=p_data["year_built"],
            garage_cars=p_data["garage_cars"],
            lot_area=p_data["lot_area"],
            has_central_air=True,
            total_basement_sf=p_data["total_basement_sf"],
            owner_id=seller_user.id,
        )
        db.add(prop)
        db.flush()

        # Attach 3 images matching the property type
        type_imgs = PROPERTY_IMAGES.get(p_data["property_type"], PROPERTY_IMAGES[PropertyType.HOUSE])
        # Rotate list based on idx so properties get varied primary images
        rotated_imgs = type_imgs[idx % len(type_imgs):] + type_imgs[:idx % len(type_imgs)]
        for img_order, img_url in enumerate(rotated_imgs[:3]):
            db.add(PropertyImage(
                property_id=prop.id,
                image_url=img_url,
                caption=f"{p_data['title']} - Photo {img_order + 1}",
                is_primary=(img_order == 0),
                order=img_order,
            ))

        # Keep fallback demo prices separate from actual model predictions.
        if prediction_was_generated:
            db.add(Prediction(
                property_id=prop.id,
                predicted_price=predicted_price,
                model_name=predictor.model_name,
                model_version=predictor.model_version,
                features_json=json.dumps(ml_features),
            ))

    db.commit()
    print(f"  [SEED] ✓ Successfully seeded {len(seed_properties)} demo properties with images.")
