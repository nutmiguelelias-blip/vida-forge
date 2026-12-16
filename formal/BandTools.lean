import DualBand

/-!
Herramientas para comprobar las regiones de la proyección modular.
Las filas son intervalos enteros cerrados que pueden estar vacíos.
-/
namespace Vida.BandaDoble

abbrev Lim := Int → Int
def fila3 (l h : Lim) (t : Int) (z : Punto) :=
  0 ≤ z.1 ∧ z.1 ≤ 255 ∧ l z.1 ≤ z.2.1 ∧ z.2.1 ≤ h z.1 ∧ z.2.2 = t
def area (l h : Lim) := suma (fun i : Nat => (h i-l i+1).toNat) 256

theorem contar (l h : Lim) (t : Int) : Cuenta (fila3 l h t) (area l h) := by
  unfold area
  apply particion (fun u => u.1.toNat)
  · intro i hi
    apply transportar (intervalo (l i) (h i)) (fun j => ((i:Int),j,t)) (fun z => z.2.1)
    · intro j hj
      refine ⟨?_,rfl⟩
      simp only [fila3] at *
      exact ⟨⟨by omega,by omega,hj.1,hj.2,trivial⟩,by omega⟩
    · rintro ⟨b,c,d⟩ hz
      simp only [fila3] at hz
      have v : (i:Int)=b := by omega
      dsimp only
      rw [v,hz.1.2.2.2.2]
      exact ⟨⟨hz.1.2.2.1,hz.1.2.2.2.1⟩,rfl⟩
  · intro u hu
    unfold fila3 at hu
    omega

def giro (z : Punto) : Punto := (255-z.1,255-z.2.1,-z.2.2)

theorem vuelta (z : Punto) : giro (giro z) = z := by
  rcases z with ⟨b,c,d⟩
  simp [giro] <;> omega

theorem reflejo {A p q w : Int} {z : Punto} (H : admisible A p q w z) :
    admisible A p q w (giro z) := by
  have a : X A p q (giro z) = -X A p q z := by simp only [X,giro]; grind
  have b : Y A p q w (giro z) = -Y A p q w z := by simp only [Y,giro]; grind
  unfold admisible at *
  rw [a,b]
  dsimp only [giro]
  omega

def Dentro (A p q w : Int) (l h : Lim) (t : Int) :=
  ∀ z, fila3 l h t z → admisible A p q w z

theorem capas {A p q w t : Int} {l h a b : Lim}
    (hw : 0 < w) (hs : DosRuidos 255 1 1 A (A+p) (A+q) (A+w))
    (ht : t ≠ 0)
    (mid : Dentro A p q w l h 0)
    (side : Dentro A p q w a b t) :
    ((↑(area l h) : Int) + 2*(area a b : Int))*3 ≤ w := by
  let rev (z : Punto) := fila3 a b t (giro z)
  have third : Cuenta rev (area a b) := by
    apply transportar (contar a b t) giro giro
    · intro x hx
      exact ⟨by unfold rev; rw [vuelta]; exact hx, vuelta x⟩
    · exact fun y hy => ⟨hy,vuelta y⟩
  have sides := unir (contar a b t) third (by
    intro z hz gz
    unfold rev at gz
    simp only [fila3,giro] at hz gz
    omega)
  have whole := unir (contar l h 0) sides (by
    intro z hz gz
    simp only [rev,fila3,giro] at hz gz
    omega)
  have out := empaque hw hs whole (by
    intro z hz
    rcases hz with u | (v | r)
    · exact mid z u
    · exact side z v
    · have := reflejo (side (giro z) r)
      rw [vuelta] at this
      exact this)
  omega

/-- Optimizar en dos coordenadas con un tope en la suma. -/
theorem extremo {p q u v s k : Int} (hp : 0 ≤ p) (hq : p ≤ q)
    (h : u+v ≤ s) (b : v ≤ k) : p*u+q*v ≤ p*(s-k)+q*k := by
  have a := Int.mul_le_mul_of_nonneg_left h hp
  have z := Int.mul_le_mul_of_nonneg_left b (show 0 ≤ q-p by omega)
  rw [Int.mul_add] at a
  rw [Int.sub_mul,Int.sub_mul] at z
  rw [Int.mul_sub]
  omega

