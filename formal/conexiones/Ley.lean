import Indice

namespace Vida

-- Desplazamos cada escala en su radio de error. Un error entre -r y r
-- se representa entonces por un entero natural entre 0 y 2*r.
variable {X : Type} {P : X → Prop} {f : X → Nat} {c : Nat → Nat}

def Seguro (P : X → Prop) (f g : X → Nat) (r e k : Nat) :=
  (∀ x, P x → ∀ j, j ≤ 2*e → g x+j < k) ∧
  (∀ x y, P x → P y → ∀ a b i j, a ≤ 2*r → b ≤ 2*r → i ≤ 2*e → j ≤ 2*e →
    f x+a=f y+b → g x+i=g y+j → x=y)

def carga (c : Nat → Nat) (r i : Nat) := suma c (i+2*r+1)-suma c i

theorem acumulada (c : Nat → Nat) {i j : Nat} (h : i ≤ j) : suma c i ≤ suma c j := by
  induction j with
  | zero => have : i=0 := by omega
            rw [this]; exact Nat.le_refl _
  | succ j ih =>
    by_cases p : i=j+1
    · exact p ▸ Nat.le_refl _
    rw [suma]
    have := ih (by omega)
    omega

theorem cuentaVentana [Inhabited X]
    (cat : ∀ s, Cuenta (fun x => P x ∧ f x=s) (c s)) (i n : Nat) :
    Cuenta (fun x => P x ∧ i ≤ f x ∧ f x < i+n) (suma c (i+n)-suma c i) := by
  induction n with
  | zero =>
    simp only [Nat.add_zero,Nat.sub_self]
    apply vacio
    intro x h
    omega
  | succ n ih =>
    have := acumulada c (show i ≤ i+n by omega)
    rw [← Nat.add_assoc,suma,show suma c (i+n)+c (i+n)-suma c i =
      (suma c (i+n)-suma c i)+c (i+n) by omega]
    apply equivCuenta (unir ih (cat (i+n)) (by intro x h q; omega))
    intro x
    constructor
    · rintro (h|h) <;> exact ⟨h.1,by omega,by omega⟩
    · intro h
      by_cases s : f x=i+n
      · exact Or.inr ⟨h.1,s⟩
      exact Or.inl ⟨h.1,h.2.1,by omega⟩

theorem indices (n : Nat) : Cuenta (fun i : Nat => i<n) n :=
  ⟨id,id,fun _ h => ⟨h,rfl⟩,fun _ h => ⟨h,rfl⟩⟩

theorem inyecta {A : Type} {Q : A → Prop} {n k : Nat} (p : Cuenta Q n)
    (e : A → Nat) (rango : ∀ x, Q x → e x<k)
    (inj : ∀ x y, Q x → Q y → e x=e y → x=y) : n ≤ k := by
  obtain ⟨c,d,_,v⟩ := p
  apply MeasuredBlock.capacity _ _ (fun i => e (d i))
  · exact fun i h => rango _ (v i h).1
  · intro i j hi hj eq
    have u := inj _ _ (v i hi).1 (v j hj).1 eq
    exact (v i hi).2.symm.trans ((congrArg c u).trans (v j hj).2)

theorem necesidad [Inhabited X] {r e k : Nat} {g : X → Nat}
    (cat : ∀ s, Cuenta (fun x => P x ∧ f x=s) (c s)) (h : Seguro P f g r e k)
    (i : Nat) : carga c r i * (2*e+1) ≤ k := by
  unfold carga
  rw [Nat.add_assoc i]
  apply inyecta (producto (cuentaVentana cat i (2*r+1)) (indices (2*e+1)))
    (fun p => g p.1+p.2)
  · rintro ⟨x,a⟩ ⟨⟨hx,_,_⟩,ha⟩
    exact h.1 x hx a (by omega)
  · rintro ⟨x,a⟩ ⟨y,b⟩ ⟨⟨hx,lx,ux⟩,ha⟩ ⟨⟨hy,ly,uy⟩,hb⟩ eq
    dsimp only at *
    have z := h.2 x y hx hy (i+2*r-f x) (i+2*r-f y) a b
      (by omega) (by omega) (by omega) (by omega) (by omega) eq
    subst y
    exact Prod.ext rfl (show a=b by omega)

-- Dos lugares a menos de una vuelta que tienen el mismo resto coinciden.
theorem vuelta {a b w : Nat} (lo : a ≤ b) (hi : b < a+w) (h : a%w=b%w) : a=b := by
  have x := Nat.mod_add_div a w
  have y := Nat.mod_add_div b w
  have q : a/w ≤ b/w := Nat.div_le_div_right lo
  by_cases u : a/w=b/w
  · rw [u,h] at x
    omega
  have z := Nat.mul_le_mul_left w (show a/w+1 ≤ b/w by omega)
  rw [Nat.mul_add,Nat.mul_one] at z
  omega

