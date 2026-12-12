# Narración: <título del episodio>

Plantilla de voz en off (texto a voz). Se usa si la categoría tiene `narracion` distinta de `ninguna` en `perfil.yaml`.
El agente la copia como `narracion.md` en la carpeta del episodio. Ejemplo lleno: `ejemplos/episodios/mw4/ep01_arma_oro/narracion.md`.

Voz: <la del perfil, p. ej. "texto a voz, grave, tono serio">.
- `intro_cierre`: habla solo al inicio y al final; el resto, sonido original.
- `completa`: una línea por bloque o por paso.

| Inicio | Texto | Qué se ve |
|---|---|---|
| 0:00.0 | <frase de entrada: de qué trata el video> | <bloque gancho> |
| — | *(silencio o una línea por paso)* | <bloques del desarrollo> |
| <inicio del cierre> | <frase de cierre: qué sigue / sígueme> | <bloque cierre> |

Reglas:
- Cada frase cae justo cuando aparece en pantalla lo que nombra.
- Audio original ~50 % debajo de la voz; 100 % sin voz.
