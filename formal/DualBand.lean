import Ficha

/-!
Núcleo del certificado del mayor coeficiente con error en ambas medidas.
Se formalizan el criterio de diferencia y el empaquetado de tres capas.
El recuento de cada región y la búsqueda restante se comprueban aparte.
-/
namespace Vida.BandaDoble

/-- Una diferencia pequeña en ambas lecturas debe ser trivial. -/
theorem sin_colision {A B C D : Int} (h : DosRuidos 255 1 1 A B C D)
    (a b c d : Int)
    (rango : -255 ≤ a ∧ a ≤ 255 ∧ -255 ≤ b ∧ b ≤ 255 ∧
             -255 ≤ c ∧ c ≤ 255 ∧ -255 ≤ d ∧ d ≤ 255)
    (s : -2 ≤ a+b+c+d ∧ a+b+c+d ≤ 2)
    (z : -2 ≤ A*a+B*b+C*c+D*d ∧ A*a+B*b+C*c+D*d ≤ 2) :
    a = 0 ∧ b = 0 ∧ c = 0 ∧ d = 0 := by
  let l := a+b+c+d
  let k := A*a+B*b+C*c+D*d
  have split (x : Int) : max x 0 - max (-x) 0 = x := by omega
  have term (w x : Int) : w*max x 0 - w*max (-x) 0 = w*x := by
    rw [← Int.mul_sub,split]
  have u := term A a
  have v := term B b
  have w := term C c
  have y := term D d
  have out := h (max a 0) (max b 0) (max c 0) (max d 0)
    (max (-a) 0) (max (-b) 0) (max (-c) 0) (max (-d) 0)
    (-(l/2)) (l-l/2) (-(k/2)) (k-k/2)
    (by unfold Caja MeasuredBlock.valid; omega)
    (by unfold Caja MeasuredBlock.valid; omega)
    (by unfold l; omega) (by unfold l; omega) (by unfold l; omega) (by unfold l; omega)
    (by have := split a; have := split b; have := split c; have := split d; unfold l; omega)
    (by unfold k; omega) (by unfold k; omega) (by unfold k; omega) (by unfold k; omega)
    (by unfold k; omega)
  have := split a
  have := split b
  have := split c
  have := split d
  omega

theorem huecos {A B C D : Int} (h : DosRuidos 255 1 1 A B C D)
    (o : 0 ≤ A ∧ A ≤ B ∧ B ≤ C ∧ C ≤ D) :
    3 ≤ A ∧ A+3 ≤ B ∧ B+3 ≤ C ∧ C+3 ≤ D := by
  have s := sin_colision h
  refine ⟨?_,?_,?_,?_⟩
  · by_cases z : A ≤ 2
    · have := s 1 0 0 0 (by decide) (by decide) (by simp; omega)
      omega
    omega
  · by_cases z : B-A ≤ 2
    · have := s (-1) 1 0 0 (by decide) (by decide) (by simp; omega)
      omega
    omega
  · by_cases z : C-B ≤ 2
    · have := s 0 (-1) 1 0 (by decide) (by decide) (by simp; omega)
      omega
    omega
  · by_cases z : D-C ≤ 2
    · have := s 0 0 (-1) 1 (by decide) (by decide) (by simp; omega)
      omega
    omega

theorem acota {w k : Int} (hw : 0 < w) (hk : -256*w < w*k ∧ w*k < 256*w) :
    -255 ≤ k ∧ k ≤ 255 := by
  by_cases h : k ≤ -256
  · have t := Int.mul_le_mul_of_nonneg_left h (show 0 ≤ w by omega)
    rw [Int.mul_comm w (-256)] at t
    omega
  by_cases g : 256 ≤ k
  · have t := Int.mul_le_mul_of_nonneg_left g (show 0 ≤ w by omega)
    rw [Int.mul_comm w 256] at t
    omega
  omega

abbrev Punto := Int × Int × Int

def X (A p q : Int) (u : Punto) :=
  p*(2*u.1-255)+q*(2*u.2.1-255)+2*A*u.2.2

def Y (A p q w : Int) (u : Punto) :=
  (w-p)*(2*u.1-255)+(w-q)*(2*u.2.1-255)-2*(w+A)*u.2.2

def admisible (A p q w : Int) (u : Punto) :=
  0 ≤ u.1 ∧ u.1 ≤ 255 ∧ 0 ≤ u.2.1 ∧ u.2.1 ≤ 255 ∧
  -1 ≤ u.2.2 ∧ u.2.2 ≤ 1 ∧
  3-256*w ≤ X A p q u ∧ X A p q u ≤ 256*w-3 ∧
  3-256*w ≤ Y A p q w u ∧ Y A p q w u ≤ 256*w-3

def marca (A p q : Int) (z : Punto × Int) :=
  p*z.1.1+q*z.1.2.1+A*z.1.2.2+z.2

