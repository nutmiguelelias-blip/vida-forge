# Reproducir G33 y G33C sin distribuir los coeficientes

La tabla pública de práctica contiene los resultados y la huella de los 288 coeficientes de la regresión lineal. Para reproducir el registro original se calculan localmente con las siete fuentes públicas de desarrollo. La primera versión de la tabla contenía la matriz. Se retiró del árbol actual sin reescribir el historial de Git. El registro original sigue siendo verificable. No se distribuyen fotografías ni archivos de pesos.

**Haz este paso primero** antes de ejecutar los comandos de G33 o G33C. En PowerShell, desde la raíz del repositorio, con el entorno del estudio ya instalado y una carpeta de trabajo nueva fuera de Git, ejecuta

```powershell
$env:MKL_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
python -m scripts.fetch_data --dest ../lab/data --split all
python -m scripts.sequence_workspace --training ../lab/data --out ../forge-local
Set-Location -LiteralPath ../forge-local
```

Continúa en esa copia con los [comandos de validación y adquisición](SEQUENCE.md#reproducción). Los caminos de ejemplo suponen que `lab`, `forge-local` y el repositorio son carpetas hermanas. El script comprueba el hash de la matriz en orden de filas, como enteros de 64 bits little-endian, y el de la tabla reconstruida completa. También compara los 36 archivos de la preparación y el suplemento con las huellas previas. Una diferencia detiene la réplica. El conjunto de ajustes y predicciones registrado no cambia.

| Archivo | SHA-256 |
| --- | --- |
| Matriz local de 24 × 12 | `6f691bcabcb482ab0367cd017107a8ae52c761a9826cbbd6619016d37b3d98f8` |
| Tabla completa regenerada localmente | `08ecc63b35e50d74e66fdef8672741db175d90737ef0d7a8e655e446c842464b` |

**English.** Before replaying the frozen G33 protocol, run the commands above. The development table used at registration contained the linear regression coefficients. The current public tree gives their digest instead, without rewriting history. The script regenerates them from seven public development sources, verifies all 36 locked files and creates a separate working directory. Run the original protocol there.
