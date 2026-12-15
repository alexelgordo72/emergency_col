import pandas as pd
from sqlalchemy import create_engine, text
import json
import re

# 1. Configuración de conexión a PostgreSQL
DB_USER = "admin_comunidad"
DB_PASSWORD = "TuPasswordSegura2026!"
DB_HOST = "35.225.251.6"
DB_PORT = "5432"
DB_NAME = "comunidad_db"

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL)

TERMINOS_GENERICOS = {
    'CIUDADANO', 'SIN NOMBRE', 'NO INFORMA', 'NN', 'ANONIMO', 
    'SOLICITUD', 'REPORTE', 'PRUEBA', 'CLIENTE', 'FAMILIA', 
    'DAMNIFICADO', 'INFORMA', 'POR CONFIRMAR', 'EXTRANJERO',
    'MARCELA', 'GRUPO', 'YUMBO', 'VALLE', 'MUNICIPIO', 'VISITA'
}

def es_nombre_valido(nombre):
    if pd.isna(nombre): return False
    n_str = str(nombre).upper().strip()
    if n_str in TERMINOS_GENERICOS or len(n_str) < 6: return False
    if ' ' not in n_str: return False
    for term in TERMINOS_GENERICOS:
        if term in n_str.split(): return False
    return True

def es_documento_valido(doc):
    if pd.isna(doc): return False
    doc_str = str(doc).strip().replace('.', '').replace(',', '')
    if doc_str in ['0', '', 'NONE', 'NAN', '11111111', '12345678', '99999999', '00000000']: return False
    if len(doc_str) < 6 or not doc_str.isdigit(): return False
    return True

def es_telefono_valido(tel):
    if pd.isna(tel): return False
    tel_str = str(tel).strip().replace(' ', '').replace('-', '')
    if tel_str in ['0', '', 'NONE', 'NAN', '3111111111', '1234567']: return False
    if len(tel_str) < 7 or not tel_str.isdigit(): return False
    return True

