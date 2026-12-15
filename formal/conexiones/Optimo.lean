import Limite

namespace Vida

-- Con y=m+1, la máscara usa x e y coprimos. El cuarto coeficiente
-- equilibra dos filas. El parámetro x se puede optimizar.
def peso (m x : Int) := x*(x+1)+(m+1)*(m+1-x)

theorem bezout {x y p q u v : Int} (cop : u*x+v*y=1) (eq : x*p+y*q=0) :
    ∃ k : Int, p=y*k ∧ q= -x*k := by
  refine ⟨v*p-u*q,?_,?_⟩
  · have h := congrArg (fun z => z*p) cop
    have h' := congrArg (fun z => u*z) eq
    grind
  · have h := congrArg (fun z => z*q) cop
    have h' := congrArg (fun z => v*z) eq
    grind

theorem mascara_general {m x u v : Int} (hx : 0 < x) (hm : x ≤ m)
    (cop : u*x + v*(m+1) = 1) : Separa m 1 0 x (m+1) (peso m x) := by
  intro a b c d h
  unfold Diferencia at h
  by_cases eq : 0*a+x*b+(m+1)*c+peso m x*d=0
  · exfalso
    have rel : x*(b+(x+1)*d)+(m+1)*(c+(m+1-x)*d) = 0 := by
      unfold peso at eq
      grind
    obtain ⟨k,p,q⟩ := bezout cop rel
    have ha : a=(m+1)*d-(m+1-x)*k := by grind
    have y0 : 0 ≤ m+1 := by omega
    have q0 : 0 ≤ m+1-x := by omega
    have x0 : 0 ≤ x := by omega
    have base {r z : Int} (hr : 0 ≤ r) (hz : 1 ≤ z) : r ≤ r*z := by
      simpa using Int.mul_le_mul_of_nonneg_left hz hr
    have neg {r z : Int} (hr : 0 ≤ r) (hz : z ≤ -1) : r*z ≤ -r := by
      simpa using Int.mul_le_mul_of_nonneg_left hz hr
    rw [Int.neg_mul] at q
    by_cases hd : 1 ≤ d
    · have := base y0 hd
      have hk : 1 ≤ k := by
        by_cases t : k ≤ 0
        · have w := Int.mul_le_mul_of_nonneg_left t q0
          rw [Int.mul_zero] at w
          omega
        omega
      have := base x0 hk
      have := base q0 hd
      omega
    by_cases hn : d ≤ -1
    · have := neg y0 hn
      have hk : k ≤ -1 := by
        by_cases t : 0 ≤ k
        · have w := Int.mul_nonneg q0 t
          omega
        omega
      have := neg x0 hk
      have := neg q0 hn
      omega
    have dz : d=0 := by omega
    rw [dz,Int.mul_zero] at p q
    by_cases t : 1 ≤ k
    · have := base y0 t; omega
    by_cases t' : k ≤ -1
    · have := neg y0 t'; omega
    have kz : k=0 := by omega
    rw [kz,Int.mul_zero] at p q
    omega
  · omega

def Optimo (m : Nat) (e w : Int) : Prop :=
  (∃ a b c : Int, 0 ≤ a ∧ a ≤ b ∧ b ≤ c ∧ c ≤ w ∧ Robusto m e a b c w) ∧
  (∀ A B C D W : Int, 0 ≤ A ∧ A ≤ W ∧ 0 ≤ B ∧ B ≤ W ∧ 0 ≤ C ∧ C ≤ W ∧ 0 ≤ D ∧ D ≤ W →
    Robusto m e A B C D → w ≤ W)

theorem alcanzar {m : Nat} {x u v : Int} (hx : 0 < x) (hm : x ≤ m)
    (cop : u*x+v*(m+1)=1) (e : Int) (he : 0 ≤ e) :
    Robusto m e 0 ((2*e+1)*x) ((2*e+1)*(m+1)) ((2*e+1)*peso m x) := by
  apply (distancia _ _ _ _ _ _ he).mpr
  simpa using amplificar (mascara_general hx hm cop) (show 0 < 2*e+1 by omega)

theorem saturar {m : Nat} {x u v : Int} (hx : 0 < x) (hm : x ≤ m)
    (cop : u*x+v*(m+1)=1) (alc : peso m x = cota m) (e : Int) (he : 0 ≤ e) :
    Optimo m e ((2*e+1)*cota m) := by
  constructor
  · rw [← alc]
    have h : (m:Int)+1 ≤ peso m x := by
      have := Int.mul_nonneg (show 0 ≤ x by omega) (show 0 ≤ x+1 by omega)
      have := Int.mul_le_mul_of_nonneg_left (show 1 ≤ (m:Int)+1-x by omega)
        (show 0 ≤ (m:Int)+1 by omega)
      unfold peso
      rw [Int.mul_one] at this
      omega
    have hg : 0 ≤ 2*e+1 := by omega
    exact ⟨0,_,_,Int.le_refl _, Int.mul_nonneg hg (by omega : 0 ≤ x),
      Int.mul_le_mul_of_nonneg_left (by omega : x ≤ (m:Int)+1) hg,
      Int.mul_le_mul_of_nonneg_left h hg,alcanzar hx hm cop e he⟩
  · intro A B C D W bd hr
    rw [Int.mul_comm]
    exact minimoSensor (by omega) (by omega) bd ((distancia _ _ _ _ _ _ he).mp hr)

