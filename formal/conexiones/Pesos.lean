import Picos
namespace Vida

-- Se mira la diferencia entre dos bloques admisibles de igual suma.
def Diferencia (m a b c d : Int) : Prop :=
  -m ≤ a ∧ a ≤ m ∧ -m ≤ b ∧ b ≤ m ∧ -m ≤ c ∧ c ≤ m ∧ -m ≤ d ∧ d ≤ m ∧
  a+b+c+d=0 ∧ (a ≠ 0 ∨ b ≠ 0 ∨ c ≠ 0 ∨ d ≠ 0)

def Separa (m g A B C D : Int) :=
  ∀ a b c d, Diferencia m a b c d →
    A*a+B*b+C*c+D*d ≤ -g ∨ g ≤ A*a+B*b+C*c+D*d

def Caja (m a b c d : Int) :=
  MeasuredBlock.valid m a b c d

def Robusto (m e A B C D : Int) :=
  ∀ a b c d x y z t i j : Int, Caja m a b c d → Caja m x y z t →
    a+b+c+d=x+y+z+t → -e ≤ i → i ≤ e → -e ≤ j → j ≤ e →
    A*a+B*b+C*c+D*d+i=A*x+B*y+C*z+D*t+j → a=x ∧ b=y ∧ c=z ∧ d=t

theorem distancia (m e A B C D : Int) (_he : 0 ≤ e) :
    Robusto m e A B C D ↔ Separa m (2*e+1) A B C D := by
  constructor
  · intro h a b c d hd
    let v := A*a+B*b+C*c+D*d
    by_cases hg : v ≤ -(2*e+1) ∨ 2*e+1 ≤ v
    · exact hg
    exfalso
    let i := -(v/2)
    let j := v+i
    have eq (w x : Int) : w*x = w*max x 0 - w*max (-x) 0 := by
      rw [← Int.mul_sub,show max x 0 - max (-x) 0 = x by omega]
    unfold Diferencia at hd
    have hv : A*max a 0 + B*max b 0 + C*max c 0 + D*max d 0 + i =
              A*max (-a) 0+B*max (-b) 0+C*max (-c) 0+D*max (-d) 0+j := by
      unfold j v
      rw [eq A a,eq B b,eq C c,eq D d]
      omega
    have hi : -e ≤ i ∧ i ≤ e ∧ -e ≤ j ∧ j ≤ e := by unfold j i; omega
    have := h _ _ _ _ _ _ _ _ i j (by unfold Caja MeasuredBlock.valid; omega)
      (by unfold Caja MeasuredBlock.valid; omega) (by omega) hi.1 hi.2.1 hi.2.2.1 hi.2.2.2 hv
    omega
  · intro h a b c d x y z t i j h₁ h₂ hs hi hi' hj hj' heq
    by_cases hv : a=x ∧ b=y ∧ c=z ∧ d=t
    · exact hv
    unfold Caja MeasuredBlock.valid at h₁ h₂
    have hd := h (a-x) (b-y) (c-z) (d-t) (by unfold Diferencia; omega)
    simp only [Int.mul_sub] at hd
    omega

theorem perm12 {m g A B C D} (h : Separa m g A B C D) : Separa m g B A C D := by
  intro a b c d hd
  unfold Diferencia at hd
  have := h b a c d (by unfold Diferencia; omega)
  omega
theorem perm23 {m g A B C D} (h : Separa m g A B C D) : Separa m g A C B D := by
  intro a b c d hd
  unfold Diferencia at hd
  have := h a c b d (by unfold Diferencia; omega)
  omega
theorem perm34 {m g A B C D} (h : Separa m g A B C D) : Separa m g A B D C := by
  intro a b c d hd
  unfold Diferencia at hd
  have := h a b d c (by unfold Diferencia; omega)
  omega

theorem ordenar {m g A B C D W : Int} (h : Separa m g A B C D)
    (bd : 0 ≤ A ∧ A ≤ W ∧ 0 ≤ B ∧ B ≤ W ∧ 0 ≤ C ∧ C ≤ W ∧ 0 ≤ D ∧ D ≤ W) :
    ∃ w x y z, 0 ≤ w ∧ w ≤ x ∧ x ≤ y ∧ y ≤ z ∧ z ≤ W ∧ Separa m g w x y z := by
  have s1 {a b c d} (t : Separa m g a b c d) : Separa m g (min a b) (max a b) c d := by
    by_cases e : a ≤ b
    · simpa [Int.min_eq_left e,Int.max_eq_right e] using t
    · simpa [Int.min_eq_right (Int.le_of_not_le e),Int.max_eq_left (Int.le_of_not_le e)] using perm12 t
  have s2 {a b c d} (t : Separa m g a b c d) : Separa m g a (min b c) (max b c) d := by
    by_cases e : b ≤ c
    · simpa [Int.min_eq_left e,Int.max_eq_right e] using t
    · simpa [Int.min_eq_right (Int.le_of_not_le e),Int.max_eq_left (Int.le_of_not_le e)] using perm23 t
  have s3 {a b c d} (t : Separa m g a b c d) : Separa m g a b (min c d) (max c d) := by
    by_cases e : c ≤ d
    · simpa [Int.min_eq_left e,Int.max_eq_right e] using t
    · simpa [Int.min_eq_right (Int.le_of_not_le e),Int.max_eq_left (Int.le_of_not_le e)] using perm34 t
  have hs := s2 (s3 (s1 (s2 (s3 (s2 (s1 h))))))
  refine ⟨_,_,_,_,?_,?_,?_,?_,?_,hs⟩ <;> omega

