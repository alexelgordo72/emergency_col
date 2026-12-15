import psycopg2
import pandas as pd
import re

def ejecutar_cruce_inteligente():
    print("Conectando a la base de datos en Google Cloud...")
    try:
        conn = psycopg2.connect(
            dbname="comunidad_db", 
            user="app_sgrd_write", 
            password="AppWrite_SGRD_2026", 
            host="35.239.228.238", 
            port="5432"
        )
        cursor = conn.cursor()
        print("¡Conexión exitosa a la base de datos viva!")
    except Exception as e:
        print(f"Error de conexión: {e}")
        return

    # 1. Extraer solicitudes pendientes
    print("Extrayendo solicitudes...")
    query_solicitudes = """
        SELECT id, titulo, descripcion_detallada, datos_extra, estado_actual 
        FROM public.solicitudes 
        WHERE activo = true AND (estado_actual NOT ILIKE '%Visitado%' OR estado_actual IS NULL);
    """
    df_solicitudes = pd.read_sql_query(query_solicitudes, conn)
    print(f"Total de solicitudes por evaluar: {len(df_solicitudes)}")

    # 2. Extraer el padrón de personas y RUFes
    print("Extrayendo padrón de RUFes y personas...")
    query_rufes = """
        SELECT 
            r.numero_rufe,
            rp.documento_identidad,
            rp.nombre_completo,
            rp.telefono
        FROM rufe_personas rp
        JOIN rufe_formularios rf ON rp.rufe_formulario_id = rf.id
        JOIN rufes r ON rf.rufe_id = r.id
        WHERE r.activo = true;
    """
    df_rufes = pd.read_sql_query(query_rufes, conn)
    
    # Limpieza de datos en Pandas para facilitar el cruce
    df_rufes['cedula_clean'] = df_rufes['documento_identidad'].astype(str).str.strip().str.upper()
    df_rufes['nombre_clean'] = df_rufes['nombre_completo'].astype(str).str.strip().str.upper()
    
    # Crear diccionario de cédulas válidas
    dict_por_cedula = {}
    for _, row in df_rufes.iterrows():
        ced = row['cedula_clean']
        if ced and ced not in ['NAN', 'NONE', '', '0', 'SIN CEDULA', 'SIN_DOC']:
            dict_por_cedula[ced] = row['numero_rufe']

    match_count = 0
    actualizaciones = []

    print("Ejecutando validación registro por registro en memoria...")
    for _, sol in df_solicitudes.iterrows():
        sol_id = sol['id']
        titulo = str(sol['titulo']).upper()
        desc = str(sol['descripcion_detallada']).upper()
        datos_extra = sol['datos_extra'] or {}
        
        cedula_sol = str(datos_extra.get('documento', '')).strip().upper()
        if not cedula_sol or cedula_sol in ['NAN', 'NONE', '']:
            match_ced = re.search(r'\b\d{7,10}\b', titulo + " " + desc)
            if match_ced:
                cedula_sol = match_ced.group(0)

        rufe_encontrado = None

        # Intento 1: Por Cédula exacta
        if cedula_sol in dict_por_cedula:
            rufe_encontrado = dict_por_cedula[cedula_sol]

        # Intento 2: Por Nombre completo dentro del texto
        if not rufe_encontrado:
            for _, ruf in df_rufes.iterrows():
                nom = ruf['nombre_clean']
                if nom and len(nom) > 5 and (nom in titulo or nom in desc):
                    rufe_encontrado = ruf['numero_rufe']
                    break

        if rufe_encontrado:
            match_count += 1
            actualizaciones.append((rufe_encontrado, sol_id))

    # 3. Guardar resultados en Excel para tu revisión forense
    print(f"\n--- REPORTE DE CRUCE ---")
    print(f"Total de coincidencias encontradas: {match_count}")
    
    if actualizaciones:
        df_resultados = pd.DataFrame(actualizaciones, columns=['RUFE_Asociado', 'Solicitud_ID'])
        df_resultados.to_excel("Reporte_Solicitudes_Con_RUFE.xlsx", index=False)
        print("Se ha generado el archivo 'Reporte_Solicitudes_Con_RUFE.xlsx' con el listado exacto de las solicitudes emparejadas.")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    ejecutar_cruce_inteligente()
