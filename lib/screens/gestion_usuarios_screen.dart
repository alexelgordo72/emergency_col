import 'package:flutter/material.dart';
import 'package:sgrd_final/services/api_service.dart';

class GestionUsuariosScreen extends StatefulWidget {
  const GestionUsuariosScreen({Key? key}) : super(key: key);

  @override
  State<GestionUsuariosScreen> createState() => _GestionUsuariosScreenState();
}

class _GestionUsuariosScreenState extends State<GestionUsuariosScreen> {
  List<dynamic> _usuarios = [];
  bool _cargando = true;

  @override
  void initState() {
    super.initState();
    _cargarUsuarios();
  }

  Future<void> _cargarUsuarios() async {
    setState(() => _cargando = true);
    final usuarios = await ApiService.listarUsuarios();
    if (mounted) {
      setState(() {
        _usuarios = usuarios;
        _cargando = false;
      });
    }
  }

  Future<void> _abrirFormulario({Map<String, dynamic>? usuario}) async {
    final resultado = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (context) => _FormularioUsuario(usuario: usuario),
    );
    if (resultado == true) {
      _cargarUsuarios();
    }
  }

  Future<void> _eliminarUsuario(dynamic usuario) async {
    final confirmar = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Eliminar Usuario'),
        content: Text('¿Estás seguro de eliminar al usuario "${usuario['usuario']}"?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Eliminar', style: TextStyle(color: Colors.red)),
          ),
        ],
      ),
    );

    if (confirmar == true) {
      try {
        await ApiService.eliminarUsuario(usuario['id']);
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Usuario eliminado'), backgroundColor: Colors.green),
          );
          _cargarUsuarios();
        }
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Error: $e'), backgroundColor: Colors.red),
          );
        }
      }
    }
  }

  Color _colorRol(String rol) {
    switch (rol) {
      case 'administrador':
        return Colors.red[700]!;
      case 'validador':
        return Colors.blue[700]!;
      case 'supervisor':
        return Colors.orange[700]!;
      default:
        return Colors.grey[700]!;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Gestion de Usuarios'),
        backgroundColor: Colors.blue[800],
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.add),
            onPressed: () => _abrirFormulario(),
            tooltip: 'Crear Usuario',
          ),
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _cargarUsuarios,
            tooltip: 'Recargar',
          ),
        ],
      ),
      body: _cargando
          ? const Center(child: CircularProgressIndicator())
          : _usuarios.isEmpty
              ? const Center(child: Text('No hay usuarios'))
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: _usuarios.length,
                  itemBuilder: (context, index) {
                    final u = _usuarios[index];
                    final activo = u['activo'] == true;
                    return Card(
                      margin: const EdgeInsets.symmetric(vertical: 6),
                      child: ListTile(
                        leading: CircleAvatar(
                          backgroundColor: _colorRol(u['rol'] ?? 'consulta'),
                          child: Text(
                            (u['usuario'] ?? '?')[0].toUpperCase(),
                            style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                          ),
                        ),
                        title: Text(
                          u['usuario'] ?? 'Sin usuario',
                          style: const TextStyle(fontWeight: FontWeight.bold),
                        ),
                        subtitle: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('Nombre: ${u['nombre'] ?? 'N/A'}'),
                            Text('Rol: ${u['rol'] ?? 'consulta'}'),
                            Text('Email: ${u['email'] ?? 'N/A'}'),
                            Text('Estado: ${activo ? "Activo" : "Inactivo"}'),
                          ],
                        ),
                        trailing: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            IconButton(
                              icon: const Icon(Icons.edit, color: Colors.blue),
                              onPressed: () => _abrirFormulario(usuario: u),
                              tooltip: 'Editar',
                            ),
                            if (u['usuario'] != 'admin')
                              IconButton(
                                icon: const Icon(Icons.delete, color: Colors.red),
                                onPressed: () => _eliminarUsuario(u),
                                tooltip: 'Eliminar',
                              ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
    );
  }
}

