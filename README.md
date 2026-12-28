# Tonal

Aplicación de escritorio para Linux que estima tonalidad, modo, rueda Camelot y BPM de archivos de audio. Todo el análisis se ejecuta localmente.

## Requisitos

- Python 3.10+
- FFmpeg (recomendado para ampliar compatibilidad de formatos)
- Dependencias Python declaradas en `pyproject.toml`

En Arch Linux:

```bash
sudo pacman -S --needed python python-pip ffmpeg
```

## Instalación y ejecución

Desde la carpeta del proyecto:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
tonal
```

## Estado

Primera versión de desarrollo. Incluye carga por selector o arrastrar/soltar, análisis de tonalidad mayor/menor, Camelot, BPM y una etiqueta heurística de confianza.

## Precisión y limitaciones

La tonalidad automática es una estimación: canciones con modulaciones, afinaciones alternativas, bajos muy dominantes, armonías ambiguas o mezclas muy percusivas pueden confundir al algoritmo. La confianza compara la separación entre las mejores hipótesis y no es una probabilidad estadística calibrada.

La siguiente fase debería validar el motor con un conjunto de canciones etiquetadas, añadir análisis por ventanas para detectar cambios y permitir ajustar manualmente la sección analizada.
