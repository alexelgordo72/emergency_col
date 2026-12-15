import pandas as pd
from sqlalchemy import create_engine, text

DB_USER = "admin_comunidad"
DB_PASSWORD = "TuPasswordSegura2026!"
DB_HOST = "35.225.251.6"
DB_PORT = "5432"
DB_NAME = "comunidad_db"

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL)

print("🧹 Iniciando la limpieza profunda de la base de datos...")

with engine.begin() as conn:
    # 1. Estandarizar estado_bien en rufe_formularios a valores limpios y uniformes
    queries_limpieza = [
        ("UPDATE public.rufe_formularios SET estado_bien = 'DESTRUIDO' WHERE UPPER(estado_bien) LIKE '%DESTRUIDO%';", "Destruidos"),
        ("UPDATE public.rufe_formularios SET estado_bien = 'NO HABITABLE' WHERE UPPER(estado_bien) LIKE '%NO HABITABLE%';", "No Habitables"),
        ("UPDATE public.rufe_formularios SET estado_bien = 'AVERIADO' WHERE UPPER(estado_bien) LIKE '%AVERIADO%' OR UPPER(estado_bien) LIKE '%HABITABLE (AVERIADO)%';", "Averiados"),
        ("UPDATE public.rufe_formularios SET estado_bien = 'HABITABLE' WHERE UPPER(estado_bien) LIKE '%HABITABLE%' AND estado_bien NOT LIKE '%AVERIADO%';", "Habitables"),
        ("UPDATE public.rufe_formularios SET estado_bien = NULL WHERE UPPER(estado_bien) LIKE '%NO INFORMA%' OR estado_bien = '';", "Limpiar No Informa a NULL")
    ]
    
    for q, desc in queries_limpieza:
        res = conn.execute(text(q))
        print(f"   - {desc}: {res.rowcount} registros actualizados.")

print("✅ ¡Limpieza de la base de datos completada exitosamente!")
