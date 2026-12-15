import pandas as pd
import numpy as np

print("📂 Cargando archivos rud.csv e isabella-09-10_3.csv...")
df_rud = pd.read_csv('rud.csv', encoding='latin1', sep=None, engine='python')
df_isabella = pd.read_csv('isabella-09-10_3.csv', encoding='latin1', sep=None, engine='python')

print(f"   - Total filas en rud.csv: {len(df_rud)}")
print(f"   - Total filas en isabella-09-10_3.csv: {len(df_isabella)}")

# 1. Limpieza y normalización de cédulas y formularios para un cruce robusto
df_rud['doc_clean'] = df_rud['numero_documento'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip().str.upper()
df_rud['form_clean'] = df_rud['numero_formulario'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

# Identificar columna de cédula y RUFE en isabella
col_cedula_isabella = df_isabella.columns[8] # 'Número de cédula'
col_rufe_isabella = 'RUFE' if 'RUFE' in df_isabella.columns else df_isabella.columns[16]

df_isabella['doc_clean'] = df_isabella[col_cedula_isabella].astype(str).str.replace(r'\.0$', '', regex=True).str.strip().str.upper()
df_isabella['rufe_clean'] = df_isabella[col_rufe_isabella].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

isabella_docs = set(df_isabella['doc_clean'].dropna()) - {'NAN', 'NONE', '', 'NAN'}
isabella_rufes = set(df_isabella['rufe_clean'].dropna()) - {'NAN', 'NONE', '', 'NAN', 'SIN RUFE'}

# 2. Cruce estricto validando cédula y RUFE/formulario
match_cedula = df_rud['doc_clean'].isin(isabella_docs)
match_rufe = df_rud['form_clean'].isin(isabella_rufes)

df_rud['recibio_ayuda'] = np.where((match_cedula) | (match_rufe), 'SÍ', 'NO')

# 3. Limpiar columnas temporales de control
df_rud.drop(columns=['doc_clean', 'form_clean'], inplace=True, errors='ignore')

# 4. Guardar archivo nuevo
output_filename = 'rud_con_ayuda_isabella.csv'
df_rud.to_csv(output_filename, index=False, encoding='utf-8-sig')

print("\n" + "="*50)
print("📊 RESUMEN DE LA MARCA DE AYUDAS (ISABELLA)")
print("="*50)
print(df_rud['recibio_ayuda'].value_counts())
print(f"\n✅ Archivo generado con éxito: {output_filename}")
print(f"   Total registros intactos: {len(df_rud)} (Totales preservados correctamente).")
