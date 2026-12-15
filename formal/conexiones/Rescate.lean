import Excepcion

namespace Vida

/-- El redondeo es correcto incluso si la señal es negativa. -/
theorem redondeo (e z i : Int) (_he : 0 ≤ e) (lo : -e ≤ i) (hi : i ≤ e) :
    ((2*e+1)*z+i+e)/(2*e+1) = z := by
  rw [Int.add_assoc,Int.add_comm,Int.add_mul_ediv_left _ _ (by omega : 2*e+1 ≠ 0),
    Int.ediv_eq_zero_of_lt (by omega) (by omega),Int.zero_add]

def DosRuidos (m r e A B C D : Int) :=
  ∀ a b c d x y z t l k i j : Int, Caja m a b c d → Caja m x y z t →
    -r ≤ l → l ≤ r → -r ≤ k → k ≤ r → a+b+c+d+l=x+y+z+t+k →
    -e ≤ i → i ≤ e → -e ≤ j → j ≤ e →
    A*a+B*b+C*c+D*d+i=A*x+B*y+C*z+D*t+j → a=x ∧ b=y ∧ c=z ∧ d=t

theorem peso_cero_falla (B C D : Int) :
    ¬ DosRuidos 255 1 1 0 B C D := by
  intro h
  have eq := h 0 1 192 0 1 1 192 0 1 0 0 0 (by unfold Caja MeasuredBlock.valid; decide)
    (by unfold Caja MeasuredBlock.valid; decide) (by decide) (by decide) (by decide)
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by simp)
  omega

def proteger (r e w : Int) := (2*e+1)*((2*r+1)*w+1)

-- Separar las dos etapas evita confundir un acierto accidental con una
-- reconstrucción demostrada. El primer redondeo recupera la señal combinada.
theorem desdoblar (r e s z l i : Int) (hr : 0 ≤ r) (he : 0 ≤ e)
    (hl : -r ≤ l ∧ l ≤ r) (hi : -e ≤ i ∧ i ≤ e) :
    let u := ((2*e+1)*((2*r+1)*z+s)+i+e)/(2*e+1)
    let q := (u-(s+l)+r)/(2*r+1)
    q=z ∧ u-(2*r+1)*q=s := by
  dsimp only
  rw [redondeo e _ i he hi.1 hi.2,show (2*r+1)*z+s-(s+l)=(2*r+1)*z+(-l) by omega,
    redondeo r z (-l) hr (by omega) (by omega)]
  omega

theorem proteger_suma {m A B C D : Int} (base : Separa m 1 A B C D)
    {r e : Int} (hr : 0 ≤ r) (he : 0 ≤ e) :
    DosRuidos m r e (proteger r e A) (proteger r e B) (proteger r e C) (proteger r e D) := by
  intro a b c d x y z t l k i j ha hx l1 l2 k1 k2 sums i1 i2 j1 j2 obs
  have forma (u v w f : Int) : proteger r e A*u + proteger r e B*v +
      proteger r e C*w + proteger r e D*f =
      (2*e+1)*((2*r+1)*(A*u+B*v+C*w+D*f)+(u+v+w+f)) := by
    unfold proteger; grind
  rw [forma,forma] at obs
  have s := desdoblar r e (a+b+c+d) (A*a+B*b+C*c+D*d) l i hr he ⟨l1,l2⟩ ⟨i1,i2⟩
  have u := desdoblar r e (x+y+z+t) (A*x+B*y+C*z+D*t) k j hr he ⟨k1,k2⟩ ⟨j1,j2⟩
  dsimp only at s u
  rw [sums,obs] at s
  have z0 := (distancia m 0 A B C D (by decide)).mpr base
  exact z0 a b c d x y z t 0 0 ha hx (s.2.symm.trans u.2) (by decide) (by decide)
    (by decide) (by decide) (by rw [s.1.symm.trans u.1])

theorem doble_error : DosRuidos 255 1 1 3 1146 2307 443523 := by
  have h : Separa 255 1 0 127 256 49280 :=
    mascara_general (m:=255) (x:=127) (u:=127) (v:=-63) (by decide) (by decide) (by decide)
  exact proteger_suma h (r:=1) (e:=1) (by decide) (by decide)

theorem colision_49279 : ¬ Robusto 255 0 0 127 256 49279 := by
  intro h
  have w := h 0 1 192 0 192 0 0 1 0 0 (by unfold Caja MeasuredBlock.valid; decide)
    (by unfold Caja MeasuredBlock.valid; decide) (by decide) (by decide) (by decide)
    (by decide) (by decide) (by decide)
  omega

theorem coste_ocho_bits :
    bits (4*255+1)=10 ∧ 255*(127+256+49280)=12664065 ∧
    bits (12664065+1)=24 ∧ 10+24=34 ∧ 34>32 := by decide +kernel

end Vida
