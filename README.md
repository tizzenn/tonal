# Tonal

Aplicación de escritorio para Linux que estima tonalidad, modo, rueda Camelot y BPM de archivos de audio. Todo el análisis se ejecuta localmente: no se suben canciones a ningún servidor.

## Funciones

- Análisis de uno o varios archivos por selección o arrastrando archivos a la ventana.
- Estimación de tonalidad mayor/menor, Camelot, BPM y alternativas.
- BPM principal acompañado de lecturas de medio tiempo y doble tiempo, para no ocultar la ambigüedad típica en música urbana y electrónica.
- Etiqueta de confianza heurística (no es una probabilidad calibrada).
- Exportación de resultados correctos a CSV separado por punto y coma, compatible con hojas de cálculo.
- Procesamiento en segundo plano para mantener la interfaz disponible.

Formatos habituales: MP3, WAV, FLAC, OGG, M4A y AIFF (la disponibilidad depende de FFmpeg y de los códecs instalados).

## Instalar en Arch Linux

Todas las dependencias de ejecución están en los repositorios oficiales de Arch:

```bash
sudo pacman -S --needed python python-pip python-setuptools pyside6 python-librosa python-numpy python-soundfile ffmpeg
```

Instalación desde el repositorio:

```bash
git clone https://github.com/tizzenn/tonal.git
cd tonal
python -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e . --no-deps --no-build-isolation
tonal
```

El entorno virtual evita mezclar dependencias de pip con los paquetes gestionados por pacman. Si prefieres usar exclusivamente paquetes de Arch, el PKGBUILD incluido permite construir una instalación local con `makepkg -si`.

## Precisión y limitaciones

El motor usa chroma CQT sobre el componente armónico y perfiles Krumhansl-Kessler para comparar las 24 hipótesis de tonalidad. Los frames silenciosos o casi silenciosos se excluyen y se pondera la energía restante. El BPM se estima por seguimiento de pulsos y se muestra en un rango práctico de 70–180 BPM; esto no resuelve de forma definitiva la ambigüedad entre medio tiempo y doble tiempo.

La tonalidad automática sigue siendo una estimación. Modulaciones, afinaciones alternativas, bajos dominantes, acordes ambiguos, intros sin armonía y mezclas muy percusivas pueden confundir al algoritmo. La confianza compara la separación entre las dos mejores hipótesis y no es una probabilidad estadística.

## Validación

El CI comprueba las 24 plantillas de tonalidad y las equivalencias Camelot. Además, una prueba de extremo a extremo genera progresiones de acordes sintéticas en las 24 tonalidades (mayor y menor), las guarda como WAV y las pasa por el analizador completo: decodificación, separación armónica, chroma CQT y clasificación. Esto comprueba el recorrido técnico con audio real generado, pero **no demuestra por sí solo precisión sobre canciones reales**.

Para medir el rendimiento musical de forma honesta hace falta un conjunto de pistas etiquetadas de forma independiente, incluyendo rap/hip-hop, música tonal y casos ambiguos. No se incluyen canciones comerciales en el repositorio. En `benchmarks/benchmark-template.csv` tienes una plantilla para registrar referencias verificadas sin subir el audio.

Para colaborar con una prueba real, registra por pista: tonalidad de referencia, modo, BPM medido, método de referencia y si hay cambios de tonalidad. Mantén los archivos de audio fuera del repositorio salvo que tengas derechos para distribuirlos.

## Licencia

Tonal se distribuye bajo la **GNU General Public License v3.0 (GPL-3.0-only)**. Consulta el texto completo en [`LICENSE`](LICENSE). Las versiones modificadas que se distribuyan deben conservar esta licencia y facilitar el código fuente correspondiente.

## Desarrollo

```bash
python -m unittest discover -s tests -v
python -m compileall -q tonal
```

El workflow de GitHub Actions instala las dependencias de análisis y Qt, comprueba la compilación, importa la interfaz y ejecuta las pruebas en cada push a `main` y en cada pull request.
