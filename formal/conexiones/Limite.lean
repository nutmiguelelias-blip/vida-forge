import Banda
namespace Vida

theorem cota_lineal {m g x y z b c : Int}
    (h : 1 ≤ m ∧ 1 ≤ g ∧ g ≤ x ∧ g ≤ y ∧ x+g ≤ z ∧ y+g ≤ z)
    (bc : b ≤ m ∧ c ≤ m ∧ b+c ≤ m+1) :
    x*b+y*c ≤ z*(m+1)-g := by
  have k (u v : Int) (hu : g ≤ u) (hu' : u+g ≤ z) :
      u*v ≤ (z-g)*max v 0 := by
    have a := Int.mul_le_mul_of_nonneg_left (show v ≤ max v 0 by omega) (show 0 ≤ u by omega)
    have d := Int.mul_le_mul_of_nonneg_right (show u ≤ z-g by omega) (show 0 ≤ max v 0 by omega)
    omega
  have p := k x b (by omega) (by omega)
  have q := k y c (by omega) (by omega)
  have w := Int.mul_le_mul_of_nonneg_left (show max b 0 + max c 0 ≤ m+1 by omega)
    (show 0 ≤ z-g by omega)
  have v := Int.mul_nonneg (show 0 ≤ g by omega) (show 0 ≤ m by omega)
  rw [Int.mul_add,Int.sub_mul z g (m+1),Int.mul_add g,Int.mul_one] at w
  omega

theorem dentro {m g x y z b c d r : Int}
    (h : 1 ≤ m ∧ 1 ≤ g ∧ g ≤ x ∧ g ≤ y ∧ x+g ≤ z ∧ y+g ≤ z)
    (bc : -m ≤ b ∧ b ≤ m ∧ -m ≤ c ∧ c ≤ m ∧ -(m+1) ≤ b+c ∧ b+c ≤ m+1)
    (hr : -g < r ∧ r < g) (eq : x*b+y*c+z*d+r=0) : -m ≤ d ∧ d ≤ m := by
  have p := cota_lineal h (b:=b) (c:=c) (by omega)
  have n := cota_lineal h (b:=-b) (c:=-c) (by omega)
  simp only [Int.mul_neg] at n
  have z0 : 0 ≤ z := by omega
  constructor
  · by_cases k : d ≤ -(m+1)
    · have := Int.mul_le_mul_of_nonneg_left k z0
      rw [Int.mul_neg] at this
      omega
    omega
  · by_cases k : m+1 ≤ d
    · have := Int.mul_le_mul_of_nonneg_left k z0
      omega
    omega

-- Se empaquetan g puntos por posición. Una colisión módulo z produciría
-- dos originales distintos que el instrumento no podría separar.
theorem empaque {m g x y z : Int}
    (h : 1 ≤ m ∧ 1 ≤ g ∧ g ≤ x ∧ g ≤ y ∧ x+g ≤ z ∧ y+g ≤ z)
    (hs : Separa m g 0 x y z)
    (b c d r : Int)
    (bc : -m ≤ b ∧ b ≤ m ∧ -m ≤ c ∧ c ≤ m ∧ -(m+1) ≤ b+c ∧ b+c ≤ m+1)
    (hr : -g < r ∧ r < g) (eq : x*b+y*c+z*d+r=0) :
    b=0 ∧ c=0 ∧ r=0 := by
  have hd := dentro h bc hr eq
  let a := -b-c-d
  have ha := dentro (m:=m) (g:=g) (x:=z-x) (y:=z-y) (z:=z) (b:=b) (c:=c)
    (d:=a) (r:=-r) (by omega) bc (by omega) (by
      unfold a
      rw [Int.sub_mul,Int.sub_mul,Int.mul_sub,Int.mul_sub,Int.mul_neg]; omega)
  by_cases u : b=0 ∧ c=0 ∧ d=0
  · simp [u.1,u.2.1,u.2.2] at eq
    exact ⟨u.1,u.2.1,eq⟩
  have v := hs a b c d (by unfold Diferencia; unfold a; omega)
  rw [Int.zero_mul] at v
  omega

theorem palomar {X : Type} {P : X → Prop} {n : Nat} (cu : Cuenta P n)
    (w : Int) (hw : 0 < w) (f : X → Int)
    (h : ∀ u v, P u → P v → f u % w = f v % w → u = v) : (n:Int) ≤ w := by
  obtain ⟨e,d,_,back⟩ := cu
  suffices n ≤ w.toNat by omega
  apply MeasuredBlock.capacity _ _ (fun i => (f (d i) % w).toNat)
  · intro i _
    have := Int.emod_lt_of_pos (f (d i)) hw
    omega
  · intro i j hi hj he
    have q := back i hi
    have r := back j hj
    have ai := Int.emod_nonneg (f (d i)) (by omega : w ≠ 0)
    have aj := Int.emod_nonneg (f (d j)) (by omega : w ≠ 0)
    have hv := h _ _ q.1 r.1 (by omega)
    exact q.2.symm.trans ((congrArg e hv).trans r.2)

theorem minimoSensor {m : Nat} {A B C D W g : Int} (hm : 1 ≤ m) (hg : 1 ≤ g)
    (bd : 0 ≤ A ∧ A ≤ W ∧ 0 ≤ B ∧ B ≤ W ∧ 0 ≤ C ∧ C ≤ W ∧ 0 ≤ D ∧ D ≤ W)
    (hs : Separa m g A B C D) : (cota m:Int) * g ≤ W := by
  obtain ⟨w,i,j,k,hw,hx,hy,hz,hw',h⟩ := ordenar hs bd
  have gaps := saltos h (by omega) hg ⟨hx,hy,hz⟩
  let x := i-w
  let y := j-w
  let z := k-w
  have sep : Separa m g 0 x y z := by
    intro a b c d t
    have v := h a b c d t
    have e := congrArg (fun r => w*r) t.2.2.2.2.2.2.2.2.1
    simp only [Int.mul_add,Int.mul_zero] at e
    simp only [x,y,z,Int.zero_mul,Int.sub_mul]
    omega
  have total := producto (bandaExacta m) (intervalo 0 (g-1))
  rw [show g-1-0+1=g by omega] at total
  let val := fun p : (Int × Int) × Int => x*p.1.1 + y*p.1.2 + p.2
  suffices (↑(cota m * g.toNat):Int) ≤ z by
    rw [Int.natCast_mul,Int.toNat_of_nonneg (by omega : 0 ≤ g)] at this
    unfold z at this
    omega
  apply palomar total z (by unfold z; omega) val
  rintro ⟨⟨u,v⟩,r⟩ ⟨⟨u',v'⟩,r'⟩ ⟨p,pr⟩ ⟨q,qr⟩ he
  unfold Banda at p q
  dsimp only [val] at he p q pr qr
  let a := x*u+y*v+r
  let b := x*u'+y*v'+r'
  have ea := Int.emod_add_mul_ediv a z
  have eb := Int.emod_add_mul_ediv b z
  have ee : x*(u-u') + y*(v-v') + z*(b/z-a/z)+(r-r')=0 := by
    rw [Int.mul_sub,Int.mul_sub,Int.mul_sub]
    unfold a b at *
    omega
  have hb := empaque (m:=m) (g:=g) (x:=x) (y:=y) (z:=z)
    (by unfold x y z; omega) sep _ _ _ _ (by omega) (by omega) ee
  simp only [Prod.mk.injEq]
  omega

end Vida
