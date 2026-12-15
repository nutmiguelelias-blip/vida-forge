import Ficha

open Vida

-- Con la lectura antigua los dos casos pueden llegar como (1,0).
#eval (total (0,0,0,0)+1,segunda 0 381 768 147840 (0,0,0,0))
#eval (total (1,0,0,0),segunda 0 381 768 147840 (1,0,0,0))

-- Con los pesos que protegen ambas lecturas el primer caso da 0 y
-- el segundo da 3. Prueba también los errores extremos de ambas.
#eval recuperar 1 0
#eval recuperar 1 3
#eval recuperar 1 1
#eval recuperar 0 2
#eval recuperar 1021 113979646

-- El mismo resumen admite las dos diagonales.
#eval C (1,0,0,1)
#eval C (0,1,1,0)

#check Vida.ley_ventanas
#check Vida.foto_minimo
#check Vida.recuperar_todo
#check Vida.crear_no_invierte
