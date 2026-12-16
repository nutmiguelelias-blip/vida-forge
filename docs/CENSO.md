# Guardar dos lecturas en 36 bits

[Probar el archivo en el navegador](https://nutmiguelelias-blip.github.io/vida-forge/web/lecturas.html) · [Cuaderno 05 en Colab](https://colab.research.google.com/github/nutmiguelelias-blip/vida-forge/blob/main/notebooks/05_lecturas.ipynb) · [English](#english)

Imagina un instrumento que debe guardar lo que midió, incluidos sus errores. Cuatro intensidades de ocho bits requieren 32 bits. Dos sensores con errores enteros acotados permiten recuperar esas intensidades. Guardar lo que **realmente leyeron** exige más espacio. La diferencia está en cuándo se combinan los dos números.

| Objeto que se conserva | Longitud fija por bloque |
|---|---:|
| Los cuatro valores originales | 32 bits |
| Las dos lecturas en campos separados de tamaño fijo | 10 + 27 = 37 bits |
| Las mismas dos lecturas codificadas juntas, una vez disponibles | **36 bits** |

Pulsa **Diagonal A** y **Diagonal B** sin cambiar los errores iniciales. Las dos producen una suma recibida de 541. Los códigos `5378AC1F8` y `535F7C03D` distinguen los dibujos. Introduce cualquiera de los dos en el lector. Nueve dígitos hexadecimales representan 36 bits. Si se guardan como texto ASCII ocupan nueve bytes.

## Modelo y condiciones

Se admiten todos los bloques $x=(a,b,c,d)\in\{0,\ldots,255\}^4$. Para un solo canal la primera lectura es $y=s+\delta$, donde $s=a+b+c+d$. La otra es $z=f(x)+\eta$. Cada error puede tomar los valores $-1,0,1$. Se contemplan las nueve combinaciones, incluidos ambos extremos, sin saturación. No hace falta asignarles probabilidades. Se conoce la función $f$ y se conserva el orden de los píxeles.

Con dos campos crudos, la suma recibida tiene 1 023 valores. Su desplazamiento en el fichero es $y+1$. La [ley de ventanas](../formal/conexiones/Ley.lean) y el [resultado de anchura](../formal/conexiones/Anchura.lean) establecen el mínimo de 10 y 27 bits en este modelo. La ventana central de sumas 509, 510 y 511 reúne $W=33\,554\,176$ originales. Todos pueden dar $y=510$. Hace falta distinguir tres valores de la otra lectura por cada original. De ahí salen los 100 662 528 niveles auxiliares necesarios cuando se permite una función libre.

La [máscara lineal](RUIDO.md) $f(x)=3a+1146b+2307c+443523d$ necesita 113 979 648 niveles de rango bruto, incluidos los errores. La lista circular usa 100 662 528, un 11,68 % menos de niveles. Ambas necesitan 27 bits para su campo auxiliar. El [estudio de pesos](PESO-DOBLE.md) establece el mínimo del intervalo lineal con coeficientes enteros no negativos. La lista requiere calcular un índice del bloque original. Ese cálculo no es una lectura óptica lineal.

## Cuenta exacta del archivo

Supongamos que el archivador recibe ambos campos después del ruido y que el sensor permite recuperación exacta. Dos originales distintos no pueden dar el mismo par de lecturas. Para un original fijo, dos parejas de errores distintas producen pares distintos. En consecuencia hay exactamente

$$N=256^4\cdot3^2=38\,654\,705\,664$$

pares admisibles. Como $2^{35}<N<2^{36}$, su índice conjunto exige y admite 36 bits de longitud fija. La cota se refiere a archivar **todos** los pares, sin información lateral desconocida. Si el usuario solo necesita los píxeles, puede descodificarlos y volver a los 32 bits.

Este argumento se aplica a cualquiera de esos sensores de recuperación exacta. A continuación se implementa un archivador directo para el sensor circular que no necesita reconstruir los cuatro píxeles para guardar el par. Si el archivador está entre los dos sensores o solo ve una lectura, la hipótesis cambia. Los costes de G28 a G35 permanecen tal como se fijaron antes de sus pruebas.

### Comprobación formal de los límites

[JointArchive.lean](../formal/JointArchive.lean) demuestra la cuenta y la longitud mínima para cualquier segunda función que distinga los bloques con ambos errores acotados. También certifica la máscara lineal concreta, la condición exacta para grupos de tamaño arbitrario, los 176 bits para cinco pares y la existencia de una función que combina los 100 662 528 niveles auxiliares con el archivo conjunto de 36 bits. El [registro de axiomas](../formal/archive-axioms.txt) cubre las ocho declaraciones. El verificador recompila secuencialmente las dependencias originales en una carpeta temporal y comprueba sus huellas. Usa Lean 4.36.0.

```bash
python formal/verify_archive.py lean
```

El teorema de recuento usa la existencia de una inversa. La implementación computable que sigue y el código CUDA se cotejaron por separado. Las pruebas formales no certifican el compilador ni sustituyen el trabajo de medir un instrumento.

### Cómo numerar los pares

Sea $F_k(t)$ la cantidad de secuencias de $k$ intensidades con suma a lo sumo $t$. Vale cero para $t<0$. [Python](../vida_forge/windows.py) lo calcula por convoluciones. El [programa de GPU](../scripts/joint_cuda.py) prepara las tablas en la CPU mediante inclusión y exclusión.

$$F_k(t)=\sum_{j=0}^{k}(-1)^j {k\choose j}{t-256j+k\choose k},$$

con término nulo para $t<256j$. Ordenamos los bloques por suma y, en caso de empate, en orden lexicográfico. Numeramos desde cero. Para el índice global $R$ la segunda lectura limpia es $3(R\bmod W)$. Dado $y$, los índices admisibles ocupan el intervalo

$$[L,H)=[F_4(y-2),F_4(y+1)).$$

Como $H-L\le W$, de la pareja recibida se deducen un desplazamiento $j$ y un resto $r$ sin ambigüedad.

$$q=\lfloor(z+1)/3\rfloor,\qquad j=(q-L)\bmod W,\qquad r=(z+1)\bmod 3.$$

Se rechazan los campos fuera de rango y $L+j\ge H$. Antes del grupo de suma observada $y$ hay $P(y)=F_4(y-2)+F_4(y-1)+F_4(y)$ posibilidades de original y error de suma. En efecto, para cada uno de los tres errores se cuentan los bloques que dejarían una lectura menor que $y$. La longitud de este grupo es $P(y+1)-P(y)=H-L$.

**Archivo.** Se guarda $J=3(P(y)+j)+r$. Las franjas son consecutivas, empiezan en cero y terminan en $N-1$.

**Lectura.** Hallamos el único $y$ para el que $P(y)\le\lfloor J/3\rfloor<P(y+1)$. Restar $P(y)$ recupera $j$. El índice global es $L+j$ y la otra lectura es $3((L+j)\bmod W)+(J\bmod3)-1$. Ahora se puede reconstruir el bloque con el [sensor circular](../vida_forge/windows.py). La [implementación](../vida_forge/joint.py) conserva las dos lecturas antes de ese paso.

### Agrupar y alinear

En grupos de $k$ parejas se usa un número de $k$ dígitos en base $N$. La anchura fija es $\lceil\log_2 N^k\rceil$ y tiende a 35,169925 bits por pareja al crecer el grupo. Un campo aislado de 36 o 37 bits requiere cinco bytes si se alinea a byte. Se ahorra espacio cuando se concatenan los campos aprovechando sus bits.

| Parejas por grupo | Dos campos separados, concatenados | Índice conjunto del grupo | Bytes del grupo conjunto |
|---:|---:|---:|---:|
| 1 | 37 | 36 | 5 |
| 2 | 74 | 71 | 9 |
| 5 | 185 | 176 | 22 |
| 100 | 3 700 | 3 517 | 440 |

Aquí se suponen conocidos el tamaño del grupo, los límites de ruido, el canal y el orden. El índice se escribe primero por su dígito de mayor peso y con ceros de relleno superior. En un fichero autónomo también habría que guardar el formato y la longitud. Los cinco bloques originales sin ruido ocupan 20 bytes. El archivo con sus mediciones ocupa 22.

## Qué se ejecutó en Google Colab

Dos censos deterministas en una Tesla T4. Cada uno recorrió los $2^{32}$ originales con los nueve pares de error. **Son los mismos casos en dos diseños**. Los tiempos incluyen preparación del módulo, cálculo y lectura de contadores dentro de `run`. No incluyen la asignación de la máquina, la importación inicial de CuPy ni la liberación de la sesión. Son observaciones de una ejecución por diseño.

| Diseño | Pares recorridos | Errores de canal detectados | Casos con algún píxel incorrecto | Parejas alteradas por el archivo | Tiempo |
|---|---:|---:|---:|---:|---:|
| [Máscara lineal](../results/census/linear.json) | 38 654 705 664 | 0 | 0 | Sin archivo conjunto | 7,064859 s |
| [Lista circular más archivo](../results/census/joint.json) | 38 654 705 664 | 0 | 0 | 0 | 15,658588 s |

El primer programa usa tres núcleos distintos para emitir, descodificar y juzgar. El [lector lineal](../scripts/dual_cuda.py) prueba el cociente $\lfloor v/49280\rfloor$ y el entero anterior, donde $v=127b+256c+49280d$. Esto basta porque $127b+256c\le97\,665<2\cdot49\,280$. Obtiene $b$ por inversión de 127 módulo 256 y comprueba los cuatro intervalos. El [lector formal previo](../formal/conexiones/Inversor.lean) llega a dos candidatos mediante otro cociente.

El segundo programa usa cinco núcleos. El archivador solo recibe las palabras medidas y las tablas públicas. El lector solo recibe el par reabierto y esas tablas. Se emplean enteros de 64 bits en memoria de GPU para comprobar los índices. La escritura compacta en bytes se ensaya aparte en CPU. La auditoría cuenta por separado los errores de los dos campos al recorrer las nueve perturbaciones, del archivo y de los píxeles. El juez circular comprueba los rangos y el resto del índice auxiliar. Para comparar la numeración misma con otra implementación se conservaron 81 sondas en posiciones predefinidas. [Python](../scripts/census_check.py) y [JavaScript](../tests/lecturas.test.js) reprodujeron esos 81 índices.

El entorno indicaba Python 3.13.18, NumPy 2.4.6, CuPy 14.0.1 y CUDA 13.0. Cada ejecución tuvo lotes de $2^{21}$ originales y un contador de 64 bits por par de errores y control. Los registros contienen las huellas SHA-256 del texto CUDA compilado y los contadores. Las huellas ligan los registros a esta versión del código. No constituyen certificación independiente de la máquina.

### Cómo intentar refutarlo

1. Busca dos bloques distintos con una pareja de lecturas admisible en común. Publica los bloques, la función y los errores.
2. Busca dos pares válidos distintos del sensor circular con el mismo $J$, o uno para el que reabrir el archivo altere una lectura.
3. Prueba una medición fuera de la cota. Con original todo cero y máscara lineal, una lectura $(0,2)$ es compatible con $(1,0,0,0)$ y errores $(-1,-1)$. Un exceso de ruido puede dar una respuesta falsa indistinguible. Cambiar un bit del archivo también puede producir otro código válido. No se ofrece integridad contra alteraciones.
4. Repite las pruebas. El auditor de CPU coteja informes y sondas. Repetir el censo completo requiere GPU.

```bash
python -m scripts.census_check
python -m pytest -q tests/test_joint.py tests/test_census_check.py tests/test_windows.py tests/test_dual.py
node --test tests/lecturas.test.js
python -m scripts.decidir --page lecturas --out lecturas.html
```

Con CUDA y CuPy compatibles, o en el [cuaderno 05](../notebooks/05_lecturas.ipynb) activando su última sección, se pueden ejecutar los barridos. Consulta los límites de tu servicio antes de iniciar y desconecta el entorno cuando termines.

```bash
python -m scripts.dual_cuda
python -m scripts.joint_cuda
```

Los dos recorridos son verificaciones computacionales del modelo entero. No aportan observaciones de una cámara física, evidencia de mejora generativa o un resultado de las fotografías reservadas. La numeración de conjuntos finitos tiene antecedentes en la [codificación enumerativa de T. Cover](https://doi.org/10.1109/TIT.1973.1054929). La recuperación con información lateral se estudia en [Witsenhausen](https://ieeexplore.ieee.org/document/1055607/). La contribución aquí es la construcción aplicada a las lecturas de V.I.D.A., el programa y sus controles. Queda abierta la prioridad histórica de esta aplicación.

## English

[Try the standalone example](https://nutmiguelelias-blip.github.io/vida-forge/web/lecturas.html#en) with the two diagonals. A block consists of four 8-bit intensities. The sum and one auxiliary integer each receive an independent additive error from {-1, 0, 1}, with no clipping. All nine combinations are allowed. The two separate, fixed-width raw fields require 10 and 27 bits. The linear mask uses 113,979,648 raw auxiliary levels. The circular rank uses the exact lower bound of 100,662,528. Both still need 27 auxiliary bits.

Once both noisy readings are available to a joint archive, the number of admissible pairs is precisely $N=9\cdot2^{32}$. A valid pair determines the source and then the errors. Each source and error pair determines one observation. This bijection gives a 36-bit minimum for one fixed-length joint index. Pixels alone occupy 32 bits. Five pairs occupy 22 bytes with agreed framing. A single separately byte-aligned pair still takes five bytes either way.

For the circular observation, the lower and upper rank boundaries are $L=F_4(y-2)$ and $H=F_4(y+1)$. The prefix $P(y)$ above counts source and first-error combinations preceding the current received sum. Within that group, a circular offset and the residual of the shifted auxiliary reading determine one integer from 0 through $N-1$. The [codec](../vida_forge/joint.py) recovers the actual noisy pair before any pixel reconstruction.

[Eight Lean results](../formal/JointArchive.lean) establish the counting and bit bounds, including the concrete linear mask and the five-pair case. Run `python formal/verify_archive.py lean` with Lean 4.36.0 to rebuild the dependencies and check the axioms. The proof concerns the mathematical statements. The programs below were tested separately.

Two separate Tesla T4 runs checked the same 38,654,705,664 cases each. The linear run took 7.064859 s, and the circular pipeline with joint archiving took 15.658588 s. No channel check, pixel reconstruction or tested pair round trip failed. GPU arrays store the indices in 64-bit containers. Bit packing is verified separately on CPU. The CPU verifier checks recorded counts, kernel hashes, every prefix and 81 concrete GPU indices without rerunning CUDA. A larger measurement error or a later file change may silently decode as a different valid source. These tests establish no physical, generative, compression or priority claim beyond the stated discrete model.
