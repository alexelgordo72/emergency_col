# SIGRY — SGRD Yumbo (Frontend Flutter Web + Módulo AHE)

Sistema de Gestión del Riesgo de Desastres (SGRD Yumbo) con frontend web en Flutter, integracion con Asistencia Humanitaria de Emergencia (A.H.E. - Formato UNGRD FR-1703-SMD-12) y despliegue con Nginx en GCP (sgrd-yumbo-v2).

## Novedades del Release (v1.1.0-ahe)

- Boton AHE (Icons.volunteer_activism) en el AppBar de lib/screens/principal.dart.
- Apertura de /ahe.html en pestana nueva (_blank) y retorno controlado con volverASigry() sin pasar por LoginScreen.
- Esquema visual en rojos institucionales y superficies claras alineado con SIGRY.
- Compilacion en servidor con Flutter SDK en /home/alexelgordo/flutter hacia /var/www/sgrd_final/ conservando /var/www/sgrd_final/ahe.html.

## Estructura del Proyecto

- lib/screens/principal.dart: Dashboard principal y acceso AHE en barra superior.
- lib/screens/login_screen.dart y lib/main.dart: Inicio y estructura de la aplicacion Flutter.
- web/, scripts/, manual/: Recursos web, utilidades y documentacion de estructura.
