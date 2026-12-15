import Pesos
namespace Vida

theorem intervalo (a b : Int) : Cuenta (fun i : Int => a ≤ i ∧ i ≤ b) (b-a+1).toNat := by
  refine ⟨fun i => (i-a).toNat,fun j => a+j,?_,?_⟩
  · intro x h; dsimp; omega
  · intro i hi; dsimp; omega

/-- Una banda de enteros en el cuadrado 0..m, de ancho m+1 en la suma. -/
def Banda (m l : Nat) (x : Int × Int) :=
  0 ≤ x.1 ∧ x.1 ≤ m ∧ 0 ≤ x.2 ∧ x.2 ≤ m ∧ (l:Int) ≤ x.1+x.2 ∧
  x.1+x.2 ≤ (l:Int)+m+1

def fila (m l i : Nat) :=
  (min (m:Int) ((l:Int)+m+1-i) - max 0 ((l:Int)-i) + 1).toNat

theorem cuentaBanda (m l : Nat) : Cuenta (Banda m l) (suma (fila m l) (m+1)) := by
  apply particion (fun z => z.1.toNat) (fila m l)
  · intro i hi
    unfold fila
    apply transportar (intervalo _ _) (fun j => ((i:Int),j)) Prod.snd
    · intro j hj
      exact ⟨by unfold Banda; dsimp; omega,rfl⟩
    · rintro ⟨a,b⟩ ⟨h,t⟩
      unfold Banda at h
      simp only [Prod.mk.injEq] at *
      exact ⟨by omega,by omega,trivial⟩
  · intro x h
    unfold Banda at h
    omega

def triangulo (x : Int) := max x 0 * (max x 0 + 1)

theorem diferenciaTri (x : Int) : triangulo x - triangulo (x-1) = 2 * max x 0 := by
  unfold triangulo
  by_cases h : 1 ≤ x
  · have a : max (x-1) 0 = x-1 := by omega
    have b : max x 0 = x := by omega
    rw [a,b]; grind
  · rw [show max x 0 = 0 by omega,show max (x-1) 0 = 0 by omega]; decide

theorem areaParcial (m l n : Nat) (hl : l ≤ m) (hn : n ≤ m+1) :
    2*(suma (fila m l) n : Int) = 2*(n:Int)*(m+1) - triangulo l +
      triangulo ((l:Int)-n) - triangulo ((n:Int)-l-2) := by
  induction n with
  | zero => simp [suma,triangulo,show max (-(l:Int)-2) 0 = 0 by omega]; omega
  | succ n ih =>
    have p := ih (by omega)
    have t := diferenciaTri ((l:Int)-n)
    have u := diferenciaTri ((n:Int)-l-1)
    have v : (fila m l n : Int) = (m:Int)+1 - max ((l:Int)-n) 0 - max ((n:Int)-l-1) 0 := by
      unfold fila
      omega
    rw [suma,Int.natCast_add,Int.natCast_succ]
    rw [show (l:Int)-(n+1) = (l:Int)-n-1 by omega,show (n:Int)+1-l-2 = (n:Int)-l-1 by omega]
    rw [show (n:Int)-l-1-1 = (n:Int)-l-2 by omega] at u
    rw [show 2*((n:Int)+1)*(m+1) = 2*(n:Int)*(m+1)+2*((m:Int)+1) by grind]
    omega

def cota (m : Nat) := (m+1)^2 - m^2/4

theorem area (m : Nat) : suma (fila m (m/2)) (m+1) = cota m := by
  have h := areaParcial m (m/2) (m+1) (by omega) (by omega)
  unfold triangulo at h
  let k : Int := ↑(m/2)
  change 2*(suma (fila m (m/2)) (m+1) : Int) = _ at h
  have hk : 0 ≤ k := by unfold k; omega
  have a : max (k-↑(m+1:Nat)) 0 = 0 := by unfold k; omega
  have b : max k 0 = k := by omega
  rw [a,b] at h
  have eq : 4*(suma (fila m (m/2)) (m+1) : Int) + 4*((m^2/4 : Nat) : Int) = 4*(((m+1)^2:Nat):Int) := by
    let n := m/2
    have bound : m=2*n ∨ m=2*n+1 := by unfold n; omega
    rcases bound with he|he
    · have hc : m^2/4 = n^2 := by rw [he, Nat.mul_pow]; change 4 * n^2 / 4 = n^2; omega
      rw [hc]
      have he' : (m:Int) = 2*k := by unfold k; omega
      by_cases z : k=0
      · have : m=0 := by omega
        rw [this, show n=0 by unfold n; omega]; decide
      rw [show max (↑(m+1:Nat)-k-2) 0 = k-1 by omega] at h
      simp only [Int.natCast_add,Int.natCast_one,Int.natCast_pow,he'] at h ⊢
      change 4*(_ : Int) + 4*k^2 = _
      grind
    · have hc : m^2/4 = n^2+n := by
        have : m^2=4*(n^2+n)+1 := by rw [he]; grind
        omega
      rw [hc]
      have he' : (m:Int) = 2*k+1 := by unfold k; omega
      rw [show max (↑(m+1:Nat)-k-2) 0 = k by omega] at h
      simp only [Int.natCast_add,Int.natCast_one,Int.natCast_pow,he'] at h ⊢
      change 4*(_ : Int) + 4*(k^2+k) = _
      grind
  unfold cota
  omega

theorem bandaExacta (m : Nat) : Cuenta (Banda m (m/2)) (cota m) := by
  rw [← area]
  exact cuentaBanda _ _
end Vida