theorem identidad (A p q w h : Int) (z z' : Punto × Int)
    (e : marca A p q z - marca A p q z' = w*h) :
    let b := z.1.1-z'.1.1
    let c := z.1.2.1-z'.1.2.1
    let t := z.1.2.2-z'.1.2.2
    let r := z.2-z'.2
    X A p q z.1 - X A p q z'.1 = 2*(w*h-r) ∧
    Y A p q w z.1 - Y A p q w z'.1 = 2*(r-w*(t-b-c+h)) ∧
    A*(t-b-c+h)+(A+p)*b+(A+q)*c+(A+w)*(-h) = -r := by
  unfold marca at e
  dsimp only [X,Y]
  grind

/-- Tres posiciones por terna caben en un círculo de longitud w. -/
theorem empaque {A p q w : Int} {P : Punto → Prop} {n : Nat}
    (hw : 0 < w) (hs : DosRuidos 255 1 1 A (A+p) (A+q) (A+w))
    (cu : Cuenta P n) (shape : ∀ u, P u → admisible A p q w u) :
    (n:Int)*3 ≤ w := by
  have all : Cuenta (fun z : Punto × Int => P z.1 ∧ 0 ≤ z.2 ∧ z.2 ≤ 2) (n*3) :=
    producto cu (intervalo 0 2)
  suffices (↑(n*3) : Int) ≤ w by omega
  apply palomar all w hw (marca A p q)
  intro z z' hz hz' same
  let h := marca A p q z / w - marca A p q z' / w
  have eq : marca A p q z - marca A p q z' = w*h := by
    have s := Int.emod_add_mul_ediv (marca A p q z) w
    have t := Int.emod_add_mul_ediv (marca A p q z') w
    unfold h
    rw [Int.mul_sub]
    omega
  obtain ⟨ex,ey,ez⟩ := identidad A p q w h z z' eq
  have u := shape _ hz.1
  have v := shape _ hz'.1
  unfold admisible at u v
  have hh : -255 ≤ h ∧ h ≤ 255 := acota hw (by omega)
  have ha := acota (k:=z.1.2.2-z'.1.2.2-(z.1.1-z'.1.1)-(z.1.2.1-z'.1.2.1)+h)
    hw (by omega)
  have s := sin_colision hs _ (z.1.1-z'.1.1) (z.1.2.1-z'.1.2.1) (-h)
    ⟨ha.1,ha.2,by omega⟩
    (by omega) (by rw [ez]; omega)
  rw [s.1, s.2.1, s.2.2.1, s.2.2.2] at ez
  simp only [Int.mul_zero, Int.add_zero] at ez
  simp only [Prod.ext_iff]
  omega

abbrev Dos := Int × Int

def cortoX (a p : Int) (u : Dos) := p*(2*u.1-255)+2*a*u.2
def cortoY (a p q : Int) (u : Dos) := (q-p)*(2*u.1-255)-2*(q+a)*u.2

def corto (a p q : Int) (u : Dos) :=
  0 ≤ u.1 ∧ u.1 ≤ 255 ∧ -1 ≤ u.2 ∧ u.2 ≤ 1 ∧
  3-256*q ≤ cortoX a p u ∧ cortoX a p u ≤ 256*q-3 ∧
  3-256*q ≤ cortoY a p q u ∧ cortoY a p q u ≤ 256*q-3

def marcaCorta (a p : Int) (z : Dos × Int) := p*z.1.1+a*z.1.2+z.2

theorem identidad_corta (a p q h : Int) (z z' : Dos × Int)
    (he : marcaCorta a p z - marcaCorta a p z' = q*h) :
    let b := z.1.1-z'.1.1
    let t := z.1.2-z'.1.2
    let r := z.2-z'.2
    cortoX a p z.1 - cortoX a p z'.1 = 2*(q*h-r) ∧
    cortoY a p q z.1 - cortoY a p q z'.1 = 2*(r-q*(t-b+h)) ∧
    a*(t-b+h)+(a+p)*b+(a+q)*(-h) = -r := by
  unfold marcaCorta at he
  dsimp only [cortoX,cortoY]
  grind

/-- Mismo argumento en la sección de diferencia cero del cuarto píxel. -/
theorem empaque_corto {A p q D : Int} {P : Dos → Prop} {n : Nat}
    (hq : 0 < q) (hs : DosRuidos 255 1 1 A (A+p) (A+q) D)
    (cu : Cuenta P n) (shape : ∀ u, P u → corto A p q u) :
    (n:Int)*3 ≤ q := by
  have all : Cuenta (fun z : Dos × Int => P z.1 ∧ 0 ≤ z.2 ∧ z.2 ≤ 2) (n*3) :=
    producto cu (intervalo 0 2)
  suffices (↑(n*3) : Int) ≤ q by omega
  apply palomar all q hq (marcaCorta A p)
  intro z z' hz hz' same
  let h := marcaCorta A p z / q - marcaCorta A p z' / q
  have eq : marcaCorta A p z - marcaCorta A p z' = q*h := by
    have s := Int.emod_add_mul_ediv (marcaCorta A p z) q
    have t := Int.emod_add_mul_ediv (marcaCorta A p z') q
    unfold h
    rw [Int.mul_sub]
    omega
  obtain ⟨ex,ey,ez⟩ := identidad_corta A p q h z z' eq
  have u := shape _ hz.1
  have v := shape _ hz'.1
  unfold corto at u v
  have hh : -255 ≤ h ∧ h ≤ 255 := acota hq (by omega)
  have ha := acota (k:=z.1.2-z'.1.2-(z.1.1-z'.1.1)+h) hq (by omega)
  have s := sin_colision hs _ (z.1.1-z'.1.1) (-h) 0
    ⟨ha.1,ha.2,by omega⟩ (by omega) (by rw [Int.mul_zero, Int.add_zero, ez]; omega)
  rw [s.1, s.2.1, s.2.2.1] at ez
  simp only [Int.mul_zero, Int.add_zero] at ez
  simp only [Prod.ext_iff]
  omega

def base (u : Dos) := 0 ≤ u.1 ∧ 0 ≤ u.2 ∧ u.1+u.2 ≤ 255

set_option maxRecDepth 2048 in
theorem triangular : Cuenta base 32896 := by
  have size : suma (fun i => 256-i) 256 = 32896 := by decide +kernel
  rw [← size]
  apply particion (fun u => u.1.toNat)
  · intro i hi
    have z := intervalo 0 (255-i)
    rw [show ((255-(i:Int))-0+1).toNat=256-i by omega] at z
    apply transportar z (fun u => ((i:Int),u)) Prod.snd
    · intro v hv
      refine ⟨?_, rfl⟩
      unfold base
      dsimp only
      omega
    · rintro ⟨b,c⟩ h
      unfold base at h
      simp only [Prod.mk.injEq] at *
      exact ⟨by omega,by omega,trivial⟩
  · intro u h
    unfold base at h
    omega

theorem tres {A B C D : Int} (h : DosRuidos 255 1 1 A B C D) (o : A ≤ B ∧ B ≤ C) :
    387 ≤ C-A := by
  let k := 255*(C-A)+3
  let g := fun z : Dos × Int => (B-A)*z.1.1+(C-A)*z.1.2+z.2
  have bound (z : Dos × Int) (hz : base z.1 ∧ 0 ≤ z.2 ∧ z.2 ≤ 2) :
      0 ≤ g z ∧ g z < k := by
    unfold base at hz
    have p := Int.mul_nonneg (show 0 ≤ B-A by omega) hz.1.1
    have q := Int.mul_nonneg (show 0 ≤ C-A by omega) hz.1.2.1
    have r := Int.mul_le_mul_of_nonneg_right (show B-A ≤ C-A by omega) hz.1.1
    have t := Int.mul_le_mul_of_nonneg_left hz.1.2.2 (show 0 ≤ C-A by omega)
    rw [Int.mul_add, Int.mul_comm (C-A) 255] at t
    unfold g k
    omega
  have card : Cuenta (fun z : Dos × Int => base z.1 ∧ 0 ≤ z.2 ∧ z.2 ≤ 2) (32896*3) :=
    producto triangular (intervalo 0 2)
  suffices (↑(32896*3 : Nat) : Int) ≤ k by unfold k at this; omega
  apply palomar card k (by unfold k; omega) g
  intro z z' hz hz' e
  rw [Int.emod_eq_of_lt (bound z hz).1 (bound z hz).2,
      Int.emod_eq_of_lt (bound z' hz').1 (bound z' hz').2] at e
  unfold g at e
  let b := z.1.1-z'.1.1
  let c := z.1.2-z'.1.2
  have eq : A*(-b-c)+B*b+C*c+D*0 = z'.2-z.2 := by unfold b c; grind
  unfold base at hz hz'
  have r := sin_colision h (-b-c) b c 0 (by unfold b c; omega)
    (by omega) (by rw [eq]; omega)
  rw [r.1,r.2.1,r.2.2.1] at eq
  simp only [Int.mul_zero, Int.add_zero] at eq
  simp only [Prod.ext_iff]
  unfold b c at r
  omega

theorem gira {A B C D : Int} (h : DosRuidos 255 1 1 A B C D) :
    DosRuidos 255 1 1 B C D A := by
  intro a b c d u v w z l k i j x y l1 l2 k1 k2 s i1 i2 j1 j2 r
  have ans := h d a b c z u v w l k i j
    (by unfold Caja MeasuredBlock.valid at *; omega)
    (by unfold Caja MeasuredBlock.valid at *; omega)
    l1 l2 k1 k2 (by omega) i1 i2 j1 j2 (by omega)
  omega

theorem tres_lados {A B C D : Int} (h : DosRuidos 255 1 1 A B C D)
    (o : A ≤ B ∧ B ≤ C ∧ C ≤ D) : 387 ≤ C-A ∧ 387 ≤ D-B :=
  ⟨tres h ⟨o.1,o.2.1⟩,tres (gira h) o.2⟩

theorem bajar_uno : ¬ DosRuidos 255 1 1 3 1146 2307 443522 := by
  intro h
  have := sin_colision h 190 (-1) (-192) 1 (by decide) (by decide) (by decide)
  omega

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
