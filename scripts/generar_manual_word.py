#!/usr/bin/env python3
"""
Genera el MANUAL DE PROCESAMIENTO DE RUFEs en formato Word.
"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import datetime
import os

def agregar_titulo(doc, texto, nivel=1):
    return doc.add_heading(texto, level=nivel)

def agregar_parrafo(doc, texto, bold=False, italic=False):
    p = doc.add_paragraph()
    run = p.add_run(texto)
    run.bold = bold
    run.italic = italic
    return p

def agregar_codigo(doc, codigo):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    run = p.add_run(codigo)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x1F, 0x3F, 0x5F)
    pPr = p._element.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), 'F0F0F0')
    pPr.append(shd)
    return p

def agregar_tabla(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Light Grid Accent 1'
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    return table

def agregar_nota(doc, texto, tipo='INFO'):
    """Agrega una nota destacada."""
    colores = {
        'INFO': 'E3F2FD',
        'WARNING': 'FFF3E0',
        'CRITICAL': 'FFEBEE',
        'SUCCESS': 'E8F5E9',
    }
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    run = p.add_run(f"[{tipo}] {texto}")
    run.bold = True
    pPr = p._element.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), colores.get(tipo, 'F0F0F0'))
    pPr.append(shd)
    return p

def main():
    print("="*60)
    print("GENERANDO MANUAL DE PROCESAMIENTO DE RUFEs")
    print("="*60)
    
    doc = Document()
    
    # =====================================================
    # PORTADA
    # =====================================================
    titulo = doc.add_heading('MANUAL DE PROCESAMIENTO DE RUFEs', 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    subtitulo = doc.add_paragraph('Sistema de Auditoría Forense SGRD')
    subtitulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in subtitulo.runs:
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    
    doc.add_paragraph()
    
    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info.add_run(f"Versión: 2.0\n").bold = True
    info.add_run(f"Fecha: {datetime.now().strftime('%Y-%m-%d')}\n")
    info.add_run(f"Autor: Alex + DeepSeek\n")
    info.add_run(f"Sistema: SGRD - Yumbo")
    
    doc.add_page_break()
    
    # =====================================================
    # IMPORTANTE: VARIABLES DINAMICAS
    # =====================================================
    doc.add_heading('IMPORTANTE: Variables dinámicas', 1)
    
    agregar_nota(doc, 
        'Los nombres de los archivos generados CAMBIAN en cada ejecución. '
        'Siempre usan la fecha/hora actual. NO hardcodear nombres.', 
        'CRITICAL')
    
    doc.add_paragraph()
    agregar_parrafo(doc, 'Los archivos generados usan la variable LOTE_ID, que puede ser:', bold=True)
    
    doc.add_paragraph('Opción 1: Nombre automático con fecha', style='List Bullet')
    agregar_codigo(doc, 'LOTE_$(date +%Y%m%d_%H%M%S)\n# Ejemplo: LOTE_20260927_143052')
    
    doc.add_paragraph('Opción 2: Nombre personalizado', style='List Bullet')
    agregar_codigo(doc, 'MERGE_1630\n# Ejemplo: MERGE_1629, MERGE_1631, etc.')
    
    doc.add_paragraph()
    agregar_parrafo(doc, 'Archivos generados por cada lote:', bold=True)
    
    agregar_tabla(doc,
        ['Archivo', 'Descripción'],
        [
            ['auditoria_<LOTE_ID>.csv', 'Detalle de los RUFEs procesados'],
            ['actualizaciones_<LOTE_ID>.sql', 'SQL de actualización'],
            ['auditoria_<LOTE_ID>.log', 'Log de ejecución (opcional)'],
        ])
    
    doc.add_paragraph()
    agregar_nota(doc,
        'Para encontrar el archivo más reciente, usar:\n'
        'ls -t ~/Documents/sgrd_final/actualizaciones_*.sql | head -1',
        'INFO')
    
    doc.add_page_break()
    
    # =====================================================
    # INDICE
    # =====================================================
    doc.add_heading('INDICE', 1)
    indices = [
        '1. Requisitos previos',
        '2. Estructura de tablas',
        '3. Preparar archivo de entrada',
        '4. Ejecutar auditoría',
        '5. Revisar resultados',
        '6. Aplicar cambios',
        '7. Crear RUFE nuevo',
        '8. Comandos rápidos',
        '9. Resumen del flujo',
        '10. Variables dinámicas',
    ]
    for item in indices:
        doc.add_paragraph(item, style='List Number')
    
    doc.add_page_break()
    
    # =====================================================
    # 1. REQUISITOS PREVIOS
    # =====================================================
    doc.add_heading('1. REQUISITOS PREVIOS', 1)
    
    doc.add_heading('1.1 Ubicación de archivos', 2)
    agregar_parrafo(doc, 'Todos los comandos se ejecutan desde:')
    agregar_codigo(doc, 'cd ~/Documents/sgrd_final')
    
    doc.add_heading('1.2 Verificar conexión a la BD', 2)
    agregar_codigo(doc, 'python3 test_conexion.py')
    
    doc.add_heading('1.3 Verificar dependencias', 2)
    agregar_codigo(doc, '''python3 --version
python3 -c "import psycopg2; print('OK')"''')
    
    doc.add_page_break()
    
    # =====================================================
    # 2. ESTRUCTURA DE TABLAS
    # =====================================================
    doc.add_heading('2. ESTRUCTURA DE TABLAS', 1)
    
    doc.add_heading('2.1 staging_rufes_verificados (temporal)', 2)
    agregar_tabla(doc,
        ['Columna', 'Tipo', 'Descripción'],
        [
            ['id', 'serial', 'ID autoincremental'],
            ['rufe', 'varchar(20)', 'Número de RUFE'],
            ['nombre_completo', 'varchar(255)', 'Nombre del jefe de hogar'],
            ['cedula', 'varchar(20)', 'Cédula'],
            ['telefono', 'varchar(20)', 'Teléfono'],
            ['direccion', 'varchar(255)', 'Dirección'],
            ['barrio', 'varchar(100)', 'Barrio/Sector'],
            ['corregimiento', 'varchar(100)', 'Corregimiento'],
            ['prioridad', 'varchar(20)', 'Prioridad'],
            ['observaciones', 'text', 'Observaciones'],
            ['fecha_rufe', 'varchar(20)', 'Fecha del RUFE'],
            ['personas_hogar', 'text', 'Personas del hogar'],
            ['fecha_carga', 'timestamp', 'Fecha de carga'],
        ])
    
    doc.add_heading('2.2 auditoria_rufes (permanente)', 2)
    agregar_tabla(doc,
        ['Columna', 'Tipo', 'Descripción'],
        [
            ['id', 'serial', 'ID autoincremental'],
            ['lote', 'varchar(50)', 'Identificador del lote'],
            ['rufe', 'varchar(20)', 'Número de RUFE'],
            ['reporte_id', 'uuid', 'ID del reporte'],
            ['campos_actualizados', 'text', 'Campos actualizados'],
            ['valores_anteriores', 'text', 'Valores antes del cambio'],
            ['valores_nuevos', 'text', 'Valores después del cambio'],
            ['estado_verificacion', 'varchar(30)', 'VERIFICADO/ACTUALIZAR/DISCREPANCIA/NO_ENCONTRADO'],
            ['observaciones', 'text', 'Observaciones'],
            ['fecha_actualizacion', 'timestamp', 'Fecha del cambio'],
        ])
    
    doc.add_heading('2.3 auditoria_lotes (permanente)', 2)
    agregar_tabla(doc,
        ['Columna', 'Tipo', 'Descripción'],
        [
            ['id', 'serial', 'ID autoincremental'],
            ['lote', 'varchar(50)', 'Identificador único del lote'],
            ['descripcion', 'text', 'Descripción del lote'],
            ['total_rufes', 'integer', 'Total de RUFEs procesados'],
            ['rufes_verificados', 'integer', 'RUFEs sin cambios'],
            ['rufes_con_discrepancias', 'integer', 'RUFEs con cambios'],
            ['rufes_no_encontrados', 'integer', 'RUFEs no encontrados'],
            ['fecha_inicio', 'timestamp', 'Inicio del lote'],
            ['fecha_fin', 'timestamp', 'Fin del lote'],
            ['estado', 'varchar(20)', 'EN_PROCESO/COMPLETADO'],
        ])
    
    doc.add_page_break()
    
    # =====================================================
    # 3. PREPARAR ARCHIVO DE ENTRADA
    # =====================================================
    doc.add_heading('3. PREPARAR ARCHIVO DE ENTRADA', 1)
    
    doc.add_heading('3.1 Formato del archivo', 2)
    agregar_codigo(doc, '''RUFE: 1630
NOMBRE: Abraham Clavie Belandia
CEDULA: 19425967
TELEFONO: 317803461
DIRECCION: Calle 7 # 6A-46
BARRIO: Panorama
CORREGIMIENTO: Panorama
PRIORIDAD: BAJA
FECHA_RUFE: 10/09/2026
OBSERVACIONES: Paredes en mampostería, fisuras mínimas
PERSONAS_HOGAR: Abraham Clavie Belandia (CC 19425967, M, 10/12/1960) | Onice Belandia Clavie (CC 51194974, F, 26/10/2005)
---''')
    
    doc.add_heading('3.2 Crear el archivo', 2)
    agregar_codigo(doc, '''nano ~/Documents/sgrd_final/rufes_para_verificar.txt
# Pegar el contenido y guardar con Ctrl+O, Enter, Ctrl+X''')
    
    doc.add_heading('3.3 Verificar el archivo', 2)
    agregar_codigo(doc, 'cat ~/Documents/sgrd_final/rufes_para_verificar.txt')
    
    doc.add_page_break()
    
    # =====================================================
    # 4. EJECUTAR AUDITORIA
    # =====================================================
    doc.add_heading('4. EJECUTAR AUDITORIA', 1)
    
    doc.add_heading('4.1 Comando con nombre automático', 2)
    agregar_codigo(doc, '''cd ~/Documents/sgrd_final
python3 auditoria_rufes_merge_v2.py rufes_para_verificar.txt LOTE_$(date +%Y%m%d_%H%M%S)''')
    
    doc.add_heading('4.2 Comando con nombre personalizado', 2)
    agregar_codigo(doc, 'python3 auditoria_rufes_merge_v2.py rufes_para_verificar.txt MERGE_1630')
    
    doc.add_heading('4.3 Estados posibles', 2)
    agregar_tabla(doc,
        ['Estado', 'Significado', 'Acción'],
        [
            ['VERIFICADO', 'BD coincide con RUFE', 'Sin cambios'],
            ['ACTUALIZAR', 'Hay cambios a aplicar', 'Revisar SQL y aplicar'],
            ['DISCREPANCIA', 'BD y RUFE difieren', 'Revisión manual'],
            ['NO_ENCONTRADO', 'RUFE no existe en BD', 'CREAR RUFE NUEVO'],
        ])
    
    doc.add_page_break()
    
    # =====================================================
    # 5. REVISAR RESULTADOS
    # =====================================================
    doc.add_heading('5. REVISAR RESULTADOS', 1)
    
    doc.add_heading('5.1 Ver el CSV generado', 2)
    agregar_parrafo(doc, 'El nombre del archivo depende del LOTE_ID que usaste.')
    agregar_codigo(doc, '''# Ver el archivo más reciente
ls -t ~/Documents/sgrd_final/auditoria_*.csv | head -1

# Ver el contenido
cat $(ls -t ~/Documents/sgrd_final/auditoria_*.csv | head -1) | column -t -s,''')
    
    doc.add_heading('5.2 Ver el SQL generado', 2)
    agregar_codigo(doc, '''# Ver el archivo más reciente
ls -t ~/Documents/sgrd_final/actualizaciones_*.sql | head -1

# Ver el contenido
cat $(ls -t ~/Documents/sgrd_final/actualizaciones_*.sql | head -1)''')
    
    doc.add_heading('5.3 Ver auditoría registrada', 2)
    agregar_codigo(doc, 'python3 ver_auditoria.py')
    
    doc.add_page_break()
    
    # =====================================================
    # 6. APLICAR CAMBIOS
    # =====================================================
    doc.add_heading('6. APLICAR CAMBIOS', 1)
    
    doc.add_heading('6.1 Revisar el SQL generado', 2)
    agregar_codigo(doc, '''# Ver el último SQL generado
cat $(ls -t ~/Documents/sgrd_final/actualizaciones_*.sql | head -1)''')
    
    agregar_nota(doc, 'Revisar antes de aplicar.', 'WARNING')
    
    doc.add_heading('6.2 Aplicar los cambios', 2)
    agregar_codigo(doc, '''# Aplicar el último SQL generado
python3 aplicar_cambios.py $(ls -t ~/Documents/sgrd_final/actualizaciones_*.sql | head -1)''')
    
    doc.add_page_break()
    
    # =====================================================
    # 7. CREAR RUFE NUEVO
    # =====================================================
    doc.add_heading('7. CREAR RUFE NUEVO', 1)
    
    agregar_nota(doc, 'Si el script reporta NO_ENCONTRADO, el RUFE no existe y hay que crearlo.', 'WARNING')
    
    doc.add_heading('7.1 Comando', 2)
    agregar_codigo(doc, 'python3 crear_rufe_nuevo.py rufes_para_verificar.txt')
    
    doc.add_page_break()
    
    # =====================================================
    # 8. COMANDOS RAPIDOS
    # =====================================================
    doc.add_heading('8. COMANDOS RAPIDOS', 1)
    
    doc.add_heading('8.1 Flujo completo', 2)
    agregar_codigo(doc, '''cd ~/Documents/sgrd_final

# 1. Verificar conexión
python3 test_conexion.py

# 2. Ejecutar auditoría (genera LOTE_ID automático)
LOTE="LOTE_$(date +%Y%m%d_%H%M%S)"
python3 auditoria_rufes_merge_v2.py rufes_para_verificar.txt $LOTE

# 3. Ver resultados
cat auditoria_${LOTE}.csv | column -t -s,
cat actualizaciones_${LOTE}.sql

# 4. Aplicar cambios (si están correctos)
python3 aplicar_cambios.py actualizaciones_${LOTE}.sql

# 5. Ver auditoría
python3 ver_auditoria.py''')
    
    doc.add_heading('8.2 Ver el último archivo generado', 2)
    agregar_codigo(doc, '''# Último CSV
ls -t ~/Documents/sgrd_final/auditoria_*.csv | head -1

# Último SQL
ls -t ~/Documents/sgrd_final/actualizaciones_*.sql | head -1''')
    
    doc.add_heading('8.3 Ver RUFEs no encontrados', 2)
    agregar_codigo(doc, 'python3 ver_no_encontrados.py')
    
    doc.add_page_break()
    
    # =====================================================
    # 9. RESUMEN DEL FLUJO
    # =====================================================
    doc.add_heading('9. RESUMEN DEL FLUJO', 1)
    
    agregar_tabla(doc,
        ['Paso', 'Acción', 'Comando'],
        [
            ['1', 'Verificar conexión', 'python3 test_conexion.py'],
            ['2', 'Crear archivo de entrada', 'nano rufes_para_verificar.txt'],
            ['3', 'Ejecutar auditoría', 'python3 auditoria_rufes_merge_v2.py ...'],
            ['4', 'Revisar SQL generado', 'cat $(ls -t actualizaciones_*.sql | head -1)'],
            ['5', 'Aplicar cambios', 'python3 aplicar_cambios.py ...'],
            ['6', 'Ver auditoría', 'python3 ver_auditoria.py'],
        ])
    
    doc.add_heading('9.1 Reglas del MERGE', 2)
    reglas = [
        'Prioriza rufe_personas sobre cualquier otra fuente',
        'Solo actualiza si el campo está VACÍO en reportes_comunitarios',
        'NO sobrescribe datos de rufe_personas',
        'Reporta discrepancias para revisión manual',
        'NUNCA modifica la BD sin generar SQL primero',
        'Los nombres de archivos generados CAMBIAN en cada ejecución',
    ]
    for regla in reglas:
        doc.add_paragraph(regla, style='List Bullet')
    
    doc.add_page_break()
    
    # =====================================================
    # 10. VARIABLES DINAMICAS
    # =====================================================
    doc.add_heading('10. VARIABLES DINAMICAS', 1)
    
    doc.add_heading('10.1 LOTE_ID', 2)
    agregar_parrafo(doc, 'El LOTE_ID es el identificador único de cada ejecución. Se usa en el nombre de los archivos generados.')
    
    agregar_tabla(doc,
        ['Tipo', 'Ejemplo', 'Uso'],
        [
            ['Automático', 'LOTE_20260927_143052', 'Recomendado para producción'],
            ['Personalizado', 'MERGE_1630', 'Útil para pruebas'],
            ['Por RUFE', 'RUFE_1629', 'Para un solo RUFE'],
            ['Por barrio', 'PIZARRO_001', 'Para lotes por sector'],
        ])
    
    doc.add_heading('10.2 Archivos generados', 2)
    agregar_parrafo(doc, 'Cada ejecución genera 2 archivos con el LOTE_ID en el nombre:')
    agregar_codigo(doc, '''auditoria_<LOTE_ID>.csv
actualizaciones_<LOTE_ID>.sql''')
    
    doc.add_heading('10.3 Comandos para manejar variables', 2)
    agregar_codigo(doc, '''# Crear variable
LOTE="LOTE_$(date +%Y%m%d_%H%M%S)"
echo $LOTE

# Usar variable
python3 auditoria_rufes_merge_v2.py rufes_para_verificar.txt $LOTE
cat auditoria_${LOTE}.csv
cat actualizaciones_${LOTE}.sql

# Ver el último archivo (sin usar variable)
ls -t auditoria_*.csv | head -1
ls -t actualizaciones_*.sql | head -1''')
    
    doc.add_heading('10.4 Limpiar archivos antiguos', 2)
    agregar_codigo(doc, '''# Ver todos los archivos generados
ls -la auditoria_*.csv
ls -la actualizaciones_*.sql

# Borrar los más antiguos (más de 7 días)
find ~/Documents/sgrd_final -name "auditoria_*.csv" -mtime +7 -delete
find ~/Documents/sgrd_final -name "actualizaciones_*.sql" -mtime +7 -delete''')
    
    # =====================================================
    # GUARDAR
    # =====================================================
    archivo_salida = os.path.expanduser('~/Documents/sgrd_final/MANUAL_PROCESAMIENTO_RUFES.docx')
    doc.save(archivo_salida)
    print(f"\n✅ Manual generado: {archivo_salida}")
    print(f"📄 Tamaño: {os.path.getsize(archivo_salida) / 1024:.1f} KB")
    print(f"📄 Secciones: 10")
    
    os.system(f'open "{archivo_salida}"')
    print("📖 Abriendo en Word...")

if __name__ == '__main__':
    main()
