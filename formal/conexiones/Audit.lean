import Indice
import Sumas
import Costes
import Picos
import Pesos
import Banda
import Limite
import Optimo
import Rectangulo
import Det
import Excepcion
import Rescate
import Consultas
import Canales
import Anchura
import Niveles
import Inversor
import Ley
import Sintesis
import Ficha

#print axioms Vida.capacidad
#print axioms Vida.minimo
#print axioms Vida.equivCuenta
#print axioms Vida.vacio
#print axioms Vida.unico
#print axioms Vida.transportar
#print axioms Vida.producto
#print axioms Vida.unir
#print axioms Vida.particion
#print axioms Vida.lote_exacto
#print axioms Vida.repetir
#print axioms Vida.cuentaS
#print axioms Vida.cuentaQ
#print axioms Vida.desplazar
#print axioms Vida.negativo
#print axioms Vida.paso_libre
#print axioms Vida.inclusion_paso
#print axioms Vida.formulaS
#print axioms Vida.umbral_bits
#print axioms Vida.menor_bits
#print axioms Vida.exacto_bits
#print axioms Vida.minimo_lote
#print axioms Vida.beneficio
#print axioms Vida.cuenta_num
#print axioms Vida.control64
#print axioms Vida.ganancia_de_cuantizar
#print axioms Vida.caso
#print axioms Vida.primer_desempate
#print axioms Vida.valorCorrecto
#print axioms Vida.valorCorrectoQ
#print axioms Vida.catalogoS
#print axioms Vida.catalogoQ
#print axioms Vida.unicoMax_ok
#print axioms Vida.picoS
#print axioms Vida.picoQ
#print axioms Vida.maximos_reales
#print axioms Vida.distancia
#print axioms Vida.perm12
#print axioms Vida.perm23
#print axioms Vida.perm34
#print axioms Vida.ordenar
#print axioms Vida.saltos
#print axioms Vida.amplificar
#print axioms Vida.binario_optimo
#print axioms Vida.familia
#print axioms Vida.siete_posible
#print axioms Vida.intervalo
#print axioms Vida.cuentaBanda
#print axioms Vida.diferenciaTri
#print axioms Vida.areaParcial
#print axioms Vida.area
#print axioms Vida.bandaExacta
#print axioms Vida.cota_lineal
#print axioms Vida.dentro
#print axioms Vida.empaque
#print axioms Vida.palomar
#print axioms Vida.minimoSensor
#print axioms Vida.bezout
#print axioms Vida.mascara_general
#print axioms Vida.alcanzar
#print axioms Vida.saturar
#print axioms Vida.optimo_par
#print axioms Vida.cota_impar
#print axioms Vida.optimo_tres_mod_cuatro
#print axioms Vida.casi_uno_mod_cuatro
#print axioms Vida.ochoBits
#print axioms Vida.limites
#print axioms Vida.fuerza
#print axioms Vida.sin_reescala
#print axioms Vida.determinante
#print axioms Vida.equilibra
#print axioms Vida.incompatible
#print axioms Vida.reflejar
#print axioms Vida.extremo
#print axioms Vida.prohibido
#print axioms Vida.excepcion
#print axioms Vida.redondeo
#print axioms Vida.peso_cero_falla
#print axioms Vida.desdoblar
#print axioms Vida.proteger_suma
#print axioms Vida.doble_error
#print axioms Vida.colision_49279
#print axioms Vida.coste_ocho_bits
#print axioms Vida.Consultas.rango
#print axioms Vida.Consultas.sumar
#print axioms Vida.Consultas.termino
#print axioms Vida.Consultas.simple
#print axioms Vida.Consultas.certificar
#print axioms Vida.Consultas.dos_pasos
#print axioms Vida.Consultas.cota
#print axioms Vida.Consultas.costes
#print axioms Vida.Consultas.sin_consulta
#print axioms Vida.Consultas.profundidad
#print axioms Vida.Consultas.tres_necesarias
#print axioms Vida.Consultas.politica
#print axioms Vida.Consultas.fijas
#print axioms Vida.Consultas.adaptacion
#print axioms Vida.Consultas.no_dos_fijas
#print axioms Vida.Consultas.grupos
#print axioms Vida.cuentaR
#print axioms Vida.cuentaC
#print axioms Vida.posibleD
#print axioms Vida.D_inyectiva
#print axioms Vida.cuentaD
#print axioms Vida.picoRC
#print axioms Vida.mismaCantidad
#print axioms Vida.cuentaBloques
#print axioms Vida.firmasC
#print axioms Vida.dos_a_campos
#print axioms Vida.uno_a_campos
#print axioms Vida.sumaBloque
#print axioms Vida.tres_sumas
#print axioms Vida.embudo_niveles
#print axioms Vida.embudo_bruto
#print axioms Vida.en_el_pico
#print axioms Vida.coste_central
#print axioms Vida.suma_diez
#print axioms Vida.diez_necesarios
#print axioms Vida.formato34
#print axioms Vida.formato36
#print axioms Vida.formato37
#print axioms Vida.margen
#print axioms Vida.topes_exactos
#print axioms Vida.tramo_cabe
#print axioms Vida.separa_tramos
#print axioms Vida.agenda
#print axioms Vida.minimo_niveles
#print axioms Vida.exacto_100662528
#print axioms Vida.dos_candidatos
#print axioms Vida.acierto
#print axioms Vida.valido_inversor
#print axioms Vida.inversor_correcto
#print axioms Vida.recuperar_todo
#print axioms Vida.acumulada
#print axioms Vida.cuentaVentana
#print axioms Vida.indices
#print axioms Vida.inyecta
#print axioms Vida.necesidad
#print axioms Vida.vuelta
#print axioms Vida.numeros
#print axioms Vida.suficientes
#print axioms Vida.ley_ventanas
#print axioms Vida.firmasS
#print axioms Vida.firmasR
#print axioms Vida.firmasD
#print axioms Vida.cuatro_firmas
#print axioms Vida.picos_binarios
#print axioms Vida.sin_ruido
#print axioms Vida.conteo_foto
#print axioms Vida.trasladar
#print axioms Vida.ley_foto
#print axioms Vida.carga_foto
#print axioms Vida.peor_ventana
#print axioms Vida.escalar_no_basta
#print axioms Vida.menos_del_triple
#print axioms Vida.xor_vuelve
#print axioms Vida.empalme
#print axioms Vida.fila_vuelve
#print axioms Vida.canal_vuelve
#print axioms Vida.crear_no_invierte
#print axioms Vida.foto_minimo
