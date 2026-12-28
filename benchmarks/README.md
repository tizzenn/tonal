# Conjunto de validación de Tonal

Este directorio no distribuye audio comercial. Usa `benchmark-template.csv` para crear un conjunto de referencia con pistas que tengas derecho a analizar. El audio y el CSV pueden permanecer fuera del repositorio.

## Evaluación automática local

1. Copia la plantilla a un CSV privado y rellena `audio_path`, `reference_key` (nota, por ejemplo `C#` o `Bb`), `mode` (`major`/`minor` o `mayor`/`menor`) y, si lo conoces, `reference_bpm`.
2. Las rutas relativas se resuelven desde la carpeta donde está el CSV.
3. Ejecuta desde la raíz del repositorio:

   ```bash
   python benchmarks/run_benchmark.py /ruta/privada/mis-referencias.csv --output /ruta/privada/resultados.csv
   ```

El informe calcula acierto exacto de nota, acierto de modo y error medio de BPM, permitiendo comparar el BPM de referencia con la lectura principal, de medio tiempo o doble tiempo. Las métricas se calculan solo sobre las referencias que estén rellenas y sean válidas. El script devuelve código de salida distinto de cero si alguna pista no se pudo analizar. No modifica los audios ni envía datos fuera del equipo.

## Protocolo recomendado

1. Escoge fragmentos representativos: tema completo, intro, estribillo y pasajes instrumentales cuando proceda.
2. Verifica la tonalidad con una fuente independiente (partitura fiable, stems/acordes comprobados o análisis manual contrastado).
3. Anota modo y BPM de referencia. Si el tempo admite medio/doble tiempo, conserva el BPM percibido y anota la alternativa en `notes`.
4. Ejecuta Tonal sin consultar la referencia y registra la salida por separado.
5. Compara tonalidad exacta, tonalidad relativa mayor/menor, Camelot y diferencia absoluta de BPM.
6. No mezcles la afinación de una versión en directo/remaster con la de la grabación original.

Para reducir sesgos, separa las pistas usadas para ajustar el algoritmo de las pistas reservadas para evaluación final. Publica métricas agregadas y conserva los archivos de audio localmente; no subas audio ni material protegido sin permiso.