// ============================================================
// FORMULARIO DE USUARIO
// ============================================================
class _FormularioUsuario extends StatefulWidget {
  final Map<String, dynamic>? usuario;

  const _FormularioUsuario({this.usuario});

  @override
  State<_FormularioUsuario> createState() => _FormularioUsuarioState();
}

class _FormularioUsuarioState extends State<_FormularioUsuario> {
  final _formKey = GlobalKey<FormState>();
  final _usuarioCtrl = TextEditingController();
  final _contrasenaCtrl = TextEditingController();
  final _nombreCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  String _rolSeleccionado = 'consulta';
  bool _activo = true;
  bool _guardando = false;
  bool _esEdicion = false;

  final List<String> _roles = ['administrador', 'validador', 'supervisor', 'consulta'];

  @override
  void initState() {
    super.initState();
    if (widget.usuario != null) {
      _esEdicion = true;
      _usuarioCtrl.text = widget.usuario!['usuario'] ?? '';
      _nombreCtrl.text = widget.usuario!['nombre'] ?? '';
      _emailCtrl.text = widget.usuario!['email'] ?? '';
      _rolSeleccionado = widget.usuario!['rol'] ?? 'consulta';
      _activo = widget.usuario!['activo'] == true;
    }
  }

  @override
  void dispose() {
    _usuarioCtrl.dispose();
    _contrasenaCtrl.dispose();
    _nombreCtrl.dispose();
    _emailCtrl.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _guardando = true);

    try {
      final data = <String, dynamic>{
        'usuario': _usuarioCtrl.text.trim(),
        'rol': _rolSeleccionado,
        'nombre': _nombreCtrl.text.trim(),
        'email': _emailCtrl.text.trim(),
        'activo': _activo,
      };

      if (_contrasenaCtrl.text.trim().isNotEmpty) {
        data['contrasena'] = _contrasenaCtrl.text.trim();
      }

      if (_esEdicion) {
        await ApiService.actualizarUsuario(widget.usuario!['id'], data);
      } else {
        await ApiService.crearUsuario(data);
      }

      if (mounted) {
        Navigator.pop(context, true);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(_esEdicion ? 'Usuario actualizado' : 'Usuario creado'),
            backgroundColor: Colors.green,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(_esEdicion ? 'Editar Usuario' : 'Crear Usuario'),
      content: SizedBox(
        width: 500,
        child: SingleChildScrollView(
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextFormField(
                  controller: _usuarioCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Usuario',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.person),
                  ),
                  validator: (v) => v == null || v.isEmpty ? 'Requerido' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _contrasenaCtrl,
                  decoration: InputDecoration(
                    labelText: _esEdicion ? 'Contrasena (dejar vacio para no cambiar)' : 'Contrasena',
                    border: const OutlineInputBorder(),
                    prefixIcon: const Icon(Icons.lock),
                  ),
                  obscureText: true,
                  validator: (v) {
                    if (!_esEdicion && (v == null || v.isEmpty)) return 'Requerido';
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _nombreCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Nombre completo',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.badge),
                  ),
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _emailCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Email',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.email),
                  ),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  value: _rolSeleccionado,
                  decoration: const InputDecoration(
                    labelText: 'Rol',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.security),
                  ),
                  items: _roles.map((r) {
                    return DropdownMenuItem(value: r, child: Text(r));
                  }).toList(),
                  onChanged: (v) => setState(() => _rolSeleccionado = v!),
                ),
                const SizedBox(height: 12),
                SwitchListTile(
                  title: const Text('Activo'),
                  value: _activo,
                  onChanged: (v) => setState(() => _activo = v),
                ),
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: _guardando ? null : () => Navigator.pop(context, false),
          child: const Text('Cancelar'),
        ),
        ElevatedButton.icon(
          onPressed: _guardando ? null : _guardar,
          icon: _guardando
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
              : const Icon(Icons.save),
          label: Text(_guardando ? 'Guardando...' : 'Guardar'),
          style: ElevatedButton.styleFrom(
            backgroundColor: Colors.green[700],
            foregroundColor: Colors.white,
          ),
        ),
      ],
    );
  }
}
