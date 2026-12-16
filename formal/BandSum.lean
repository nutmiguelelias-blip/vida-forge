import BandMaximum

/-! Segunda reducción. Una vez demostrada la cota del peso máximo, queda
la búsqueda de la suma mínima. La cuarta diferencia aquí puede ser cero. -/
namespace Vida.BandaDoble
set_option maxHeartbeats 2000000
variable {A p q D : Int}

def nivel (l h t : Int) (u : Dos) := (l ≤ u.1 ∧ u.1 ≤ h) ∧ u.2=t

theorem cuenta_nivel (l h t : Int) : Cuenta (nivel l h t) (h-l+1).toNat := by
  have g := producto (intervalo l h) (unico t)
  rw [Nat.mul_one] at g
  exact g

def acceso (A p q l h t : Int) := ∀ z, nivel l h t z → corto A p q z

theorem tres_niveles {l h i j r s : Int}
    (hq : 0 < q) (hs : DosRuidos 255 1 1 A (A+p) (A+q) D)
    (izq : acceso A p q l h (-1))
    (mid : acceso A p q i j 0)
    (der : acceso A p q r s 1) :
    (↑((h-l+1).toNat+(j-i+1).toNat+(s-r+1).toNat) : Int)*3 ≤ q := by
  have two := unir (cuenta_nivel l h (-1)) (cuenta_nivel i j 0) (by
    intro z u v
    unfold nivel at *
    omega)
  have three := unir two (cuenta_nivel r s 1) (by
    intro z u v
    simp only [nivel] at u v
    omega)
  exact empaque_corto hq hs three (by
    intro z hz
    rcases hz with (x|x)|x
    · exact izq z x
    · exact mid z x
    · exact der z x)

theorem segmento {l h t : Int}
    (o : 0 ≤ p ∧ p ≤ q)
    (b : 0 ≤ l ∧ h ≤ 255 ∧ -1 ≤ t ∧ t ≤ 1)
    (x : 3-256*q ≤ p*(2*l-255)+2*A*t ∧ p*(2*h-255)+2*A*t ≤ 256*q-3)
    (y : 3-256*q ≤ (q-p)*(2*l-255)-2*(q+A)*t ∧ (q-p)*(2*h-255)-2*(q+A)*t ≤ 256*q-3) :
    acceso A p q l h t := by
  rintro ⟨u,v⟩ hu
  simp only [nivel] at hu
  have lo : 2*l-255 ≤ 2*u-255 := by omega
  have hi : 2*u-255 ≤ 2*h-255 := by omega
  have pl := Int.mul_le_mul_of_nonneg_left lo o.1
  have ph := Int.mul_le_mul_of_nonneg_left hi o.1
  have ql := Int.mul_le_mul_of_nonneg_left lo (show 0 ≤ q-p by omega)
  have qh := Int.mul_le_mul_of_nonneg_left hi (show 0 ≤ q-p by omega)
  have e := hu.2
  subst v
  simp only [corto,cortoX,cortoY]
  omega

def RestoSuma (A p q D : Int) :=
  2298 ≤ q ∧ q ≤ 3444 ∧ 3 ≤ p ∧ p+q ≤ 3447 ∧
  3 ≤ A ∧ A ≤ 385 ∧ 3*A+p+q ≤ 3456 ∧
  443523 ≤ D ∧ D ≤ 446979-3*A-p-q ∧
  255*(p+q)+2*A+2 < 2*(D-A)

theorem caja_suma {A B C D : Int} (h : DosRuidos 255 1 1 A B C D)
    (o : 0 ≤ A ∧ A ≤ B ∧ B ≤ C ∧ C ≤ D)
    (previo : 443523 ≤ D) (s : A+B+C+D ≤ 446979) :
    RestoSuma A (B-A) (C-A) D := by
  have g := huecos h o
  have r := tres_lados h o.2
  let p := B-A
  let q := C-A
  have hs : DosRuidos 255 1 1 A (A+p) (A+q) D := by
    rw [show A+p=B by unfold p; omega, show A+q=C by unfold q; omega]
    exact h
  have hq : 0 < q := by unfold q; omega
  have bounds : 3 ≤ A ∧ 3 ≤ p ∧ p+3 ≤ q ∧ 387 ≤ q ∧ 3*A+p+q ≤ 3456 := by
    unfold p q
    omega
  have u := tres_niveles (l:=4) (h:=251) (i:=4) (j:=251) (r:=4) (s:=251)
    hq hs (by apply segmento <;> omega) (by apply segmento <;> omega)
    (by apply segmento <;> omega)
  have h1 : 2232 ≤ q := by omega
  have v := tres_niveles (l:=0) (h:=254) (i:=0) (j:=255) (r:=1) (s:=255)
    hq hs (by apply segmento <;> omega) (by apply segmento <;> omega)
    (by apply segmento <;> omega)
  have h2 : 2298 ≤ q := by omega
  unfold q at h2
  unfold RestoSuma
  omega

/-- Para una diferencia no nula que ocasiona un empate basta estudiar
    la segunda caja con |d| de cero o uno. -/
theorem ultima_unidad {A p q D d v : Int}
    (h : RestoSuma A p q D)
    (b : -(255*(p+q)+2*A+2) ≤ v ∧ v ≤ 255*(p+q)+2*A+2)
    (e : (D-A)*d=v) : -1 ≤ d ∧ d ≤ 1 := by
  unfold RestoSuma at h
  have hw : 0 ≤ D-A := by omega
  by_cases l : d ≤ -2
  · have w := Int.mul_le_mul_of_nonneg_left l hw
    omega
  by_cases u : 2 ≤ d
  · have w := Int.mul_le_mul_of_nonneg_left u hw
    omega
  omega

end Vida.BandaDoble
