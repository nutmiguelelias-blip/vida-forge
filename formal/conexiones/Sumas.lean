import Indice
namespace Vida

/-- k muestras en 0..m, con suma exacta s. Se permiten sumas negativas para
    escribir la recurrencia sin restas truncadas. -/
def VectorValido (m k : Nat) (s : Int) (xs : List Nat) :=
  xs.length = k ∧ (∀ a ∈ xs, a ≤ m) ∧ (xs.sum : Int) = s

def ventana (f : Int → Nat) (w : Nat) (s : Int) :=
  suma (fun i => f (s-i)) w

def formas (m : Nat) : Nat → Int → Nat
  | 0,s => if s = 0 then 1 else 0
  | k+1,s => ventana (formas m k) (m+1) s

theorem cuentaS (m k : Nat) (s : Int) :
    Cuenta (VectorValido m k s) (formas m k s) := by
  induction k generalizing s with
  | zero =>
    simp only [formas]
    split
    next h =>
      subst s
      apply equivCuenta (unico [])
      intro xs
      cases xs <;> simp [VectorValido]
    next h =>
      apply vacio
      intro xs
      cases xs <;> simp [VectorValido,Ne.symm h]
  | succ k ih =>
    apply particion (fun xs : List Nat => xs.headD 0) (fun i => formas m k (s-i))
    · intro i hi
      apply transportar (ih (s-i)) (List.cons i) List.tail
      · intro xs hx
        obtain ⟨l,v,e⟩ := hx
        refine ⟨⟨⟨by simp [l], ?_, ?_⟩,rfl⟩,rfl⟩
        · simp [show i ≤ m by omega]; exact v
        · simp only [List.sum_cons,Int.natCast_add]; omega
      · rintro (_|⟨j,xs⟩) ⟨hx,he⟩
        · simp [VectorValido] at hx
        change j = i at he
        subst j
        simp [VectorValido] at hx
        exact ⟨⟨hx.1,hx.2.1.2,by simp; omega⟩,rfl⟩
    · rintro (_|⟨i,xs⟩) hx
      · simp [VectorValido] at hx
      · exact Nat.lt_succ_of_le (hx.2.1 i (by simp))

def Q (m : Nat) (q : Nat) (xs : List Nat) :=
  xs.length = 4 ∧ (∀ a ∈ xs, a ≤ m) ∧ xs.sum / 4 = q

def nQ (m q : Nat) := suma (fun i => formas m 4 (4*q+i)) 4

theorem cuentaQ (m q : Nat) : Cuenta (Q m q) (nQ m q) := by
  apply particion (fun xs => xs.sum % 4) (fun i => formas m 4 (4*q+i))
  · intro i hi
    apply equivCuenta (cuentaS m 4 (4*q+i))
    intro xs
    simp only [Q,VectorValido]
    constructor
    · rintro ⟨l,v,e⟩
      exact ⟨⟨l,v,by omega⟩,by omega⟩
    · rintro ⟨⟨l,v,h⟩,h'⟩
      exact ⟨l,v,by omega⟩
  · intro xs _
    omega

theorem desplazar (f : Int → Nat) (w : Nat) (s : Int) :
    ventana f w s + f (s-w) = ventana f w (s-1) + f s := by
  induction w with
  | zero => simp [ventana,suma]
  | succ w ih =>
    unfold ventana at *
    rw [suma,suma,Int.natCast_succ,show s-((w:Int)+1) = s-1-w by omega]
    omega

theorem negativo (m k : Nat) (s : Int) (h : s < 0) : formas m k s = 0 := by
  obtain ⟨_,u,_,hu⟩ := cuentaS m k s
  by_cases hn : formas m k s = 0
  · exact hn
  · have a := (hu 0 (by omega)).1.2.2
    omega

/-- Se multiplica todo por seis para no dividir durante la inducción. -/
def libre (k : Nat) (z : Int) : Int :=
  if z < 0 then 0 else
  match k with
  | 0 => if z = 0 then 6 else 0
  | 1 => 6
  | 2 => 6*(z+1)
  | 3 => 3*(z+1)*(z+2)
  | _ => (z+1)*(z+2)*(z+3)

theorem paso_libre (k : Nat) (hk : k < 4) (z : Int) :
    libre (k+1) z = libre (k+1) (z-1) + libre k z := by
  have hk' : k=0 ∨ k=1 ∨ k=2 ∨ k=3 := by omega
  by_cases h : z < 0
  · simp [libre,h,show z-1<0 by omega]
  by_cases e : z = 0
  · subst z
    rcases hk' with rfl|rfl|rfl|rfl <;> decide
  rcases hk' with rfl|rfl|rfl|rfl <;>
    simp [libre,h,show ¬ z-1<0 by omega,e] <;> grind

def inclusion (m k : Nat) (z : Int) : Int :=
  let d : Int := m+1
  let t := libre k
  match k with
  | 0 => t z
  | 1 => t z - t (z-d)
  | 2 => t z - 2*t (z-d) + t (z-2*d)
  | 3 => t z - 3*t (z-d) + 3*t (z-2*d) - t (z-3*d)
  | _ => t z - 4*t (z-d) + 6*t (z-2*d) - 4*t (z-3*d) + t (z-4*d)

theorem inclusion_paso (m k : Nat) (hk : k < 4) (z : Int) :
    inclusion m (k+1) z + inclusion m k (z-(m+1:Nat)) =
    inclusion m (k+1) (z-1) + inclusion m k z := by
  let d : Int := m+1
  have h0 := paso_libre k hk z
  have h1 := paso_libre k hk (z-d)
  have h2 := paso_libre k hk (z-2*d)
  have h3 := paso_libre k hk (z-3*d)
  have h4 := paso_libre k hk (z-4*d)
  have hk' : k=0 ∨ k=1 ∨ k=2 ∨ k=3 := by omega
  dsimp [d] at h1 h2 h3 h4
  rcases hk' with rfl|rfl|rfl|rfl <;> simp only [inclusion,Int.natCast_add,Int.natCast_one] <;> grind

theorem formulaS (m k : Nat) (hk : k ≤ 4) (z : Int) :
    6 * (formas m k z : Int) = inclusion m k z := by
  induction k generalizing z with
  | zero =>
    by_cases h : z = 0
    · subst z; simp [formas,inclusion,libre]
    simp [formas,inclusion,libre,h]
  | succ k ih =>
    have hn : ∀ u : Int, u < 0 → 6 * (formas m (k+1) u : Int) = inclusion m (k+1) u := by
      intro u hu
      rw [negativo _ _ _ hu]
      have h' : k=0 ∨ k=1 ∨ k=2 ∨ k=3 := by omega
      rcases h' with rfl|rfl|rfl|rfl <;> simp [inclusion,libre,hu] <;> split <;> grind
    have step (s : Int) (hp : 6 * (formas m (k+1) (s-1) : Int) = inclusion m (k+1) (s-1)) :
        6 * (formas m (k+1) s : Int) = inclusion m (k+1) s := by
      have w := desplazar (formas m k) (m+1) s
      have u := ih (by omega) s
      have v := ih (by omega) (s-(m+1:Nat))
      have p := inclusion_paso m k (by omega) s
      rw [formas] at hp ⊢
      omega
    cases z with
    | negSucc n => exact hn _ (by omega)
    | ofNat n =>
      induction n with
      | zero => exact step _ (hn _ (by decide))
      | succ n h =>
        apply step
        rw [show Int.ofNat (n+1) - 1 = Int.ofNat n by change ((n+1:Nat) : Int)-1 = (n:Int); omega]
        exact h

end Vida
