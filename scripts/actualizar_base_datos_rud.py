import pandas as pd
from sqlalchemy import create_engine, text

# 1. Configuración de conexión a PostgreSQL
DB_USER = "admin_comunidad"
DB_PASSWORD = "TuPasswordSegura2026!"
DB_HOST = "35.225.251.6"
DB_PORT = "5432"
DB_NAME = "comunidad_db"

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL)

print("🔄 Leyendo rud.csv...")
df_rud = pd.read_csv('rud.csv', encoding='latin1', sep=None, engine='python')
df_rud['form_str'] = df_rud['numero_formulario'].astype(str).str.strip()
rud_dict = df_rud.drop_duplicates(subset=['form_str']).set_index('form_str')['estado_bien'].to_dict()

print(f"📊 {len(rud_dict)} registros únicos cargados desde rud.csv")
print("🔄 Conectando a PostgreSQL y actualizando la tabla public.rufe_formularios...")

actualizados = 0
with engine.begin() as conn:
    for form_num, estado in rud_dict.items():
        if pd.notna(estado):
            query = text("""
                UPDATE public.rufe_formularios 
                SET estado_bien = :estado 
                WHERE numero_formulario = :form_num AND (estado_bien IS NULL OR estado_bien = '');
            """)
            result = conn.execute(query, {"estado": estado, "form_num": form_num})
            actualizados += result.rowcount

print(f"✅ ¡Actualización completada en la base de datos! Se actualizaron {actualizados} registros.")
