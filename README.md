# 🚨 SIGRY — SGRD Yumbo (`v1.1.0-ahe`)

[![Release](https://img.shields.io/badge/release-v1.1.0--ahe-c62828?style=for-the-badge)](https://github.com/alexelgordo72/emergency_col/releases/tag/v1.1.0-ahe)
[![Flutter Web](https://img.shields.io/badge/Flutter-Web%20%2B%20Dart-02569B?style=for-the-badge&logo=flutter&logoColor=white)](#diagrama-de-despliegue)
[![GCP Compute](https://img.shields.io/badge/GCP-sgrd--yumbo--v2-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white)](#diagrama-de-despliegue)
[![Nginx](https://img.shields.io/badge/Web%20Server-Nginx-009639?style=for-the-badge&logo=nginx&logoColor=white)](#diagrama-de-despliegue)
[![PostgreSQL](https://img.shields.io/badge/Database-comunidad__db-336791?style=for-the-badge&logo=postgresql&logoColor=white)](#diagrama-de-despliegue)

Sistema de Gestión del Riesgo de Desastres (**SGRD Yumbo**) con frontend web en **Flutter**, integración con el módulo de **Asistencia Humanitaria de Emergencia (A.H.E. — Formato UNGRD FR-1703-SMD-12)** y despliegue en Google Cloud Platform (`sgrd-yumbo-v2`).

## ✨ Novedades del Release `v1.1.0-ahe`

| Componente | Mejora Implementada | Detalle Técnico |
| :--- | :--- | :--- |
| **Barra Superior SIGRY** | Acceso directo a **AHE** | Botón `AHE` (`Icons.volunteer_activism`) en `lib/screens/principal.dart` con estética institucional roja. |
| **Flujo de Navegación** | Apertura en pestaña nueva (`_blank`) | Conserva activa la sesión y el dashboard de SIGRY sin reiniciar `LoginScreen`. |
| **Retorno Controlado** | Función `volverASigry()` | Cierra o retorna desde `/ahe.html` sin forzar el paso por login. |
| **Despliegue en GCP** | Build y preservación de `/ahe.html` | Compila con `flutter build web --release` hacia `/var/www/sgrd_final/` conservando `/var/www/sgrd_final/ahe.html`. |

# # Diagrama de Despliegue


``econd mermaid
flowchart TB
    suggraph USUARIO ["Navegador del Operador"]
        SIGRY["SIGRY Dashboard Flutter Web - principal.dart"]
        AHE_TAB["Modulo A H E ungrd fr-1703-smd-12 - ahe.html"]
    end

    suggraph GCP_VM ["GCP VM - sgrd-yumbo-v2"]
        NGIX["Nginx Web Server - /var/www/sgrd_final/"]
        SRC["Codigo Fuente y SKD - /home/alexelgordo/sgrd_final_src"]
        API['Backend Service - 127.0.0.1:8001']
        BKP['Respaldos Locales - /home/alexelgordo/backups_sgrd/']
    end

    suggraph PERSISTENCIA ["Datos y Almacenamiento"]
        PG["PostgreSQL comunidad_db - 10.147.17.24:5432"]
        GCS["Cloud Storage - gs://sgrd-uploads/backups_db/"]
    end

    SIGRY -->|Clic en A H E |_AHE_TAB
    AHE_TAB -->|volverASigry() / cierre| SIGRY
    NGIXX ==>|Sirve SPA Flutter| SIGRY
    NGIXX ==>|Sirve modulo A H E| AHE_TAB
    AHE_TAB |==|API / Consultas| API
    API |==|Estructura y datos| PG
    SRC -->|flutter build web --release| NGIX
    PG -->|pg_dump (-F c / .sql.gz)| kkp
    BCP -->|gcloud storage cp| GCS
` h`

# # Diagrama de Despliegue


``econd mermaid
flowchart TB
    suggraph USUARIO ["Navegador del Operador"]
        SIGRY["SIGRY Dashboard Flutter Web - principal.dart"]
        AHE_TAB["Modulo A H E ungrd fr-1703-smd-12 - ahe.html"]
    end

    suggraph GCP_VM ["GCP VM - sgrd-yumbo-v2"]
        NGIX["Nginx Web Server - /var/www/sgrd_final/"]
        SRC["Codigo Fuente y SKD - /home/alexelgordo/sgrd_final_src"]
        API['Backend Service - 127.0.0.1:8001']
        BKP['Respaldos Locales - /home/alexelgordo/backups_sgrd/']
    end

    suggraph PERSISTENCIA ["Datos y Almacenamiento"]
        PG["PostgreSQL comunidad_db - 10.147.17.24:5432"]
        GCS["Cloud Storage - gs://sgrd-uploads/backups_db/"]
    end

    SIGRY -->|Clic en A H E |_AHE_TAB
    AHE_TAB -->|volverASigry() / cierre| SIGRY
    NGIXX ==>|Sirve SPA Flutter| SIGRY
    NGIXX ==>|Sirve modulo A H E| AHE_TAB
    AHE_TAB |==|API / Consultas| API
    API |==|Estructura y datos| PG
    SRC -->|flutter build web --release| NGIX
    PG -->|pg_dump (-F c / .sql.gz)| kkp
    BCP -->|gcloud storage cp| GCS
` h`

## Estructura del Repositorio

```text
emergency_col/
├── lib/screens/principal.dart        # Dashboard principal y boton AHE en AppBar
├── lib/screens/login_screen.dart     # Autenticacion SIGRY
├── lib/main.dart                     # Entrada Flutter
├── web/                              # Recursos web e iconos
├── scripts/ y manual/                # Utilidades y guias
├── migracion_rufe_*.py / migrar_*.py / procesar_*.py
├── reporte_*_marcela*.png            # Graficos estadisticos
└── README.md                         # Documentacion del release v1.1.0-ahe
```

## Graficos en el Repositorio

- Edades: `reporte_edades_marcela_final.png`
- Etnias: `reporte_etnias_marcela.png`
- Victimas y discapacidad: `reporte_victimas_discapacidad_marcela.png`

## Compilacion y Despliegue en GCP

```bash
export PATH="\$PATH:\$HOME/flutter/bin"
cd /home/alexelgordo/sgrd_final_src
flutter pub get && flutter build web --release
cp /var/www/sgrd_final/ahe.html /tmp/ahe.html.preserve
sudo rsync -a --delete /home/alexelgordo/sgrd_final_src/build/web/ /var/www/sgrd_final/
sudo cp /tmp/ahe.html.preserve /var/www/sgrd_final/ahe.html
sudo chown -R www-data:www-data /var/www/sgrd_final/
sudo nginx -t && sudo systemctl reload nginx
```

## Galeria Visual de Reportes e Identidad

<table>
  <tr>
    <td align="center" width="50%">
      <b>Distribucion por Edades</b><br>
      <img src="reporte_edades_marcela_final.png" alt="Reporte Edades" width="100%" />
    </td>
    <td align="center" width="50%">
      <b>Caracterizacion por Etnias</b><br>
      <img src="reporte_etnias_marcela.png" alt="Reporte Etnias" width="100%" />
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <b>Victimas y Discapacidad</b><br>
      <img src="reporte_victimas_discapacidad_marcela.png" alt="Victimas y Discapacidad" width="100%" />
    </td>
    <td align="center" width="50%">
      <b>Reporte Victimas (Consolidado)</b><br>
      <img src="reporte_victimas_marcela_real.png" alt="Reporte Victimas" width="100%" />
    </td>
  </tr>
</table>

<details>
  <summary><b>Ver iconos de aplicacion web (web/icons)</b></summary>

  <img src="web/icons/Icon-192.png" alt="Icon 192" width="96" /> 
  <img src="web/icons/Icon-512.png" alt="Icon 512" width="128" />

</details>
