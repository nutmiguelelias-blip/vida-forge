import BandSum

/-! Puente entre las dos cajas matemáticas y los recuentos ejecutables.
    Las dos enumeraciones se declaran explícitamente como HIPÓTESIS.
    Ninguna de ellas se incorpora como axioma del lenguaje. -/
namespace Vida.BandaDoble

def Testigo (A p q w : Int) :=
  ∃ T U V d : Int, -2 ≤ T ∧ T ≤ 2 ∧
    -255 ≤ U ∧ U ≤ 255 ∧ -255 ≤ V ∧ V ≤ 255 ∧
    -255 ≤ d ∧ d ≤ 255 ∧ -255 ≤ T+U+V-d ∧ T+U+V-d ≤ 255 ∧
    (U ≠ 0 ∨ V ≠ 0 ∨ d ≠ 0) ∧
    -2 ≤ p*U+q*V-w*d-A*T ∧ p*U+q*V-w*d-A*T ≤ 2

theorem descarta {A p q w : Int} (h : Testigo A p q w) :
    ¬ DosRuidos 255 1 1 A (A+p) (A+q) (A+w) := by
  rintro hs
  obtain ⟨T,U,V,d,hT,kT,hU,kU,hV,kV,hd,kd,hx,kx,nonzero,hy,ky⟩ := h
  have e : A*(T+U+V-d)+(A+p)*(-U)+(A+q)*(-V)+(A+w)*d =
      -(p*U+q*V-w*d-A*T) := by grind
  have bad := sin_colision hs (T+U+V-d) (-U) (-V) d
    (by omega) (by omega) (by rw [e]; omega)
  omega

def PrimeraCriba := ∀ A p q w : Int, Resto A p q w → Testigo A p q w

def SegundaCriba := ∀ A p q D : Int, RestoSuma A p q D →
  (A=3 ∧ p=1143 ∧ q=2304 ∧ D=443523) ∨ Testigo A p q (D-A)

/-- Una vez justificadas ambas enumeraciones se obtienen los dos mínimos
    y la unicidad de la máscara ORDENADA con suma mínima. -/
theorem resultado_condicional (primera : PrimeraCriba) (segundaCaja : SegundaCriba)
    {A B C D : Int} (h : DosRuidos 255 1 1 A B C D)
    (o : 0 ≤ A ∧ A ≤ B ∧ B ≤ C ∧ C ≤ D) :
    443523 ≤ D ∧ 446979 ≤ A+B+C+D ∧
      (A+B+C+D=446979 → A=3 ∧ B=1146 ∧ C=2307 ∧ D=443523) := by
  have hs : DosRuidos 255 1 1 A (A+(B-A)) (A+(C-A)) (A+(D-A)) := by
    rw [show A+(B-A)=B by omega, show A+(C-A)=C by omega, show A+(D-A)=D by omega]
    exact h
  have mayor : 443523 ≤ D := by
    by_cases hk : D ≤ 443522
    · exact False.elim (descarta (primera _ _ _ _ (caja_maxima h o hk)) hs)
    omega
  by_cases ht : A+B+C+D ≤ 446979
  · rcases segundaCaja _ _ _ _ (caja_suma h o mayor ht) with bueno|malo
    · omega
    · exact False.elim (descarta malo hs)
  omega

theorem alcanza :
    DosRuidos 255 1 1 3 1146 2307 443523 ∧
    (3+1146+2307+443523 : Int) = 446979 ∧ 255*446979+3 = (113979648:Int) :=
  ⟨doble_error,by decide,by decide⟩

end Vida.BandaDoble

#print axioms Vida.BandaDoble.sin_colision
#print axioms Vida.BandaDoble.huecos
#print axioms Vida.BandaDoble.acota
#print axioms Vida.BandaDoble.identidad
#print axioms Vida.BandaDoble.empaque
#print axioms Vida.BandaDoble.identidad_corta
#print axioms Vida.BandaDoble.empaque_corto
#print axioms Vida.BandaDoble.triangular
#print axioms Vida.BandaDoble.tres
#print axioms Vida.BandaDoble.gira
#print axioms Vida.BandaDoble.tres_lados
#print axioms Vida.BandaDoble.bajar_uno
#print axioms Vida.BandaDoble.contar
#print axioms Vida.BandaDoble.vuelta
#print axioms Vida.BandaDoble.reflejo
#print axioms Vida.BandaDoble.capas
#print axioms Vida.BandaDoble.extremo
#print axioms Vida.BandaDoble.caja
#print axioms Vida.BandaDoble.franja
#print axioms Vida.BandaDoble.central_n
#print axioms Vida.BandaDoble.chica_n
#print axioms Vida.BandaDoble.fila_n
#print axioms Vida.BandaDoble.esquina_n
#print axioms Vida.BandaDoble.oblicua_n
#print axioms Vida.BandaDoble.mov_n
#print axioms Vida.BandaDoble.casi_n
#print axioms Vida.BandaDoble.borde_n
#print axioms Vida.BandaDoble.seis_n
#print axioms Vida.BandaDoble.centro
#print axioms Vida.BandaDoble.centro_positivo
#print axioms Vida.BandaDoble.chica
#print axioms Vida.BandaDoble.recorte
#print axioms Vida.BandaDoble.esquina
#print axioms Vida.BandaDoble.oblicua
#print axioms Vida.BandaDoble.trasladada
#print axioms Vida.BandaDoble.mas_filas
#print axioms Vida.BandaDoble.extension_seis
#print axioms Vida.BandaDoble.reduce
#print axioms Vida.BandaDoble.caja_maxima
#print axioms Vida.BandaDoble.cuenta_nivel
#print axioms Vida.BandaDoble.tres_niveles
#print axioms Vida.BandaDoble.segmento
#print axioms Vida.BandaDoble.caja_suma
#print axioms Vida.BandaDoble.ultima_unidad
#print axioms Vida.BandaDoble.descarta
#print axioms Vida.BandaDoble.resultado_condicional
#print axioms Vida.BandaDoble.alcanza