theorem numeros {r w : Nat} (cat : ∀ s, Cuenta (fun x => P x ∧ f x=s) (c s))
    (hw : ∀ i, carga c r i ≤ w) :
    ∃ v : X → Nat, (∀ x, P x → v x < w) ∧
      (∀ x y, P x → P y → f x ≤ f y+2*r → f y ≤ f x+2*r → v x=v y → x=y) := by
  let rank := fun s => Classical.choose (cat s)
  have info (s : Nat) : ∃ d : Nat → X,
      ∀ x, P x ∧ f x=s → rank s x < c s ∧ d (rank s x)=x := by
    obtain ⟨d,a,_⟩ := Classical.choose_spec (cat s)
    exact ⟨d,a⟩
  let pos := fun x => suma c (f x)+rank (f x) x
  have par (x y : X) (_hx : P x) (hy : P y) (_lo : f x ≤ f y) (hi : f y ≤ f x+2*r) :
      pos y < pos x+w := by
    obtain ⟨_,g⟩ := info (f y)
    have a := (g y ⟨hy,rfl⟩).1
    have b := acumulada c (show f y+1 ≤ f x+2*r+1 by omega)
    rw [suma] at b
    have d := hw (f x)
    unfold carga at d
    unfold pos
    omega
  refine ⟨fun x => pos x % w,?_,?_⟩
  · intro x h
    have := par x x h h (by omega) (by omega)
    exact Nat.mod_lt _ (by omega)
  · intro x y hx hy lo hi eq
    have mismo (u v : X) (hu : P u) (hv : P v) (a : f u ≤ f v) (b : f v ≤ f u+2*r)
        (e : pos u%w=pos v%w) : u=v := by
      have t := par u v hu hv a b
      by_cases ne : f u < f v
      · obtain ⟨_,g⟩ := info (f u)
        have z := (g u ⟨hu,rfl⟩).1
        have d := acumulada c (show f u+1 ≤ f v by omega)
        rw [suma] at d
        have lt : pos u < pos v := by unfold pos; omega
        exact False.elim (Nat.ne_of_lt lt (vuelta (by omega) t e))
      have same : f v=f u := by omega
      have rev := par v u hv hu (by omega) (by omega)
      have j : pos u=pos v := by
        rcases Nat.le_total (pos u) (pos v) with l|l
        · exact vuelta l t e
        exact (vuelta l rev e.symm).symm
      unfold pos at j
      rw [same] at j
      obtain ⟨d,g⟩ := info (f u)
      exact (g u ⟨hu,rfl⟩).2.symm.trans
        ((congrArg d (Nat.add_left_cancel j)).trans (g v ⟨hv,same⟩).2)
    rcases Nat.le_total (f x) (f y) with a|a
    · exact mismo x y hx hy a hi eq
    exact (mismo y x hy hx a lo eq.symm).symm

theorem suficientes {r e k : Nat}
    (cat : ∀ s, Cuenta (fun x => P x ∧ f x=s) (c s))
    (lim : ∀ i, carga c r i * (2*e+1) ≤ k) :
    ∃ g, Seguro P f g r e k := by
  let w := k/(2*e+1)
  obtain ⟨v,cap,sep⟩ := numeros (r:=r) (w:=w) cat
    (fun i => (Nat.le_div_iff_mul_le (by omega)).mpr (lim i))
  refine ⟨fun x => v x*(2*e+1),?_,?_⟩
  · intro x hx j hj
    dsimp only
    have t := cap x hx
    have q := (Nat.le_div_iff_mul_le (show 0<2*e+1 by omega)).mp
      (show v x+1 ≤ k/(2*e+1) from t)
    rw [Nat.add_mul,Nat.one_mul] at q
    omega
  · intro x y hx hy a b i j ha hb hi hj eq u
    dsimp only at u
    apply sep x y hx hy (by omega) (by omega)
    have mono (p q : Nat) (lt : p < q) : p*(2*e+1)+2*e < q*(2*e+1) := by
      have h := Nat.mul_le_mul_right (2*e+1) (show p+1 ≤ q by omega)
      rw [Nat.add_mul,Nat.one_mul] at h
      omega
    by_cases h : v x<v y
    · have := mono _ _ h; omega
    by_cases h' : v y<v x
    · have := mono _ _ h'; omega
    omega

/-- Criterio exacto para cualquier primera medición natural de fibras finitas.
    La segunda medición puede ser una función arbitraria de la entrada.
    La capacidad cuenta todos los valores crudos, incluidos los errores. -/
theorem ley_ventanas [Inhabited X] (cat : ∀ s, Cuenta (fun x => P x ∧ f x=s) (c s))
    (r e k : Nat) :
    (∃ g, Seguro P f g r e k) ↔ ∀ i, carga c r i * (2*e+1) ≤ k :=
  ⟨fun ⟨_,h⟩ => necesidad cat h,suficientes cat⟩

end Vida
