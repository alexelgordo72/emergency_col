import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:sgrd_final/services/api_service.dart';
import 'package:sgrd_final/services/auth_service.dart';

class ValidacionScreen extends StatefulWidget {
  const ValidacionScreen({Key? key}) : super(key: key);

  @override
  State<ValidacionScreen> createState() => _ValidacionScreenState();
}

class _ValidacionScreenState extends State<ValidacionScreen>
    with SingleTickerProviderStateMixin {
  String _tipoBusqueda = 'RUFE';

  String get _usuarioActual {
    final user = AuthService.currentUser;
    if (user == null) return 'desconocido';
    return user['usuario'] ?? user['user'] ?? user['nombre'] ?? 'desconocido';
  }

  final _nombreCtrl = TextEditingController();
  final _telefonoCtrl = TextEditingController();
  final _cedulaCtrl = TextEditingController();
  final _barrioCtrl = TextEditingController();
  final _rufeCtrl = TextEditingController();
  final _fechaCtrl = TextEditingController();

  List<dynamic> _resultados = [];
  bool _buscando = false;
  bool _verificando = false;
  bool _cargandoDetalle = false;
  bool _guardando = false;

  Map<String, dynamic>? _reporteSeleccionado;
  Map<String, dynamic>? _detalleCompleto;

  // Modo edición por pestaña
  bool _editandoRufe = false;
  bool _editandoFormulario = false;
  bool _editandoPersonas = false;

  late TabController _tabController;

  // ============================================================
  // CONTROLADORES DE EDICIÓN - REPORTE
  // ============================================================
  final Map<String, TextEditingController> _reporteCtrl = {};
  final Map<String, TextEditingController> _datosExtraCtrl = {};

  // ============================================================
  // CONTROLADORES DE EDICIÓN - FORMULARIO
  // ============================================================
  final Map<String, TextEditingController> _formularioCtrl = {};

  // ============================================================
  // CONTROLADORES DE EDICIÓN - PERSONAS
  // ============================================================
  final Map<int, Map<String, TextEditingController>> _personasCtrl = {};

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
  }

  @override
  void dispose() {
    _nombreCtrl.dispose();
    _telefonoCtrl.dispose();
    _cedulaCtrl.dispose();
    _barrioCtrl.dispose();
    _rufeCtrl.dispose();
    _fechaCtrl.dispose();
    for (final c in _reporteCtrl.values) c.dispose();
    for (final c in _datosExtraCtrl.values) c.dispose();
    for (final c in _formularioCtrl.values) c.dispose();
    for (final m in _personasCtrl.values) {
      for (final c in m.values) c.dispose();
    }
    _tabController.dispose();
    super.dispose();
  }

  // ============================================================
  // BUSCAR
  // ============================================================
  Future<void> _buscar() async {
    setState(() {
      _buscando = true;
      _resultados = [];
      _reporteSeleccionado = null;
      _detalleCompleto = null;
    });

    try {
      final partes = <String>[];
      if (_nombreCtrl.text.trim().isNotEmpty) partes.add(_nombreCtrl.text.trim());
      if (_telefonoCtrl.text.trim().isNotEmpty) partes.add(_telefonoCtrl.text.trim());
      if (_cedulaCtrl.text.trim().isNotEmpty) partes.add(_cedulaCtrl.text.trim());
      if (_barrioCtrl.text.trim().isNotEmpty) partes.add(_barrioCtrl.text.trim());
      if (_rufeCtrl.text.trim().isNotEmpty) partes.add(_rufeCtrl.text.trim());

      Map<String, dynamic> respuesta = {'data': []};

      if (partes.isEmpty && _fechaCtrl.text.trim().isEmpty) {
        respuesta = await ApiService.buscarReportesAvanzado(buscar: '');
      } else {
        for (final parte in partes) {
          final res = await ApiService.buscarReportesAvanzado(buscar: parte);
          if ((res['data'] as List).isNotEmpty) {
            respuesta = res;
            break;
          }
        }
        if ((respuesta['data'] as List).isEmpty && _fechaCtrl.text.trim().isNotEmpty) {
          respuesta = await ApiService.buscarReportesAvanzado(
            buscarFecha: _fechaCtrl.text.trim(),
          );
        }
      }

      final datos = respuesta['data'] as List<dynamic>? ?? [];
      final tipoFiltro = _tipoBusqueda;
      final filtrados = datos.where((r) {
        final tipo = (r['tipo_tabla'] ?? '').toString().toUpperCase();
        return tipoFiltro == 'RUFE' ? tipo == 'RUFE' : tipo == 'SOLICITUD';
      }).toList();

      if (mounted) {
        setState(() {
          _resultados = filtrados;
          _buscando = false;
        });
      }

      if (filtrados.isEmpty && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('No se encontraron $_tipoBusqueda S'), backgroundColor: Colors.orange),
        );
      }
    } catch (e) {
      if (mounted) {
        setState(() => _buscando = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: Colors.red),
        );
      }
    }
  }

  // ============================================================
  // SELECCIONAR REPORTE
  // ============================================================
  Future<void> _seleccionarReporte(dynamic reporte) async {
    setState(() {
      _reporteSeleccionado = reporte;
      _detalleCompleto = null;
      _cargandoDetalle = true;
      _editandoRufe = false;
      _editandoFormulario = false;
      _editandoPersonas = false;
    });

    try {
      final id = reporte['id'];
      final detalle = await ApiService.obtenerDetalleCompleto(id);
      if (mounted) {
        setState(() {
          _detalleCompleto = detalle['data'];
          _cargandoDetalle = false;
        });
        _inicializarControladores();
      }
    } catch (e) {
      if (mounted) {
        setState(() => _cargandoDetalle = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error al cargar detalle: $e'), backgroundColor: Colors.red),
        );
      }
    }
  }

  // ============================================================
  // INICIALIZAR CONTROLADORES DE EDICIÓN
  // ============================================================
  void _inicializarControladores() {
    if (_detalleCompleto == null) return;

    // Limpiar controladores viejos
    for (final c in _reporteCtrl.values) c.dispose();
    for (final c in _datosExtraCtrl.values) c.dispose();
    for (final c in _formularioCtrl.values) c.dispose();
    for (final m in _personasCtrl.values) {
      for (final c in m.values) c.dispose();
    }
    _reporteCtrl.clear();
    _datosExtraCtrl.clear();
    _formularioCtrl.clear();
    _personasCtrl.clear();

    final reporte = _detalleCompleto!['reporte'] ?? {};

    // 1. Controladores del reporte
    for (final campo in ['titulo', 'descripcion_detallada', 'estado_actual',
                          'sector_barrio', 'direccion_referencia']) {
      _reporteCtrl[campo] = TextEditingController(
        text: (reporte[campo] ?? '').toString(),
      );
    }

    // 2. Controladores de datos_extra
    final datosExtra = reporte['datos_extra'] as Map<String, dynamic>? ?? {};
    for (final campo in ['rufe', 'evento', 'telefono', 'ciudadano', 'documento',
                          'municipio', 'tipo_bien', 'estado_bien', 'departamento',
                          'forma_tenencia', 'alojamiento_actual',
                          'observaciones', 'prioridad', 'genero', 'edad',
                          'parentesco', 'etnia', 'discapacidad', 'tipo_discapacidad',
                          'grupo_poblacional', 'es_victima',
                          'animales_rufe', 'cantidad_perros', 'cantidad_gatos',
                          'cantidad_aves']) {
      _datosExtraCtrl[campo] = TextEditingController(
        text: (datosExtra[campo] ?? '').toString(),
      );
    }

    // 3. Controladores del formulario
    final formulario = _detalleCompleto!['formulario'];
    if (formulario != null) {
      for (final campo in ['numero_formulario', 'corregimiento', 'prioridad',
                            'observaciones_evaluador', 'ingeniero_evaluador',
                            'observaciones_animales']) {
        _formularioCtrl[campo] = TextEditingController(
          text: (formulario[campo] ?? '').toString(),
        );
      }
    }

    // 4. Controladores de personas
    final personas = _detalleCompleto!['personas'] as List<dynamic>? ?? [];
    for (final p in personas) {
      final id = p['id'] as int;
      _personasCtrl[id] = {};
      for (final campo in ['nombre_completo', 'documento_identidad',
                            'fecha_nacimiento', 'telefono', 'parentesco', 'sexo',
                            'edad', 'etnia', 'grupo_poblacional',
                            'detalle_ayuda']) {
        _personasCtrl[id]![campo] = TextEditingController(
          text: (p[campo] ?? '').toString(),
        );
      }
    }
  }

  // ============================================================
  // GUARDAR CAMBIOS DE UNA PESTAÑA
  // ============================================================
  Future<void> _guardarRufe() async {
    if (_detalleCompleto == null) return;
    setState(() => _guardando = true);

    try {
      final reporteData = <String, dynamic>{};
      for (final entry in _reporteCtrl.entries) {
        final val = entry.value.text.trim();
        if (entry.key == 'latitud' || entry.key == 'longitud') {
          if (val.isEmpty || val == 'null') {
            reporteData[entry.key] = null;
          } else {
            reporteData[entry.key] = double.tryParse(val);
          }
        } else {
          reporteData[entry.key] = val;
        }
      }

      final datosExtra = <String, dynamic>{};
      for (final entry in _datosExtraCtrl.entries) {
        final val = entry.value.text.trim();
        if (val.isNotEmpty && val != 'null' && val != 'false' && val != 'true') {
          datosExtra[entry.key] = val;
        } else if (val == 'true' || val == 'false') {
          datosExtra[entry.key] = val == 'true';
        }
      }
      reporteData['datos_extra'] = datosExtra;

      final id = _reporteSeleccionado!['id'];
      await ApiService.actualizarDetalleCompleto(id, {'reporte': reporteData, 'usuario': _usuarioActual});

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Reporte guardado correctamente'), backgroundColor: Colors.green),
        );
        setState(() => _editandoRufe = false);
        await _seleccionarReporte(_reporteSeleccionado!);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error al guardar: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  Future<void> _guardarFormulario() async {
    if (_detalleCompleto == null) return;
    setState(() => _guardando = true);

    try {
      final formularioData = <String, dynamic>{};
      for (final entry in _formularioCtrl.entries) {
        formularioData[entry.key] = entry.value.text.trim();
      }
      formularioData['id'] = _detalleCompleto!['formulario']['id'];

      final id = _reporteSeleccionado!['id'];
      await ApiService.actualizarDetalleCompleto(id, {'formulario': formularioData, 'usuario': _usuarioActual});

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Formulario guardado correctamente'), backgroundColor: Colors.green),
        );
        setState(() => _editandoFormulario = false);
        await _seleccionarReporte(_reporteSeleccionado!);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error al guardar: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  Future<void> _guardarPersonas() async {
    if (_detalleCompleto == null) return;
    setState(() => _guardando = true);

    try {
      final personasData = <Map<String, dynamic>>[];
      for (final entry in _personasCtrl.entries) {
        final personaData = <String, dynamic>{'id': entry.key};
        for (final campo in entry.value.entries) {
          final key = campo.key;
          final val = campo.value.text.trim();
          
          // Convertir tipos correctamente
          if (key == 'edad') {
            if (val.isEmpty || val == 'null') {
              personaData[key] = null;
            } else {
              personaData[key] = int.tryParse(val);
            }
          } else if (key == 'es_jefe_hogar' || key == 'es_victima' || key == 'ahe_recibida') {
            personaData[key] = (val == 'true' || val == 'True');
          } else {
            personaData[key] = val;
          }
        }
        personasData.add(personaData);
      }

      final id = _reporteSeleccionado!['id'];
      await ApiService.actualizarDetalleCompleto(id, {'personas': personasData, 'usuario': _usuarioActual});

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Personas guardadas correctamente'), backgroundColor: Colors.green),
        );
        setState(() => _editandoPersonas = false);
        await _seleccionarReporte(_reporteSeleccionado!);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error al guardar: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  // ============================================================
  // VERIFICAR / DESVERIFICAR
  // ============================================================
  Future<void> _verificar() async {
    if (_reporteSeleccionado == null) return;
    setState(() => _verificando = true);
    try {
      final id = _reporteSeleccionado!['id'];
      await ApiService.verificarReporte(id, 'admin');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Reporte verificado por SGRD'), backgroundColor: Colors.blue),
        );
        await _seleccionarReporte(_reporteSeleccionado!);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _verificando = false);
    }
  }

  Future<void> _desverificar() async {
    if (_reporteSeleccionado == null) return;
    setState(() => _verificando = true);
    try {
      final id = _reporteSeleccionado!['id'];
      await ApiService.desverificarReporte(id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Verificacion removida'), backgroundColor: Colors.orange),
        );
        await _seleccionarReporte(_reporteSeleccionado!);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _verificando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Validacion SGRD'),
        backgroundColor: Colors.blue[800],
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.close),
            onPressed: () => Navigator.pop(context),
            tooltip: 'Cerrar',
          ),
        ],
      ),
      body: LayoutBuilder(
        builder: (context, constraints) {
          if (constraints.maxWidth > 900) {
            return Row(
              children: [
                Expanded(flex: 2, child: _buildPanelBusqueda()),
                const VerticalDivider(width: 1),
                Expanded(flex: 5, child: _buildPanelDetalle()),
              ],
            );
          }
          return SingleChildScrollView(
            child: Column(
              children: [
                SizedBox(height: 550, child: _buildPanelBusqueda()),
                const Divider(),
                _buildPanelDetalle(),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildPanelBusqueda() {
    return Material(
      color: Colors.grey[50],
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Tipo de Busqueda', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: RadioListTile<String>(
                    title: const Text('RUFE', style: TextStyle(fontSize: 13)),
                    value: 'RUFE',
                    groupValue: _tipoBusqueda,
                    onChanged: (v) => setState(() => _tipoBusqueda = v!),
                    dense: true,
                  ),
                ),
                Expanded(
                  child: RadioListTile<String>(
                    title: const Text('SOLICITUD', style: TextStyle(fontSize: 13)),
                    value: 'SOLICITUD',
                    groupValue: _tipoBusqueda,
                    onChanged: (v) => setState(() => _tipoBusqueda = v!),
                    dense: true,
                  ),
                ),
              ],
            ),
            const Divider(),
            const Text('Buscar por', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
            const SizedBox(height: 8),
            TextField(controller: _nombreCtrl, decoration: const InputDecoration(labelText: 'Nombre', prefixIcon: Icon(Icons.person), border: OutlineInputBorder(), isDense: true)),
            const SizedBox(height: 8),
            TextField(controller: _telefonoCtrl, decoration: const InputDecoration(labelText: 'Telefono / Celular', prefixIcon: Icon(Icons.phone), border: OutlineInputBorder(), isDense: true)),
            const SizedBox(height: 8),
            TextField(controller: _cedulaCtrl, decoration: const InputDecoration(labelText: 'Cedula', prefixIcon: Icon(Icons.badge), border: OutlineInputBorder(), isDense: true)),
            const SizedBox(height: 8),
            TextField(controller: _barrioCtrl, decoration: const InputDecoration(labelText: 'Barrio', prefixIcon: Icon(Icons.location_on), border: OutlineInputBorder(), isDense: true)),
            const SizedBox(height: 8),
            TextField(controller: _rufeCtrl, decoration: const InputDecoration(labelText: 'Numero de RUFE', prefixIcon: Icon(Icons.numbers), border: OutlineInputBorder(), isDense: true)),
            const SizedBox(height: 8),
            TextField(controller: _fechaCtrl, decoration: const InputDecoration(labelText: 'Fecha (ej: 2026-09)', prefixIcon: Icon(Icons.calendar_today), border: OutlineInputBorder(), isDense: true)),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: _buscando ? null : _buscar,
                icon: _buscando ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.search),
                label: Text(_buscando ? 'Buscando...' : 'BUSCAR'),
                style: ElevatedButton.styleFrom(backgroundColor: Colors.blue[700], foregroundColor: Colors.white, padding: const EdgeInsets.symmetric(vertical: 12)),
              ),
            ),
            const SizedBox(height: 16),
            const Divider(),
            Text('Resultados (${_resultados.length})', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
            const SizedBox(height: 8),
            if (_resultados.isEmpty)
              const Padding(padding: EdgeInsets.all(16), child: Text('No hay resultados. Llena un filtro y presiona BUSCAR.', style: TextStyle(color: Colors.grey, fontSize: 12)))
            else
              ListView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: _resultados.length,
                itemBuilder: (context, index) {
                  final r = _resultados[index];
                  final isSelected = _reporteSeleccionado != null && _reporteSeleccionado!['id'] == r['id'];
                  return Card(
                    margin: const EdgeInsets.symmetric(vertical: 4),
                    color: isSelected ? Colors.blue[100] : null,
                    child: ListTile(
                      dense: true,
                      tileColor: Colors.transparent,
                      leading: CircleAvatar(radius: 16, backgroundColor: Colors.grey[400], child: const Icon(Icons.description, size: 16, color: Colors.white)),
                      title: Text(r['titulo'] ?? 'Sin titulo', style: const TextStyle(fontSize: 12), maxLines: 1, overflow: TextOverflow.ellipsis),
                      subtitle: Text('${r['ciudadano'] ?? 'Anonimo'} - ${r['sector_barrio'] ?? 'Sin barrio'}', style: const TextStyle(fontSize: 10)),
                      onTap: () => _seleccionarReporte(r),
                    ),
                  );
                },
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildPanelDetalle() {
    if (_reporteSeleccionado == null) {
      return Container(
        color: Colors.grey[100],
        child: const Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.touch_app, size: 64, color: Colors.grey),
              SizedBox(height: 16),
              Text('Selecciona un reporte de la lista', style: TextStyle(color: Colors.grey, fontSize: 16)),
            ],
          ),
        ),
      );
    }

    if (_cargandoDetalle) {
      return const Center(child: CircularProgressIndicator());
    }

    final reporte = _detalleCompleto?['reporte'] ?? {};
    final verificado = reporte['verificado_sgrd'] == true;

    return Column(
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          color: verificado ? Colors.blue[700] : Colors.grey[300],
          child: Row(
            children: [
              Icon(verificado ? Icons.verified : Icons.pending, color: Colors.white, size: 28),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(verificado ? 'VERIFICADO POR SGRD' : 'PENDIENTE DE VERIFICACION', style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 15)),
                    if (verificado)
                      Text('Fecha: ${reporte['verificado_sgrd_fecha'] ?? 'N/A'}', style: const TextStyle(color: Colors.white70, fontSize: 11)),
                  ],
                ),
              ),
            ],
          ),
        ),
        Container(
          color: Colors.grey[100],
          child: TabBar(
            controller: _tabController,
            labelColor: Colors.blue[800],
            unselectedLabelColor: Colors.grey[700],
            indicatorColor: Colors.blue[800],
            tabs: const [
              Tab(icon: Icon(Icons.description, size: 18), text: 'RUFE'),
              Tab(icon: Icon(Icons.assignment, size: 18), text: 'Formulario'),
              Tab(icon: Icon(Icons.people, size: 18), text: 'Personas'),
            ],
          ),
        ),
        Expanded(
          child: TabBarView(
            controller: _tabController,
            children: [
              _buildTabRufe(reporte),
              _buildTabFormulario(_detalleCompleto?['formulario']),
              _buildTabPersonas(_detalleCompleto?['personas'] ?? []),
            ],
          ),
        ),
        Container(
          padding: const EdgeInsets.all(12),
          child: SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              onPressed: _verificando ? null : (verificado ? _desverificar : _verificar),
              icon: _verificando
                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : Icon(verificado ? Icons.cancel : Icons.verified),
              label: Text(_verificando ? 'Procesando...' : (verificado ? 'QUITAR VERIFICACION SGRD' : 'VERIFICAR SGRD (MARCAR AZUL)')),
              style: ElevatedButton.styleFrom(
                backgroundColor: verificado ? Colors.orange[700] : Colors.blue[700],
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 16),
              ),
            ),
          ),
        ),
      ],
    );
  }

  // ============================================================
  // TAB 1: RUFE (con edición)
  // ============================================================
  Widget _buildTabRufe(Map<String, dynamic> reporte) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Botones de acción
          Row(
            children: [
              const Spacer(),
              if (_editandoRufe) ...[
                OutlinedButton.icon(
                  onPressed: _guardando ? null : () {
                    setState(() => _editandoRufe = false);
                    _inicializarControladores();
                  },
                  icon: const Icon(Icons.cancel, size: 16),
                  label: const Text('Cancelar'),
                ),
                const SizedBox(width: 8),
                ElevatedButton.icon(
                  onPressed: _guardando ? null : _guardarRufe,
                  icon: _guardando
                      ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : const Icon(Icons.save, size: 16),
                  label: Text(_guardando ? 'Guardando...' : 'Guardar'),
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.green[700], foregroundColor: Colors.white),
                ),
              ] else
                ElevatedButton.icon(
                  onPressed: () => setState(() => _editandoRufe = true),
                  icon: const Icon(Icons.edit, size: 16),
                  label: const Text('Editar'),
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.blue[700], foregroundColor: Colors.white),
                ),
            ],
          ),
          const SizedBox(height: 12),

          // Sección: Info del Reporte
          _buildSeccionHeader('INFORMACION DEL REPORTE', Icons.description, Colors.blue[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('ID', reporte['id'], null, false),
          _buildCampoEditable('Titulo', reporte['titulo'], _reporteCtrl['titulo'], _editandoRufe),
          _buildCampoEditable('Estado', reporte['estado_actual'], _reporteCtrl['estado_actual'], _editandoRufe),
          _buildCampoEditable('Barrio', reporte['sector_barrio'], _reporteCtrl['sector_barrio'], _editandoRufe),
          _buildCampoEditable('Direccion', reporte['direccion_referencia'], _reporteCtrl['direccion_referencia'], _editandoRufe),
          _buildCampoEditable('Fecha Creacion', reporte['fecha_creacion'], null, false),
          _buildCampoEditable('Ultima Actualizacion', reporte['ultima_actualizacion'], null, false),
          _buildCampoEditable('Descripcion', reporte['descripcion_detallada'], _reporteCtrl['descripcion_detallada'], _editandoRufe),

          const SizedBox(height: 16),
          // Sección: Datos del Ciudadano
          _buildSeccionHeader('DATOS DEL CIUDADANO', Icons.person, Colors.green[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('Ciudadano', reporte['datos_extra']?['ciudadano'], _datosExtraCtrl['ciudadano'], _editandoRufe),
          _buildCampoEditable('Cedula', reporte['datos_extra']?['documento'], _datosExtraCtrl['documento'], _editandoRufe),
          _buildCampoEditable('Telefono', reporte['datos_extra']?['telefono'], _datosExtraCtrl['telefono'], _editandoRufe),
          _buildCampoEditable('Genero', reporte['datos_extra']?['genero'], _datosExtraCtrl['genero'], _editandoRufe),
          _buildCampoEditable('Edad', reporte['datos_extra']?['edad'], _datosExtraCtrl['edad'], _editandoRufe),
          _buildCampoEditable('Etnia', reporte['datos_extra']?['etnia'], _datosExtraCtrl['etnia'], _editandoRufe),
          _buildCampoEditable('Discapacidad', reporte['datos_extra']?['discapacidad'], _datosExtraCtrl['discapacidad'], _editandoRufe),
          _buildCampoEditable('Es Victima', reporte['datos_extra']?['es_victima'], _datosExtraCtrl['es_victima'], _editandoRufe),

          const SizedBox(height: 16),
          // Sección: Datos del Evento
          _buildSeccionHeader('DATOS DEL EVENTO', Icons.warning, Colors.red[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('Evento', reporte['datos_extra']?['evento'], _datosExtraCtrl['evento'], _editandoRufe),
          _buildCampoEditable('Tipo Bien', reporte['datos_extra']?['tipo_bien'], _datosExtraCtrl['tipo_bien'], _editandoRufe),
          _buildCampoEditable('Estado Bien', reporte['datos_extra']?['estado_bien'], _datosExtraCtrl['estado_bien'], _editandoRufe),

          const SizedBox(height: 16),
          // Sección: Animales
          _buildSeccionHeader('ANIMALES', Icons.pets, Colors.orange[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('Animales', reporte['datos_extra']?['animales_rufe'], _datosExtraCtrl['animales_rufe'], _editandoRufe),
          _buildCampoEditable('Perros', reporte['datos_extra']?['cantidad_perros'], _datosExtraCtrl['cantidad_perros'], _editandoRufe),
          _buildCampoEditable('Gatos', reporte['datos_extra']?['cantidad_gatos'], _datosExtraCtrl['cantidad_gatos'], _editandoRufe),
          _buildCampoEditable('Aves', reporte['datos_extra']?['cantidad_aves'], _datosExtraCtrl['cantidad_aves'], _editandoRufe),

          const SizedBox(height: 16),
          // Sección: Vivienda
          _buildSeccionHeader('VIVIENDA', Icons.home, Colors.purple[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('Forma Tenencia', reporte['datos_extra']?['forma_tenencia'], _datosExtraCtrl['forma_tenencia'], _editandoRufe),
          _buildCampoEditable('Alojamiento Actual', reporte['datos_extra']?['alojamiento_actual'], _datosExtraCtrl['alojamiento_actual'], _editandoRufe),
          _buildCampoEditable('Municipio', reporte['datos_extra']?['municipio'], _datosExtraCtrl['municipio'], _editandoRufe),
          _buildCampoEditable('Departamento', reporte['datos_extra']?['departamento'], _datosExtraCtrl['departamento'], _editandoRufe),

          const SizedBox(height: 16),
          // Sección: JSON Completo
          _buildSeccionHeader('JSON COMPLETO', Icons.code, Colors.grey[700]!),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.grey[100],
              borderRadius: BorderRadius.circular(4),
              border: Border.all(color: Colors.grey[300]!),
            ),
            child: SelectableText(
              const JsonEncoder.withIndent('  ').convert(reporte['datos_extra'] ?? {}),
              style: const TextStyle(fontSize: 11, fontFamily: 'monospace'),
            ),
          ),
        ],
      ),
    );
  }

  // ============================================================
  // TAB 2: FORMULARIO (con edición)
  // ============================================================
  Widget _buildTabFormulario(Map<String, dynamic>? formulario) {
    if (formulario == null) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(32),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.assignment_outlined, size: 64, color: Colors.grey),
              SizedBox(height: 16),
              Text('Este reporte no tiene formulario asociado', style: TextStyle(color: Colors.grey, fontSize: 14)),
            ],
          ),
        ),
      );
    }

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Spacer(),
              if (_editandoFormulario) ...[
                OutlinedButton.icon(
                  onPressed: _guardando ? null : () {
                    setState(() => _editandoFormulario = false);
                    _inicializarControladores();
                  },
                  icon: const Icon(Icons.cancel, size: 16),
                  label: const Text('Cancelar'),
                ),
                const SizedBox(width: 8),
                ElevatedButton.icon(
                  onPressed: _guardando ? null : _guardarFormulario,
                  icon: _guardando
                      ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : const Icon(Icons.save, size: 16),
                  label: Text(_guardando ? 'Guardando...' : 'Guardar'),
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.green[700], foregroundColor: Colors.white),
                ),
              ] else
                ElevatedButton.icon(
                  onPressed: () => setState(() => _editandoFormulario = true),
                  icon: const Icon(Icons.edit, size: 16),
                  label: const Text('Editar'),
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.blue[700], foregroundColor: Colors.white),
                ),
            ],
          ),
          const SizedBox(height: 12),
          _buildSeccionHeader('INFORMACION DEL FORMULARIO', Icons.assignment, Colors.green[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('ID Formulario', formulario['id'], null, false),
          _buildCampoEditable('Numero Formulario', formulario['numero_formulario'], _formularioCtrl['numero_formulario'], _editandoFormulario),
          _buildCampoEditable('Prioridad', formulario['prioridad'], _formularioCtrl['prioridad'], _editandoFormulario),
          _buildCampoEditable('Corregimiento', formulario['corregimiento'], _formularioCtrl['corregimiento'], _editandoFormulario),
          _buildCampoEditable('Ingeniero Evaluador', formulario['ingeniero_evaluador'], _formularioCtrl['ingeniero_evaluador'], _editandoFormulario),

          const SizedBox(height: 16),
          _buildSeccionHeader('EVALUACION', Icons.rate_review, Colors.orange[700]!),
          const SizedBox(height: 8),
          _buildCampoEditable('Observaciones Evaluador', formulario['observaciones_evaluador'], _formularioCtrl['observaciones_evaluador'], _editandoFormulario),
          _buildCampoEditable('Observaciones Animales', formulario['observaciones_animales'], _formularioCtrl['observaciones_animales'], _editandoFormulario),
        ],
      ),
    );
  }

  // ============================================================
  // TAB 3: PERSONAS (con edición)
  // ============================================================
  Widget _buildTabPersonas(List<dynamic> personas) {
    if (personas.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(32),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.people_outline, size: 64, color: Colors.grey),
              SizedBox(height: 16),
              Text('Este reporte no tiene personas asociadas', style: TextStyle(color: Colors.grey, fontSize: 14)),
            ],
          ),
        ),
      );
    }

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Spacer(),
              if (_editandoPersonas) ...[
                OutlinedButton.icon(
                  onPressed: _guardando ? null : () {
                    setState(() => _editandoPersonas = false);
                    _inicializarControladores();
                  },
                  icon: const Icon(Icons.cancel, size: 16),
                  label: const Text('Cancelar'),
                ),
                const SizedBox(width: 8),
                ElevatedButton.icon(
                  onPressed: _guardando ? null : _guardarPersonas,
                  icon: _guardando
                      ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : const Icon(Icons.save, size: 16),
                  label: Text(_guardando ? 'Guardando...' : 'Guardar'),
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.green[700], foregroundColor: Colors.white),
                ),
              ] else
                ElevatedButton.icon(
                  onPressed: () => setState(() => _editandoPersonas = true),
                  icon: const Icon(Icons.edit, size: 16),
                  label: const Text('Editar'),
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.blue[700], foregroundColor: Colors.white),
                ),
            ],
          ),
          const SizedBox(height: 12),
          _buildSeccionHeader('PERSONAS DEL HOGAR (${personas.length})', Icons.people, Colors.purple[700]!),
          const SizedBox(height: 8),
          ...personas.map((p) => _buildPersonaCardEditable(p)).toList(),
        ],
      ),
    );
  }

  Widget _buildPersonaCardEditable(dynamic p) {
    final esJefe = p['es_jefe_hogar'] == true;
    final id = p['id'] as int;
    final ctrl = _personasCtrl[id] ?? {};

    return Card(
      margin: const EdgeInsets.symmetric(vertical: 6),
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(8),
        side: BorderSide(color: esJefe ? Colors.amber[700]! : Colors.grey[300]!, width: 2),
      ),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(esJefe ? Icons.star : Icons.person, size: 20, color: esJefe ? Colors.amber[800] : Colors.grey[600]),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(p['nombre_completo'] ?? 'Sin nombre', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                ),
                if (esJefe)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(color: Colors.amber[700], borderRadius: BorderRadius.circular(4)),
                    child: const Text('JEFE', style: TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold)),
                  ),
              ],
            ),
            const Divider(),
            _buildCampoEditable('Documento', p['documento_identidad'], ctrl['documento_identidad'], _editandoPersonas),
            _buildCampoEditable('Fecha Nacimiento', p['fecha_nacimiento'], ctrl['fecha_nacimiento'], _editandoPersonas),
            _buildCampoEditable('Telefono', p['telefono'], ctrl['telefono'], _editandoPersonas),
            _buildCampoEditable('Parentesco', p['parentesco'], ctrl['parentesco'], _editandoPersonas),
            _buildCampoEditable('Sexo', p['sexo'], ctrl['sexo'], _editandoPersonas),
            _buildCampoEditable('Edad', p['edad'], ctrl['edad'], _editandoPersonas),
            _buildCampoEditable('Etnia', p['etnia'], ctrl['etnia'], _editandoPersonas),
            _buildCampoEditable('Grupo Poblacional', p['grupo_poblacional'], ctrl['grupo_poblacional'], _editandoPersonas),
            _buildCampoEditable('AHE Recibida', p['ahe_recibida'], null, false),
            _buildCampoEditable('Detalle Ayuda', p['detalle_ayuda'], ctrl['detalle_ayuda'], _editandoPersonas),
          ],
        ),
      ),
    );
  }

  // ============================================================
  // WIDGETS AUXILIARES
  // ============================================================
  Widget _buildSeccionHeader(String titulo, IconData icono, Color color) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(6)),
      child: Row(
        children: [
          Icon(icono, color: Colors.white, size: 18),
          const SizedBox(width: 8),
          Text(titulo, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 13)),
        ],
      ),
    );
  }

  Widget _buildCampoEditable(String label, dynamic valor, TextEditingController? ctrl, bool editable) {
    if (editable && ctrl != null) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: TextField(
          controller: ctrl,
          decoration: InputDecoration(
            labelText: label,
            border: const OutlineInputBorder(),
            isDense: true,
            contentPadding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
          ),
          style: const TextStyle(fontSize: 12),
        ),
      );
    }

    final mostrar = valor != null && valor.toString().trim().isNotEmpty && valor.toString() != 'null';
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 150, child: Text('$label:', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12, color: Colors.black87))),
          Expanded(child: Text(mostrar ? valor.toString() : '—', style: TextStyle(fontSize: 12, color: mostrar ? Colors.black87 : Colors.grey[500]))),
        ],
      ),
    );
  }
}
