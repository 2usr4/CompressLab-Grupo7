# CompressLab · Grupo 7

Aplicación de escritorio para comprimir y recuperar archivos sin pérdida con Huffman canónico, LZ77 y una estrategia adaptativa. El laboratorio compara tamaños y tiempos, verifica la recuperación exacta y exporta resultados a CSV.

![Laboratorio de CompressLab](lab.png)

Probado en Windows 11 con Python 3.15.2. El repositorio contiene el código de la aplicación, pruebas y experimentos. El informe académico y los documentos con datos personales se entregan por separado.

## Instalación en otro equipo

Desde PowerShell en la raíz del proyecto, con Python 3.15 instalado, ejecuta una vez

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Uso y verificación

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests main.py
```


## Archivos

Elige un método y pulsa Comprimir archivo. Guarda con un nombre nuevo. Para recuperar, pulsa Descomprimir .clab. Se detecta el método y se sugiere el nombre original. Si existe, se propone el sufijo _recuperado. No se reemplazan archivos. Espera al mensaje final.

Se procesa un archivo por operación en bloques independientes de 64 KiB. El híbrido elige la menor representación por bloque entre almacenamiento directo, Huffman y LZ77 con Huffman. El ahorro incluye metadatos y puede ser negativo.

## Laboratorio

Arrastra un archivo o haz clic en el recuadro. El laboratorio procesa bloques de 64 KiB en segundo plano y verifica cada recuperación byte por byte. La tabla distingue el flujo interno del tamaño calculado del archivo .clab con metadatos. El selector cambia entre tamaño y tiempos de compresión o recuperación. Exportar CSV guarda una fila por método en un archivo nuevo. Los tiempos suman una ejecución por bloque sin E/S y son orientativos. Para el informe se necesitan repeticiones controladas. Huffman emplea la variante canónica del híbrido. LZ77 agrupa hasta 255 literales por etiqueta. Los flujos antiguos del notebook son incompatibles con .clab.

## Formato CLAB v1

Enteros sin signo en orden big-endian. La cabecera contiene CLAB (4 bytes), versión (1), método (1, con 1 Huffman, 2 LZ77 y 3 adaptativo), tamaño original (8), longitud del nombre UTF-8 (2), nombre y CRC32 de los campos anteriores (4). Cada bloque lleva longitud comprimida, CRC32 del flujo y CRC32 del bloque original (4 bytes cada uno), seguidos del flujo. El tamaño original determina el número de bloques. Un archivo vacío solo lleva cabecera.

CRC32 detecta errores accidentales. No autentica el origen. El sistema conserva los bytes y el nombre sugerido, sin permisos ni fechas.


## Experimentos reproducibles

Consulta [metodología, resultados y complejidad](experiments/README.md) para repetir las mediciones con zlib, generar los CSV y actualizar las figuras.


## Demostración y distribución

Ejecuta el siguiente comando en PowerShell para generar una entrada de ejemplo de 12 000 bytes.

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; Path('ejemplo.txt').open('xb').write(b'ABRACADABRA '*1000)"
```

Arrastra ejemplo.txt al laboratorio. La estrategia adaptativa genera un flujo de 101 bytes. Comprime el archivo en la vista Archivos y recupera una copia. Comprueba su igualdad con el original.

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --distpath portable CompressLab.spec
```

Distribuye la carpeta portable/CompressLab completa. El ejecutable utiliza la subcarpeta _internal. Los archivos del curso no se distribuyen por Git. La evaluación genera 16 entradas sintéticas y añade el PDF del curso cuando está disponible localmente.
