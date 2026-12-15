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

def revision_forense_limpia():
    print("🔍 Iniciando revisión forense avanzada de solicitudes pendientes...")
    
    # 2. Extracción segura de datos
    print("🔄 Extrayendo solicitudes comunitarias...")
    query_solicitudes = text("SELECT id AS solicitud_id, titulo AS asunto_solicitud, sector_barrio, direccion_referencia, estado_actual, descripcion_detallada, fecha_creacion FROM public.reportes_comunitarios WHERE activo = true;")
    
    print("🔄 Extrayendo base de RUFEs censados y personas...")
    query_rufes = text("""
        SELECT 
            r.id AS rufe_id,
            r.numero_rufe,
            r.titulo AS rufe_titulo,
            p.*
        FROM public.rufes r
        LEFT JOIN public.rufe_formularios f ON f.rufe_id = r.id
        LEFT JOIN public.rufe_personas p ON p.rufe_formulario_id = f.id
        WHERE r.activo = true AND r.estado_actual ILIKE '%Visitado%'
    """)

    with engine.connect() as conn:
        df_solicitudes = pd.read_sql(query_solicitudes, conn)
        df_rufes_personas = pd.read_sql(query_rufes, conn)

    print(f"📊 Columnas detectadas en rufe_personas: {df_rufes_personas.columns.tolist()}")

    # Detectar dinámicamente las columnas de nombre y documento sin importar el nombre exacto
    col_nombre = next((c for c in df_rufes_personas.columns if 'nombre' in c.lower()), None)
    col_doc = next((c for c in df_rufes_personas.columns if 'documento' in c.lower() or 'cedula' in c.lower()), None)

    print("⚖️ Cruzando datos en memoria para máxima precisión forense...")
    
    resultados = []
    
    # Preparar diccionarios seguros si las columnas existen
    cedulas_dict = {}
    nombres_dict = {}
    
    if col_doc and col_doc in df_rufes_personas.columns:
        df_ced = df_rufes_personas[df_rufes_personas[col_doc].notna() & (df_rufes_personas[col_doc].astype(str) != '')].drop_duplicates(subset=[col_doc])
        cedulas_dict = df_ced.set_index(col_doc).to_dict('index')
        
    if col_nombre and col_nombre in df_rufes_personas.columns:
        df_nom = df_rufes_personas[df_rufes_personas[col_nombre].notna() & (df_rufes_personas[col_nombre].astype(str) != '')].drop_duplicates(subset=[col_nombre])
        nombres_dict = df_nom.set_index(col_nombre).to_dict('index')

    for _, sol in df_solicitudes.iterrows():
        match_rufe = None
        match_exp = None
        match_persona = None
        
        desc = str(sol['descripcion_detallada'])
        asunto = str(sol['asunto_solicitud'])
        
        # Buscar coincidencia por cédula dentro de la descripción
        if cedulas_dict:
            for ced, info in cedulas_dict.items():
                if str(ced) in desc:
                    match_rufe = info.get('numero_rufe')
                    match_exp = info.get('rufe_titulo')
                    match_persona = info.get(col_nombre)
                    break
                
        # Si no hubo por cédula, buscar por nombre en el asunto
        if not match_rufe and nombres_dict:
            for nom, info in nombres_dict.items():
                if nom and str(nom).upper() in asunto.upper():
                    match_rufe = info.get('numero_rufe')
                    match_exp = info.get('rufe_titulo')
                    match_persona = info.get(col_nombre)
                    break

        resultados.append({
            'solicitud_id': sol['solicitud_id'],
            'asunto_solicitud': sol['asunto_solicitud'],
            'sector_barrio': sol['sector_barrio'],
            'direccion_referencia': sol['direccion_referencia'],
            'estado_actual': sol['estado_actual'],
            'descripcion_detallada': sol['descripcion_detallada'],
            'fecha_creacion': sol['fecha_creacion'],
            'rufe_encontrado': match_rufe,
            'expediente_asociado': match_exp,
            'persona_censada_match': match_persona
        })

    df = pd.DataFrame(resultados)

    def comprehensive_classification(row):
        text_val = str(row['asunto_solicitud']).upper() + " " + str(row['descripcion_detallada']).upper()
        if 'RUFE' in text_val:
            return 'RUFE (Formulario de Emergencia)'
        elif 'ENTREGA AHE' in text_val or 'AYUDA HUMANITARIA' in text_val or 'AHE -' in text_val:
            return 'Ayuda Humanitaria (AHE)'
        elif 'SOLICITUD' in text_val or text_val.strip().startswith('SOL-'):
            return 'Solicitud Ciudadana'
        elif 'WHATSAPP' in text_val or 'WPP' in text_val or 'WP:' in text_val:
            return 'Reporte por WhatsApp'
        elif 'CORREO' in text_val:
            return 'Reporte por Correo Electrónico'
        elif 'FISICO' in text_val or 'FÍSICO' in text_val or 'FÝSICO' in text_val or 'F’SICO' in text_val:
            return 'Reporte Físico / Emergencia'
        elif 'PRESENCIAL' in text_val:
            return 'Reporte Presencial'
        elif 'VISITA PENDIENTE' in text_val:
            return 'Visita Pendiente'
        elif 'CENSO' in text_val or 'AFECTACIÓN ESTRUCTURAL' in text_val or 'AFECTACIîN' in text_val or 'DAÑOS' in text_val or 'DA„OS' in text_val or 'DANOS' in text_val:
            return 'Censo / Afectación Estructural'
        elif 'REPORTE' in text_val or 'MANUAL' in text_val:
            return 'Reporte Comunitario / Empresa'
        else:
            return 'Otro / Sin Clasificar'

    def clean_real_pending(row):
        asunto = str(row['asunto_solicitud']).upper()
        estado = str(row['estado_actual']).upper()
        rufe_match = row['rufe_encontrado']
        
        if pd.notna(rufe_match) and str(rufe_match).strip() != '':
            return 'YA_FUE_REPORTADO_RUFE'
        if asunto.startswith('RUFE') or 'RUFE #' in asunto or 'RUFE ' in asunto:
            return 'YA_FUE_REPORTADO_RUFE'
        if 'REPETIDO' in estado or 'LIMPIEZA' in estado or 'AYUDA_ENTREGADA' in estado:
            return 'CASO_CERRADO_O_ATENDIDO'
        if 'VERIFICACION' in estado:
            return 'INTENTO_VISITA_SIN_EXITO'
        return 'REALMENTE_PENDIENTE'

    df['tipo_documento_clasificacion'] = df.apply(comprehensive_classification, axis=1)
    df['estado_forense_real'] = df.apply(clean_real_pending, axis=1)

    for col in df.select_dtypes(include=['datetimetz', 'datetime64[ns, UTC]']).columns:
        df[col] = df[col].dt.tz_localize(None)

    archivo_salida = "auditoria_solicitudes_limpia.xlsx"
    df.to_excel(archivo_salida, index=False)

    print("\n" + "="*60)
    print("📊 RESUMEN FORENSE LIMPIO DE SOLICITUDES")
    print("="*60)
    print(df['estado_forense_real'].value_counts())
    print("="*60)
    print(f"✅ Archivo limpio guardado exitosamente: {archivo_salida}")

if __name__ == "__main__":
    revision_forense_limpia()
