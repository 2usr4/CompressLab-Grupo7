# CompressLab · Evaluación experimental del Grupo 7

## Cómo repetirla

Desde la raíz del proyecto, con el entorno del README instalado, ejecuta los siguientes comandos en PowerShell. El primero reemplaza los CSV y la descripción del entorno. El segundo actualiza las figuras a partir de los CSV. Conserva una copia si necesitas comparar equipos.

```powershell
.\.venv\Scripts\python -m experiments.benchmark
.\.venv\Scripts\python -m experiments.graficos
```

El PDF del curso se incorpora si está en la raíz con el nombre original. Para repetir los 17 casos, comprueba que su CRC32 sea f4aa9536. Sin él se generan 16 entradas sintéticas. El generador usa Python 3.15.2 y semilla 7 más el tamaño en bytes. El entorno de la ejecución está en resultados/entorno.json.

## Pregunta y diseño

¿En qué datos compensa evaluar varias estrategias por bloque? Se espera que las repeticiones favorezcan las referencias de diccionario, mientras que una distribución desigual puede favorecer a Huffman aun sin secuencias repetidas largas.

Se probaron 1, 16, 64 y 128 KiB de un patrón repetido, bytes con mayor probabilidad de cero (peso 100 frente a 1 para cada otro símbolo), bytes pseudoaleatorios uniformes y registros CSV sintéticos truncados al tamaño objetivo. Se agregó el PDF del curso de 306 340 bytes. Cada entrada se divide en bloques independientes de hasta 65 536 bytes, también para zlib con su nivel predeterminado. Se suma el tamaño de los flujos, incluidos los encabezados internos de cada método. Se excluye el contenedor externo de CompressLab. El ahorro se calcula como 100 × (1 − bytes del flujo / bytes originales).

Tras un calentamiento corto por método, se permutó el orden con semilla 7 en cada una de cinco repeticiones. Se sumaron los tiempos de cada fase por bloque con perf_counter_ns y se tomó la mediana por entrada y método. Se excluyeron lectura, escritura, fragmentación y verificación. Cada recuperación se comparó byte por byte. El archivo mediciones.csv contiene 340 filas y resumen.csv contiene 68 combinaciones. El campo modos muestra la estrategia del híbrido por bloque.

En una sexta pasada se midió con tracemalloc el máximo de asignaciones rastreadas durante cada llamada y se conservó el mayor pico entre bloques, por fase. Se excluyen la entrada ya creada y las asignaciones nativas que Python no rastrea. Los picos sirven para localizar costes de implementación. No miden la memoria total del proceso.

## Resultados de la ejecución inicial

Las 340 recuperaciones cronometradas y las 68 de memoria fueron exactas. En la tabla se muestra el ahorro porcentual. Un signo negativo indica que el flujo creció.

| Entrada | Huffman | LZ77 | Adaptativo | zlib |
|---|---:|---:|---:|---:|
| Patrón, 128 KiB | 69,77 | 72,19 | 99,33 | 99,75 |
| Sesgada, 128 KiB | 16,72 | −19,80 | 16,72 | 14,36 |
| Aleatoria, 128 KiB | −0,29 | −0,46 | −0,0015 | −0,04 |
| CSV, 128 KiB | 43,90 | 39,38 | 78,06 | 77,26 |
| PDF completo | −0,15 | 1,12 | 2,91 | 3,05 |

En los registros CSV, el híbrido produjo 28 755 bytes frente a 29 804 de zlib. Ahorró 1 049 bytes adicionales a cambio de 643,63 ms de compresión frente a 1,70 ms. En la entrada sesgada seleccionó Huffman en ambos bloques. Obtuvo los mismos 109 160 bytes que Huffman directo y tardó 306,23 ms frente a 47,41 ms. Para entradas similares con prioridad de tiempo conviene probar Huffman directo.

En los bytes aleatorios guardó ambos bloques sin comprimir. Los dos bytes extra identifican los modos. Aun así, la búsqueda de coincidencias y las tablas elevaron el pico rastreado de compresión del adaptativo a 12,87 MiB frente a 0,68 MiB de Huffman. En el PDF combinó tres bloques híbridos con dos almacenados. Su flujo de 297 434 bytes se convierte en 297 547 bytes al añadir los 113 bytes de metadatos .clab del nombre original y los cinco bloques.

## Complejidad de las implementaciones

Sea n el total de bytes, b el máximo por bloque, k el alfabeto, C el máximo de candidatos, L la longitud máxima de coincidencia y h el máximo de bits por código. Las cotas de búsqueda suponen acceso promedio constante al diccionario y los parámetros actuales del formato.

- Huffman cuenta frecuencias en O(b). El árbol con cola de prioridad y la ordenación canónica cuestan O(k log k) por construcción. Si el árbol excede 15 bits se reducen frecuencias y se reconstruye. Se requieren a lo sumo O(log b) intentos para igualar las frecuencias positivas. Con alfabeto y longitudes acotados, el procesamiento total es O(n). La tabla de decodificación ocupa O(2^h) entradas y el búfer y los tokens ocupan O(b).
- LZ77 examina hasta C candidatos por posición y compara hasta L bytes por candidato. Su coste esperado está acotado por O(n C L). El índice conserva todas las posiciones del bloque, por lo que usa O(b) espacio auxiliar aunque la ventana sea menor. La versión independiente usa ventana 4096, C=64 y L=18. La reconstrucción copia cada byte una vez, incluso con referencias solapadas.
- El adaptativo evalúa almacenamiento, Huffman y LZ77 seguido de Huffman. Suma sus costes y mantiene varios resultados en memoria. La búsqueda perezosa puede inspeccionar también la siguiente posición. Usa ventana 32768, C=48 y L=258. Con parámetros fijos el tiempo esperado crece linealmente y el espacio de trabajo depende del bloque. Su selección minimiza bytes entre sus tres opciones. El LZ77 independiente y zlib quedan fuera de esa selección.

## Límites y trabajo pendiente

Las cinco repeticiones miden variación temporal sobre la misma entrada. Solo hay una muestra por categoría y tamaño, y un documento real. El PDF no representa todos los documentos. zlib utiliza código nativo y su propio formato. Las diferencias de tiempo también reflejan el lenguaje y los parámetros. Para aislar el efecto de la ventana conviene repetir con C y L constantes y ampliar las muestras reales. Las cifras de este texto corresponden a la corrida inicial y no se actualizan automáticamente.