theorem caja {A p q w : Int} {z : Punto}
    (l r u v : Int)
    (hy : 0 ≤ p ∧ p ≤ q ∧ q ≤ w)
    (hr : 0 ≤ z.1 ∧ z.1 ≤ 255 ∧ 0 ≤ z.2.1 ∧ z.2.1 ≤ 255 ∧
          -1 ≤ z.2.2 ∧ z.2.2 ≤ 1)
    (hb : -u ≤ 2*z.1-255 ∧ 2*z.1-255 ≤ u ∧
          -v ≤ 2*z.2.1-255 ∧ 2*z.2.1-255 ≤ v ∧
          -l ≤ (2*z.1-255)+(2*z.2.1-255) ∧ (2*z.1-255)+(2*z.2.1-255) ≤ r)
    (hx₁ : p*(r-v)+q*v+2*A*z.2.2 ≤ 256*w-3)
    (hx₂ : p*(l-v)+q*v-2*A*z.2.2 ≤ 256*w-3)
    (hy₁ : (w-q)*(r-u)+(w-p)*u-2*(w+A)*z.2.2 ≤ 256*w-3)
    (hy₂ : (w-q)*(l-u)+(w-p)*u+2*(w+A)*z.2.2 ≤ 256*w-3) :
    admisible A p q w z := by
  let U := 2*z.1-255
  let V := 2*z.2.1-255
  have a := extremo (p:=p) (q:=q) (u:=U) (v:=V) (s:=r) (k:=v)
      hy.1 hy.2.1 (by unfold U V; omega) (by unfold V; omega)
  have b := extremo (p:=p) (q:=q) (u:=-U) (v:=-V) (s:=l) (k:=v)
      hy.1 hy.2.1 (by unfold U V; omega) (by unfold V; omega)
  have c := extremo (p:=w-q) (q:=w-p) (u:=V) (v:=U) (s:=r) (k:=u)
      (by omega) (by omega) (by unfold U V; omega) (by unfold U; omega)
  have d := extremo (p:=w-q) (q:=w-p) (u:=-V) (v:=-U) (s:=l) (k:=u)
      (by omega) (by omega) (by unfold U V; omega) (by unfold U; omega)
  simp only [Int.mul_neg] at b d
  unfold U V at a b c d
  unfold admisible X Y
  omega

theorem franja (A p q w u v t : Int)
    (hp : 0 ≤ p ∧ p ≤ 3479 ∧ p ≤ q ∧ q ≤ w ∧ w ≤ 2*q)
    (hw : 420750 ≤ w ∧ 0 ≤ A ∧ A+w ≤ 443522)
    (hu : u ≤ 249 ∧ v ≤ 249 ∧ 2*u+v ≤ 500)
    (ht : t ≤ 1 ∧ -1 ≤ t ∧ -249 ≤ u) :
    p*u+q*v+2*A*t ≤ 256*w-3 ∧
    (w-p)*u+(w-q)*v-2*(w+A)*t ≤ 256*w-3 := by
  have pu := Int.mul_le_mul_of_nonneg_left hu.1 hp.1
  have qv := Int.mul_le_mul_of_nonneg_left hu.2.1 (show 0 ≤ q by omega)
  have up := Int.mul_le_mul_of_nonneg_left ht.1 (show 0 ≤ 2*A by omega)
  have pn := Int.mul_le_mul_of_nonneg_left ht.2.2 hp.1
  have down := Int.mul_le_mul_of_nonneg_left ht.2.1 (show 0 ≤ 2*(w+A) by omega)
  have iv := Int.mul_le_mul_of_nonneg_left hu.2.2 (show 0 ≤ w-q by omega)
  have iu := Int.mul_le_mul_of_nonneg_left hu.1 (show 0 ≤ 2*q-w by omega)
  have z : (w-q)*(2*u+v)+(2*q-w)*u=w*u+(w-q)*v := by grind
  rw [Int.sub_mul w p u]
  omega

end Vida.BandaDoble