theorem optimo_par (n : Nat) (hn : 1 ≤ n) (e : Int) (he : 0 ≤ e) :
    Optimo (2*n) e ((2*e+1)*cota (2*n)) := by
  apply saturar (x:=(n:Int)) (u:=-2) (v:=1) (by omega) (by omega) (by omega) _ _ he
  unfold peso cota
  rw [show (2*n)^2/4=n^2 by rw [Nat.mul_pow]; change 4*n^2/4=n^2; omega]
  have h : n^2 ≤ (2*n+1)^2 := Nat.pow_le_pow_left (by omega) _
  rw [Int.natCast_sub h]
  simp only [Int.natCast_add, Int.natCast_mul, Int.natCast_pow, Int.natCast_one]
  grind

theorem cota_impar (n : Nat) : (cota (2*n+1):Int) = 3*(n:Int)^2+7*n+4 := by
  have h : (2*n+1)^2/4=n^2+n := by
    have : (2*n+1)^2=4*(n^2+n)+1 := by grind
    omega
  have l : n^2+n ≤ (2*n+1+1)^2 := by
    have : (2*n+1+1)^2=4*n^2+8*n+4 := by grind
    omega
  unfold cota
  rw [h,Int.natCast_sub l]
  simp only [Int.natCast_add, Int.natCast_mul, Int.natCast_pow, Int.natCast_one]
  grind

theorem optimo_tres_mod_cuatro (n : Nat) (e : Int) (he : 0 ≤ e) :
    Optimo (4*n+3) e ((2*e+1)*cota (4*n+3)) := by
  rw [show 4*n+3=2*(2*n+1)+1 by omega]
  apply saturar (x:=2*(n:Int)+1) (u:=2*(n:Int)+1) (v:=-(n:Int)) (by omega) (by omega) _ _ _ he
  · simp only [Int.natCast_add,Int.natCast_mul,Int.natCast_one]; grind
  · rw [cota_impar]
    unfold peso
    simp only [Int.natCast_add,Int.natCast_mul,Int.natCast_one]
    grind

theorem casi_uno_mod_cuatro (n : Nat) (hn : n ≥ 1) (e : Int) (he : 0 ≤ e) :
    Robusto (4*n+1:Nat) e 0 ((2*e+1)*(2*n-1:Int)) ((2*e+1)*(4*n+2:Int))
      ((2*e+1)*((cota (4*n+1):Int)+2)) := by
  let x := 2*(n:Int)-1
  let z := (n:Int)*(n-1)
  have cop : (x+2*z)*x+(-z)*((↑(4*n+1:Nat):Int)+1)=1 := by
    unfold x z
    simp only [Int.natCast_add,Int.natCast_mul,Int.natCast_one]
    grind
  have peso' : peso (4*n+1:Nat) x = (cota (4*n+1):Int)+2 := by
    rw [show 4*n+1=2*(2*n)+1 by omega,cota_impar]
    unfold peso x
    simp only [Int.natCast_add,Int.natCast_mul,Int.natCast_one]
    grind
  have h := alcanzar (m:=4*n+1) (x:=x) (by unfold x; omega) (by unfold x; omega) cop e he
  rw [peso',show (↑(4*n+1:Nat):Int)+1=4*n+2 by omega] at h
  exact h

theorem ochoBits (e : Int) (he : 0 ≤ e) :
    Optimo 255 e ((2*e+1)*49280) ∧
    Robusto 255 e 0 ((2*e+1)*127) ((2*e+1)*256) ((2*e+1)*49280) := by
  constructor
  · exact optimo_tres_mod_cuatro 63 e he
  exact alcanzar (m:=255) (x:=127) (u:=127) (v:=-63) (by decide) (by decide) (by decide) e he

theorem limites :
    Optimo 2 0 8 ∧ Optimo 7 0 52 ∧ Optimo 255 0 49280 ∧ Optimo 255 1 147840 :=
  ⟨optimo_par 1 (by decide) 0 (by decide),optimo_tres_mod_cuatro 1 0 (by decide),
  (ochoBits 0 (by decide)).1,(ochoBits 1 (by decide)).1⟩

end Vida
