import Rectangulo
namespace Vida

theorem determinante {m : Nat} {p q w n u v a b : Int}
    (hm : m ≥ 1) (hp : 0 < p) (hq : 0 < q) (wp : p < w) (wq : q < w)
    (sep : Separa m 1 0 p q w) (hu : n*p-u*q=a*w) (hv : n*q-v*p=b*w)
    (hd : -(cota m:Int) < n*n-u*v-w ∧ n*n-u*v-w < cota m) :
    n*n-u*v=w := by
  let D := n*n-u*v-w
  have e1 : p*D=(n*a+u*b-p)*w := by
    have := congrArg (fun j => n*j) hu
    have := congrArg (fun j => u*j) hv
    unfold D; grind
  have e2 : q*D=(n*b+v*a-q)*w := by
    have := congrArg (fun j => n*j) hv
    have := congrArg (fun j => v*j) hu
    unfold D; grind
  by_cases h : 0 < D
  · have := sin_reescala hm hp hq wp wq sep h e1 e2
    unfold D at this; omega
  by_cases hl : 0 < -D
  · have := sin_reescala hm hp hq wp wq sep hl
      (show p*(-D) = -(n*a+u*b-p)*w by rw [Int.mul_neg,e1,Int.neg_mul])
      (show q*(-D) = -(n*b+v*a-q)*w by rw [Int.mul_neg,e2,Int.neg_mul])
    unfold D at this; omega
  unfold D at h hl
  omega

theorem equilibra {k u v : Int} (hk : 3 ≤ k) (hu : 0 ≤ u) (hv : 0 ≤ v)
    (prod : k*k-k-1 ≤ u*v) (suma : u+v ≤ 2*k-1) :
    (u=k-1 ∧ v=k) ∨ (u=k ∧ v=k-1) := by
  by_cases h : u+v ≤ 2*k-2
  · have h1 := Int.mul_le_mul_of_nonneg_right h (show 0 ≤ u+v by omega)
    have h2 := Int.mul_le_mul_of_nonneg_left h (show 0 ≤ 2*k-2 by omega)
    have h3 : 0 ≤ (u-v)*(u-v) := by
      by_cases h' : u ≤ v
      · have := Int.mul_nonneg (show 0 ≤ v-u by omega) (show 0 ≤ v-u by omega)
        rw [show (u-v)*(u-v)=(v-u)*(v-u) by grind]
        assumption
      exact Int.mul_nonneg (by omega) (by omega)
    have e : (u+v)*(u+v) - (u-v)*(u-v) = 4*(u*v) := by grind
    have e' : (2*k-2)*(2*k-2) = 4*(k*k)-8*k+4 := by grind
    omega
  have ev : v = 2*k-1-u := by omega
  have e : (u-k)*(u-k+1) = k*k-k-u*v := by rw [ev]; grind
  by_cases h1 : u-k ≥ 1
  · have l := Int.mul_le_mul_of_nonneg_right (show 1 ≤ u-k by omega) (show 0 ≤ u-k+1 by omega)
    rw [Int.one_mul] at l
    omega
  by_cases h2 : u-k ≤ -2
  · have l := Int.mul_le_mul_of_nonneg_left (show 1 ≤ k-u-1 by omega) (show 0 ≤ k-u by omega)
    rw [Int.mul_one,show (k-u)*(k-u-1)=(u-k)*(u-k+1) by grind] at l
    omega
  omega

theorem incompatible {j k p q w a : Int}
    (hk : 3 ≤ k) (odd : k=2*j+1) (hw : w=3*(k*k)+k)
    (hp : 0 < p) (hq : 0 < q)
    (first : 2*k*p-(k-1)*q=a*w)
    (total : k*p+(k+1)*q=w)
    (sep : Separa (2*k-1) 1 0 p q w) : False := by
  have wpos : w ≠ 0 := by have := Int.mul_nonneg (show 0 ≤ k by omega) (show 0 ≤ k by omega); omega
  have ep : p = k-1+(k+1)*a := by
    apply Int.eq_of_mul_eq_mul_right wpos
    have e1 := congrArg (fun z => (k+1)*z) first
    have e2 := congrArg (fun z => (k-1)*z) total
    have e3 := congrArg (fun z => p*z) hw
    grind
  have eq : q = 2*k-k*a := by
    apply Int.eq_of_mul_eq_mul_right wpos
    have e1 := congrArg (fun z => k*z) first
    have e2 := congrArg (fun z => 2*k*z) total
    have e3 := congrArg (fun z => q*z) hw
    grind
  have h0 : 0 ≤ a := by
    by_cases h : a ≤ -1
    · have e := Int.mul_le_mul_of_nonneg_left h (show 0 ≤ k+1 by omega)
      simp only [Int.mul_neg,Int.mul_one] at e
      omega
    omega
  have h1 : a ≤ 1 := by
    by_cases h : 2 ≤ a
    · have e := Int.mul_le_mul_of_nonneg_left h (show 0 ≤ k by omega)
      rw [Int.mul_comm k 2] at e
      omega
    omega
  rcases (show a=0 ∨ a=1 by omega) with h|h
  · rw [h,Int.mul_zero] at ep eq
    have x := sep (j-k) k (-j) 0 (by unfold Diferencia; omega)
    have e : 0*(j-k)+p*k+q*(-j)+w*0=0 := by rw [ep,eq,odd]; grind
    omega
  · rw [h,Int.mul_one] at ep eq
    have x := sep 1 1 (-2) 0 (by unfold Diferencia; omega)
    omega

theorem reflejar {m p q w : Int} (h : Separa m 1 0 p q w) :
    Separa m 1 0 (w-p) (w-q) w := by
  intro a b c d hd
  unfold Diferencia at hd
  have v := h d b c a (by unfold Diferencia; omega)
  have e : 0*a+(w-p)*b+(w-q)*c+w*d= -(0*d+p*b+q*c+w*a) := by
    rw [show a= -b-c-d by omega]
    grind
  rw [e]
  omega
end Vida
