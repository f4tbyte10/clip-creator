# Ejemplos

Episodios reales del proyecto con datos de prueba, para ver cómo queda cada archivo cuando el flujo termina.
Los clips no vienen en el repo: las rutas `entrada/...` son ilustrativas.

| Ejemplo | Qué muestra |
|---|---|
| `perfil.yaml` | un perfil completo: una cuenta, una categoría de juego y una de tutorial |
| `progreso.yaml` | el registro de la serie que el agente actualiza en la fase 6 |
| `episodios/mw4/ep01_arma_oro/` | juego con **estructura fija** (desbloqueo → equipar → inspección → gameplay → cierre), zoom al aviso, contador de kills, narración solo en intro y cierre |
| `episodios/gta6/ep01_robo_loro/` | juego con **estructura libre**: historia en cortes, encuadre en franja, paneo de cámara, fundido final; incluye `revision/` con versiones y la bitácora de feedback (v1 → v3 → aprobado) |
| `episodios/reparaciones/ep01_control_drift/` | **tutorial** grabado con teléfono en vertical: gancho, problema, pasos con texto en pantalla, prueba y cierre |

Tus episodios van en `episodios/<categoria>/`, no aquí.
