import BandRegions

/-! Reducción formal de todas las máscaras ordenadas con máximo inferior
a 443523 a una caja de cuatro intervalos enteros. -/
namespace Vida.BandaDoble
set_option maxHeartbeats 2000000
variable {A p q w : Int}

theorem oblicua (o : orden A p q w) (w1 : 420750 ≤ w)
    (y : ¬ buenaY A p q w) (h : w ≤ 2*q) (t : Int)
    (ht : t=0 ∨ t=1) : Dentro A p q w oblicuaL oblicuaH t := by
  rintro ⟨b,c,k⟩ hz
  simp only [fila3,oblicuaL,oblicuaH] at hz
  split at hz
  · omega
  unfold orden at o
  unfold buenaY at y
  have r := franja A p q w (2*b-255) (2*c-255) k
    (by omega) (by omega) (by omega) (by omega)
  have s := franja A p q w (-(2*b-255)) (-(2*c-255)) (-k)
    (by omega) (by omega) (by omega) (by omega)
  simp only [Int.mul_neg] at s
  simp only [admisible,X,Y]
  omega

theorem trasladada (o : orden A p q w) (w1 : 420750 ≤ w)
    (h : 2*q < w) : Dentro A p q w movL movH (-1) := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,movL,movH] at hz
  have ht : t = -1 := by omega
  subst t
  unfold orden at o
  apply caja 258 252 255 255 <;> (try dsimp) <;> omega

theorem mas_filas (o : orden A p q w) (h : 2*q < w)
    (j : Int) (hw : 442740 ≤ w ∧ j=253 ∨ 443502 ≤ w ∧ j=254) :
    Dentro A p q w movL (borde j) (-1) := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,movL,borde] at hz
  have ht : t = -1 := by omega
  subst t
  have rng : 0 ≤ c ∧ c ≤ 255 ∧ b+c ≤ 382 := by
    split at hz <;> simp only [filaH,movH] at hz <;> omega
  by_cases hb : b+c ≤ 381
  · apply trasladada o (by omega) h
    exact ⟨hz.1,hz.2.1,hz.2.2.1,by unfold movH; dsimp; omega,rfl⟩
  have bj : b ≤ j := by
    split at hz
    · omega
    · unfold movH at hz
      omega
  unfold orden at o
  rcases hw with h1 | h2
  · apply caja 258 254 251 255 <;> (try dsimp) <;> omega
  · apply caja 258 254 253 255 <;> (try dsimp) <;> omega

theorem extension_seis (o : orden A p q w) (h : 2*q < w) (q0 : 3535 ≤ q) :
    Dentro A p q w seisL seisH 0 := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,seisL,seisH] at hz
  have ht : t = 0 := by omega
  subst t
  by_cases mid : 127 ≤ b+c ∧ b+c ≤ 383
  · apply centro o
    have rng : 0 ≤ c ∧ c ≤ 255 := by
      split at hz <;> split at hz <;> simp only [movL,iz,de] at hz <;> omega
    exact ⟨hz.1,hz.2.1,by unfold iz; dsimp; omega,by unfold de; dsimp; omega,rfl⟩
  have rng : 0 ≤ c ∧ c ≤ 255 ∧ 126 ≤ b+c ∧ b+c ≤ 384 ∧ 124 ≤ b ∧ b ≤ 131 := by
    split at hz <;> split at hz <;> simp only [movL,iz,de] at hz <;> omega
  unfold orden at o
  apply caja 258 258 7 255 <;> (try dsimp) <;> omega

/-- El cálculo finito solo tiene que descartar esta caja. -/
def Resto (A p q w : Int) :=
  3 ≤ A ∧ A ≤ 14 ∧ 443508 ≤ w ∧ w ≤ 443522-A ∧
  387 ≤ q ∧ q ≤ 3534 ∧ 3 ≤ p ∧ p ≤ q-3

theorem reduce (o : orden A p q w) (hs : DosRuidos 255 1 1 A (A+p) (A+q) (A+w)) :
    Resto A p q w := by
  have hw : 0 < w := by unfold orden at o; omega
  have z := centro o
  have a := empaque hw hs (contar iz de 0) z
  rw [central_n] at a
  have b := capas hw hs (by decide : (1:Int) ≠ 0)
    (chica o (by omega) 0 (by decide)) (chica o (by omega) 1 (by decide))
  rw [chica_n] at b
  have w1 : 420750 ≤ w := by omega
  have bx : buenaX A p q w := by
    apply Classical.byContradiction
    intro hx
    have c := capas hw hs (by decide : (1:Int) ≠ 0) z (recorte o w1 hx)
    rw [central_n, fila_n] at c
    have d := capas hw hs (by decide : (1:Int) ≠ 0) z (esquina o (by omega) hx)
    rw [central_n, esquina_n] at d
    unfold buenaX at hx
    unfold orden at o
    omega
  have ny : ¬ buenaY A p q w := by
    intro hy
    have c := capas hw hs (by decide : (1:Int) ≠ 0) z (centro_positivo o bx hy)
    rw [central_n] at c
    unfold orden at o
    omega
  have low : 2*q < w := by
    by_cases h : w ≤ 2*q
    · have c := capas hw hs (by decide : (1:Int) ≠ 0)
        (oblicua o w1 ny h 0 (by decide)) (oblicua o w1 ny h 1 (by decide))
      rw [oblicua_n] at c
      unfold orden at o
      omega
    omega
  have c := capas hw hs (by decide : (-1:Int) ≠ 0) z (trasladada o w1 low)
  rw [central_n,mov_n] at c
  have d := capas hw hs (by decide : (-1:Int) ≠ 0) z (mas_filas o low 253 (by omega))
  rw [central_n,casi_n] at d
  have e := capas hw hs (by decide : (-1:Int) ≠ 0) z (mas_filas o low 254 (by omega))
  rw [central_n,borde_n] at e
  have q1 : q ≤ 3534 := by
    by_cases h : 3535 ≤ q
    · have f := capas hw hs (by decide : (-1:Int) ≠ 0)
        (extension_seis o low h) (mas_filas o low 254 (by omega))
      rw [seis_n,borde_n] at f
      unfold orden at o
      omega
    omega
  unfold orden at o
  unfold Resto
  omega

theorem caja_maxima {A B C D : Int} (h : DosRuidos 255 1 1 A B C D)
    (o : 0 ≤ A ∧ A ≤ B ∧ B ≤ C ∧ C ≤ D) (small : D ≤ 443522) :
    Resto A (B-A) (C-A) (D-A) := by
  have g := huecos h o
  have t := tres_lados h o.2
  apply reduce
  · unfold orden
    omega
  · rw [show A+(B-A)=B by omega, show A+(C-A)=C by omega, show A+(D-A)=D by omega]
    exact h

end Vida.BandaDoble