def analisis_forense_con_telefono():
    print("🔍 Iniciando análisis forense con extracción de teléfono y documento...")
    
    query_sol = text("SELECT id AS solicitud_id, titulo AS asunto_solicitud, sector_barrio, direccion_referencia, estado_actual, descripcion_detallada, fecha_creacion, tipo_clasificacion, datos_extra FROM public.solicitudes WHERE activo = true;")
    query_censo = text("SELECT r.id AS rufe_id, r.numero_rufe, r.titulo AS rufe_titulo, p.nombre_completo, p.documento_identidad, p.telefono FROM public.rufes r LEFT JOIN public.rufe_formularios f ON f.rufe_id = r.id LEFT JOIN public.rufe_personas p ON p.rufe_formulario_id = f.id WHERE r.activo = true;")

    with engine.connect() as conn:
        df_sol = pd.read_sql(query_sol, conn)
        df_censo = pd.read_sql(query_censo, conn)

    print(f"📊 Solicitudes: {len(df_sol)} | Personas censo: {len(df_censo)}")

    # Diccionarios de referencia limpios de duplicados
    df_censo_doc = df_censo[df_censo['documento_identidad'].apply(es_documento_valido)].copy()
    df_censo_doc['doc_clean'] = df_censo_doc['documento_identidad'].astype(str).str.strip().str.replace(r'\D', '', regex=True)
    dict_cedulas = df_censo_doc.drop_duplicates(subset=['doc_clean']).set_index('doc_clean').to_dict('index')

    df_censo_tel = df_censo[df_censo['telefono'].apply(es_telefono_valido)].copy()
    df_censo_tel['tel_clean'] = df_censo_tel['telefono'].astype(str).str.strip().str.replace(r'\D', '', regex=True)
    dict_telefonos = df_censo_tel.drop_duplicates(subset=['tel_clean']).set_index('tel_clean').to_dict('index')

    df_censo_nom = df_censo[df_censo['nombre_completo'].apply(es_nombre_valido)].copy()
    df_censo_nom['nombre_clean'] = df_censo_nom['nombre_completo'].astype(str).str.upper().str.strip()
    dict_nombres = df_censo_nom.drop_duplicates(subset=['nombre_clean']).set_index('nombre_clean').to_dict('index')

    resultados = []
    
    for _, sol in df_sol.iterrows():
        estado_act = str(sol['estado_actual']).strip().upper()
        
        # Extraer teléfono y documento directamente del JSON datos_extra si existen
        datos_ex = sol['datos_extra']
        tel_solicitud = ''
        doc_solicitud = ''
        if isinstance(datos_ex, dict):
            tel_solicitud = str(datos_ex.get('telefono', ''))
            doc_solicitud = str(datos_ex.get('documento', datos_ex.get('cedula', datos_ex.get('numero_documento', ''))))
        elif isinstance(datos_ex, str):
            try:
                d_json = json.loads(datos_ex)
                tel_solicitud = str(d_json.get('telefono', ''))
                doc_solicitud = str(d_json.get('documento', d_json.get('cedula', d_json.get('numero_documento', ''))))
            except:
                pass

        # Si el estado operativo indica visita previa o cierre
        if 'VISITADO' in estado_act or 'REGISTRO_LIMPIEZA' in estado_act or 'AYUDA_ENTREGADA' in estado_act:
            resultados.append({
                'solicitud_id': sol['solicitud_id'],
                'asunto_solicitud': sol['asunto_solicitud'],
                'tipo_clasificacion': sol['tipo_clasificacion'],
                'sector_barrio': sol['sector_barrio'],
                'direccion_referencia': sol['direccion_referencia'],
                'estado_actual': sol['estado_actual'],
                'telefono_contacto': tel_solicitud,
                'documento_ciudadano': doc_solicitud,
                'rufe_encontrado': 'REGISTRO_PREVIO_EN_SISTEMA',
                'expediente_asociado': 'Cerrado por estado operativo',
                'persona_censada_match': 'N/A',
                'motivo_cruce': f"Estado actual: {sol['estado_actual']}",
                'resultado_forense': 'CASO_YA_ATENDIDO_O_CERRADO'
            })
            continue

        match_encontrado = False
        rufe_encontrado = None
        expediente_match = None
        persona_match = None
        motivo_match = None

        texto_limpio = f"{str(sol['asunto_solicitud'])} {str(sol['descripcion_detallada'])} {doc_solicitud} {tel_solicitud}"
        texto_upper = texto_limpio.upper()

        # 1. Búsqueda por Cédula
        cedulas_en_texto = re.findall(r'\b\d{6,10}\b', texto_limpio)
        for ced in cedulas_en_texto:
            if ced in dict_cedulas:
                match_encontrado = True
                info = dict_cedulas[ced]
                rufe_encontrado = info['numero_rufe']
                expediente_match = info['rufe_titulo']
                persona_match = info['nombre_completo']
                motivo_match = f"Cédula exacta: {ced}"
                break

        # 2. Búsqueda por Teléfono
        if not match_encontrado:
            telefonos_en_texto = re.findall(r'\b3\d{9}\b|\b[6-8]\d{6}\b', texto_limpio)
            for tel in telefonos_en_texto:
                if tel in dict_telefonos:
                    match_encontrado = True
                    info = dict_telefonos[tel]
                    rufe_encontrado = info['numero_rufe']
                    expediente_match = info['rufe_titulo']
                    persona_match = info['nombre_completo']
                    motivo_match = f"Teléfono exacto: {tel}"
                    break

        # 3. Búsqueda por Nombre Propio
        if not match_encontrado:
            for nom, info in dict_nombres.items():
                pattern = r'\b' + re.escape(nom) + r'\b'
                if re.search(pattern, texto_upper):
                    match_encontrado = True
                    rufe_encontrado = info['numero_rufe']
                    expediente_match = info['rufe_titulo']
                    persona_match = info['nombre_completo']
                    motivo_match = f"Nombre propio completo: {nom}"
                    break

        estado_forense = "YA_EXISTE_EN_RUFE_VERIFICADO" if match_encontrado else "REALMENTE_PENDIENTE_SIN_RUFE"

        resultados.append({
            'solicitud_id': sol['solicitud_id'],
            'asunto_solicitud': sol['asunto_solicitud'],
            'tipo_clasificacion': sol['tipo_clasificacion'],
            'sector_barrio': sol['sector_barrio'],
            'direccion_referencia': sol['direccion_referencia'],
            'estado_actual': sol['estado_actual'],
            'telefono_contacto': tel_solicitud,
            'documento_ciudadano': doc_solicitud,
            'rufe_encontrado': rufe_encontrado,
            'expediente_asociado': expediente_match,
            'persona_censada_match': persona_match,
            'motivo_cruce': motivo_match,
            'resultado_forense': estado_forense
        })

    df_res = pd.DataFrame(resultados)
    for col in df_res.select_dtypes(include=['datetimetz', 'datetime64[ns, UTC]']).columns:
        df_res[col] = df_res[col].dt.tz_localize(None)

    archivo_salida = "analisis_forense_milimetrico_definitivo.xlsx"
    df_res.to_excel(archivo_salida, index=False)

    print("\n" + "="*60)
    print("📊 RESULTADO DEL ANÁLISIS FORENSE CON TELÉFONOS Y DOCUMENTOS")
    print("="*60)
    print(df_res['resultado_forense'].value_counts())
    print("="*60)
    print(f"✅ Archivo guardado exitosamente: {archivo_salida}")

if __name__ == "__main__":
    analisis_forense_con_telefono()