theorem saltos {m g w x y z : Int} (h : Separa m g w x y z)
    (hm : 1 ≤ m) (hg : 1 ≤ g) (ord : w ≤ x ∧ x ≤ y ∧ y ≤ z) :
    w+g ≤ x ∧ x+g ≤ y ∧ y+g ≤ z ∧ 4*g ≤ z-w := by
  have hx := h (-1) 1 0 0 (by unfold Diferencia; omega)
  have hy := h 0 (-1) 1 0 (by unfold Diferencia; omega)
  have hz := h 0 0 (-1) 1 (by unfold Diferencia; omega)
  have hp := h 1 (-1) (-1) 1 (by unfold Diferencia; omega)
  simp at hx hy hz hp
  omega

theorem amplificar {m A B C D g : Int} (h : Separa m 1 A B C D) (hg : 0 < g) :
    Separa m g (g*A) (g*B) (g*C) (g*D) := by
  intro a b c d hd
  simp only [Int.mul_assoc,← Int.mul_add]
  rcases h a b c d hd with l|r
  · left; simpa using Int.mul_le_mul_of_nonneg_left l (Int.le_of_lt hg)
  · right; simpa using Int.mul_le_mul_of_nonneg_left r (Int.le_of_lt hg)

theorem binario_optimo (e : Int) (he : 0 ≤ e) :
    Robusto 1 e 0 (2*e+1) (2*(2*e+1)) (4*(2*e+1)) ∧
    ∀ A B C D W : Int, Robusto 1 e A B C D →
    0 ≤ A ∧ A ≤ W ∧ 0 ≤ B ∧ B ≤ W ∧ 0 ≤ C ∧ C ≤ W ∧ 0 ≤ D ∧ D ≤ W → 4*(2*e+1) ≤ W := by
  constructor
  · apply (distancia _ _ _ _ _ _ he).mpr
    have h : Separa 1 1 0 1 2 4 := by
      intro a b c d h
      unfold Diferencia at h
      omega
    simpa [Int.mul_comm] using amplificar h (show 0 < 2*e+1 by omega)
  · intro A B C D W h bd
    obtain ⟨w,x,y,z,hw,hx,hy,hz,hw',hs⟩ := ordenar ((distancia _ _ _ _ _ _ he).mp h) bd
    have := saltos hs (by decide) (by omega) ⟨hx,hy,hz⟩
    omega

-- La fórmula se prueba en diferencias. Al restar la suma exacta, los
-- términos menores del último dígito se acotan por m² + m.
theorem familia (m : Int) (hm : 1 ≤ m) : Separa m 1 0 1 (m+1) (m*m+m+2) := by
  intro a b c d h
  unfold Diferencia at h
  have mx := Int.mul_le_mul_of_nonneg_left h.2.2.2.2.2.1 (show 0 ≤ m by omega)
  have mn := Int.mul_le_mul_of_nonneg_left h.2.2.2.2.1 (show 0 ≤ m by omega)
  rw [Int.mul_neg] at mn
  have pos : 0 ≤ m*m+m+1 := by have := Int.mul_nonneg (show 0 ≤ m by omega) (show 0 ≤ m by omega); omega
  have idd : 0*a+1*b+(m+1)*c+(m*m+m+2)*d = m*c-a+(m*m+m+1)*d := by
    simp only [Int.add_mul,Int.one_mul,Int.zero_mul]
    omega
  rw [idd]
  by_cases dp : 1 ≤ d
  · have := Int.mul_le_mul_of_nonneg_left dp pos
    rw [Int.mul_one] at this
    omega
  by_cases dn : d ≤ -1
  · have := Int.mul_le_mul_of_nonneg_left dn pos
    simp only [Int.mul_neg,Int.mul_one] at this
    omega
  have dz : d = 0 := by omega
  subst d
  simp only [Int.mul_zero]
  by_cases cp : 1 ≤ c
  · have := Int.mul_le_mul_of_nonneg_left cp (show 0 ≤ m by omega)
    rw [Int.mul_one] at this
    omega
  by_cases cn : c ≤ -1
  · have := Int.mul_le_mul_of_nonneg_left cn (show 0 ≤ m by omega)
    simp only [Int.mul_neg,Int.mul_one] at this
    omega
  have cz : c = 0 := by omega
  subst c
  simp only [Int.mul_zero]
  omega

theorem siete_posible : Separa 7 1 0 3 8 52 := by
  intro a b c d h
  unfold Diferencia at h
  by_cases e : 3*b+8*c+52*d=0
  · let u := -(b + 2*c + 13*d)
    have hb : b=4*u := by unfold u; omega
    have p : u = 0 ∨ u = 1 ∨ u = -1 := by omega
    rcases p with p|p|p <;> omega
  · omega

end Vida
