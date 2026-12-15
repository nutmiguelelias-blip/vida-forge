import Optimo
namespace Vida

-- La franja con una columna más exige al menos una colisión modular.
theorem fuerza {m : Nat} {w p q : Int}
    (hm : m ≥ 1) (hp : 0 < p) (hq : 0 < q) (wp : p < w) (wq : q < w)
    (sep : Separa m 1 0 p q w) (short : w < (cota m : Int) + m/2 + 1) :
    ∃ u t : Int, 0 ≤ u ∧ u ≤ m ∧ ((m:Int)+1)*p-u*q=t*w := by
  let l := m / 2
  let ext := fun z : Int × Int => z.1 = (m:Int)+1 ∧ 0 ≤ z.2 ∧ z.2 ≤ (l:Int)
  have extra : Cuenta ext (l+1) := by
    have h := intervalo 0 (l:Int)
    rw [show ((l:Int)-0+1).toNat = l+1 by omega] at h
    exact transportar h (fun j => ((m:Int)+1,j)) Prod.snd
      (fun i hi => ⟨⟨rfl,hi⟩,rfl⟩) (by rintro ⟨a,b⟩ ⟨e,hb⟩; exact ⟨hb,Prod.ext e.symm rfl⟩)
  have cnt := unir (bandaExacta m) extra (by
    rintro z ⟨h1,h2,_⟩ ⟨h3,_⟩; omega)
  let R := fun z : Int × Int => Banda m l z ∨ ext z
  let f := fun z : Int × Int => p*z.1+q*z.2
  have amb : ∃ x y, R x ∧ R y ∧ f x % w = f y % w ∧ x ≠ y := by
    apply Classical.byContradiction
    intro no
    have c := palomar cnt w (by omega) f (by
      intro x y hx hy he
      exact Classical.byContradiction (fun ne => no ⟨x,y,hx,hy,he,ne⟩))
    unfold l at c
    omega
  have box (z : Int × Int) (hz : R z) :
      0 ≤ z.1 ∧ z.1 ≤ (m:Int)+1 ∧ 0 ≤ z.2 ∧ z.2 ≤ m ∧ (l:Int) ≤ z.1+z.2 ∧
      z.1+z.2 ≤ (l:Int)+m+1 := by
    unfold R Banda ext l at hz
    unfold l
    omega
  have half (x y : Int × Int) (hx : R x) (hy : R y) (he : f x % w = f y % w)
      (ne : x ≠ y) (ord : x.1 ≥ y.1) :
      ∃ u t : Int, 0 ≤ u ∧ u ≤ m ∧ ((m:Int)+1)*p-u*q=t*w := by
    have a := box x hx
    have b := box y hy
    let t := f x / w - f y / w
    have eq : p*(x.1-y.1)+q*(x.2-y.2) + w*(-t) + 0 = 0 := by
      have a1 := Int.emod_add_mul_ediv (f x) w
      have b1 := Int.emod_add_mul_ediv (f y) w
      unfold t
      rw [Int.mul_sub,Int.mul_sub,Int.mul_neg,Int.mul_sub]
      unfold f at a1 b1 he ⊢
      omega
    by_cases hs : x.1-y.1 ≤ m
    · have z := empaque (m:=m) (g:=1) (x:=p) (y:=q) (z:=w) (by omega)
        sep _ _ _ _ (by omega) (by omega) eq
      exact False.elim (ne (Prod.ext (by omega) (by omega)))
    refine ⟨y.2-x.2,t,by omega,by omega,?_⟩
    rw [show x.1-y.1=(m:Int)+1 by omega] at eq
    grind
  obtain ⟨x,y,hx,hy,eq,ne⟩ := amb
  by_cases h : x.1 ≥ y.1
  · exact half x y hx hy eq ne h
  exact half y x hy hx eq.symm (Ne.symm ne) (by omega)

-- Un residuo no nulo del determinante permitiría reescalar todos los pesos.
theorem sin_reescala {m : Nat} {p q w r u v : Int} (hm : 1 ≤ m)
    (hp : 0 < p) (hq : 0 < q) (wp : p < w) (wq : q < w)
    (sep : Separa m 1 0 p q w) (hr : 0 < r)
    (eu : p*r=u*w) (ev : q*r=v*w) : (cota m:Int) ≤ r := by
  have w0 : 0 < w := by omega
  have bnd (z l : Int) (e : z*r=l*w) (l0 : 0 < z) (hi : z < w) : 0 ≤ l ∧ l ≤ r := by
    have a := Int.mul_pos l0 hr
    have b := Int.mul_lt_mul_of_pos_right hi hr
    rw [e,Int.mul_comm w r] at b
    rw [e] at a
    constructor
    · by_cases h : l < 0
      · have he := Int.mul_lt_mul_of_pos_right h w0
        rw [Int.zero_mul] at he
        omega
      omega
    · exact Int.le_of_lt ((Int.mul_lt_mul_right w0).mp b)
  have bu := bnd p u eu hp wp
  have bv := bnd q v ev hq wq
  suffices h : Separa m 1 0 u v r by
    have := minimoSensor hm (by decide : (1:Int) ≤ 1)
      (show 0 ≤ (0:Int) ∧ 0 ≤ r ∧ 0 ≤ u ∧ u ≤ r ∧ 0 ≤ v ∧ v ≤ r ∧ 0 ≤ r ∧ r ≤ r by omega) h
    omega
  intro a b c d h
  have t := sep a b c d h
  by_cases hz : 0*a+u*b+v*c+r*d=0
  · have e : (0*a+p*b+q*c+w*d)*r = 0 := by
      have e1 := congrArg (fun j => j*b) eu
      have e2 := congrArg (fun j => j*c) ev
      have e3 := congrArg (fun j => j*w) hz
      grind
    have h0 := Int.mul_eq_zero.mp e
    omega
  omega

end Vida
