# G33A · ¿Qué hacer cuando se agotan las alternativas?

[Observación que motivó la prueba](SEQUENCE-RESULTS.md) · [Predicciones previas](../results/sequence/alert/prediction.md) · [Programa](../scripts/seq_alert.py)

Una lista de respuestas puede quedar reducida a una sola opción y seguir equivocada. En G33, el 10 % de posiciones de menor dispersión falló más que la imagen completa en las veinte fotos. Esta observación retrospectiva motiva otro estudio de ordenación de bloques. Se mantienen los RGB de la rama de control adaptativa de G33 ya prevista en G34. La prueba no interviene en el detector de las dos rondas ni elige su ganador.

Para cada bloque sea $p$ el cálculo inicial del receptor. Cada ilustración del catálogo se escribe como $p+D$. Se conservan solo las entradas que sobreviven a las preguntas ya pagadas. Cada una tiene el mismo peso y cuentan las repeticiones.

| Mapa | Expresión | Interpretación |
| --- | --- | --- |
| U | $\mathbb E\lVert D-\mathbb E D\rVert^2$ | Cómo difieren las opciones restantes entre sí |
| L | $\lVert\mathbb E D\rVert^2$ | Cuánto se movió la media con respecto al punto de partida |
| M | $\mathbb E\lVert D\rVert^2=U+L$ | Distancia cuadrática media al punto de partida |

Se calcula L con la media sin redondear. Los tres mapas son internos al catálogo. Si queda una sola entrada, U desaparece y M conserva el desplazamiento. Esto puede alertar de que una zona necesitó una corrección grande, aunque una corrección grande también puede ser exacta. Ninguna fórmula prueba la identidad del original.

Se ordenan los bloques por los tres mapas, por la energía entre sumas vecinas y al azar. Los empates se resuelven por posición, con una segunda ordenación por una permutación común para comprobar sensibilidad. La medida de interés es el error RGB entre las posiciones aceptadas al mismo nivel de cobertura. Aceptar 1 638 de 16 384 posiciones supone dejar fuera 14 746. La imagen completa no cambia.

Antes de calificar, se exige coincidencia exacta del archivo RGB repetido con el compromiso de G34 y se registran las huellas de los cuatro mapas base. Se emplean las mismas fotos y las mismas reglas de muestreo y exclusión. Una prueba comprueba la descomposición del segundo momento con vectores artificiales. El programa exige igualdad del riesgo final de todas las ordenaciones a cobertura completa.

**English.** This secondary, predeclared analysis reuses the frozen adaptive control on the same G34 photographs. It orders existing blocks, never changes an image or requests another measurement. A small spread among surviving candidates can coexist with a large displacement. We compare spread, squared displacement, their sum, local energy and a random order at six matched coverage levels. A different ranking only affects the subset selected for inspection.
