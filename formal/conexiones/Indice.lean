import MeasuredBlock

/-!
Una lista de posibilidades por cada observación. El código no tiene que
ser computable con rapidez. La afirmación matemática es sobre la cantidad
de índices que hacen posible la inversión exacta.
-/
namespace Vida

def Cuenta {X : Type} (P : X → Prop) (n : Nat) : Prop :=
  ∃ (cod : X → Nat) (leer : Nat → X),
    (∀ x, P x → cod x < n ∧ leer (cod x) = x) ∧
    (∀ i, i < n → P (leer i) ∧ cod (leer i) = i)

def Cabe {X : Type} (P : X → Prop) (k : Nat) : Prop :=
  ∃ (cod : X → Nat) (leer : Nat → X),
    ∀ x, P x → cod x < 2^k ∧ leer (cod x) = x

def Minimo {X : Type} (P : X → Prop) (k : Nat) :=
  Cabe P k ∧ ∀ j, Cabe P j → k ≤ j

def Umbral (n k : Nat) := n ≤ 2^k ∧ (k = 0 ∨ 2^(k-1) < n)

variable {X Y : Type} {P Q : X → Prop} {n m k : Nat}

theorem capacidad (h : Cuenta P n) : Cabe P k ↔ n ≤ 2^k := by
  obtain ⟨r,u,iz,de⟩ := h
  constructor
  · rintro ⟨e,d,ok⟩
    apply MeasuredBlock.capacity n (2^k) (fun i => e (u i))
    · exact fun i hi => (ok _ (de i hi).1).1
    · intro i j hi hj he
      have a := de i hi
      have b := de j hj
      have g := congrArg d he
      change d (e (u i)) = d (e (u j)) at g
      rw [(ok _ a.1).2,(ok _ b.1).2] at g
      exact a.2.symm.trans ((congrArg r g).trans b.2)
  · exact fun hn => ⟨r,u,fun x hx => ⟨Nat.lt_of_lt_of_le (iz x hx).1 hn,(iz x hx).2⟩⟩

theorem minimo (h : Cuenta P n) (v : Umbral n k) : Minimo P k := by
  refine ⟨(capacidad h).mpr v.1, ?_⟩
  intro j hj
  have b := (capacidad h).mp hj
  rcases v.2 with z|p
  · omega
  · apply Nat.le_of_not_lt
    intro a
    exact Nat.not_lt_of_ge (Nat.le_trans b (Nat.pow_le_pow_right (by decide : 0 < 2)
      (show j ≤ k-1 by omega))) p

theorem equivCuenta (h : Cuenta P n) (eq : ∀ x, P x ↔ Q x) : Cuenta Q n := by
  rw [show Q = P by funext x; exact propext (eq x).symm]
  exact h

theorem vacio [Inhabited X] (h : ∀ x, ¬ P x) : Cuenta P 0 :=
  ⟨fun _ => 0,fun _ => default,fun x hx => False.elim (h x hx),by omega⟩

theorem unico (x : X) : Cuenta (fun y => y = x) 1 :=
  ⟨fun _ => 0,fun _ => x, fun _ he => ⟨Nat.zero_lt_one, he.symm⟩,
   fun i hi => ⟨rfl,show 0=i by omega⟩⟩

theorem transportar {T : Y → Prop} (h : Cuenta P n) (f : X → Y) (g : Y → X)
    (a : ∀ x, P x → T (f x) ∧ g (f x) = x)
    (b : ∀ y, T y → P (g y) ∧ f (g y) = y) : Cuenta T n := by
  obtain ⟨r,u,iz,de⟩ := h
  refine ⟨fun y => r (g y), fun i => f (u i), ?_, ?_⟩
  · intro y hy
    obtain ⟨l,e⟩ := iz _ (b y hy).1
    exact ⟨l,(congrArg f e).trans (b y hy).2⟩
  · intro i hi
    have w := a _ (de i hi).1
    exact ⟨w.1,(congrArg r w.2).trans (de i hi).2⟩

theorem producto {T : Y → Prop} (a : Cuenta P n) (b : Cuenta T m) :
    Cuenta (fun z : X × Y => P z.1 ∧ T z.2) (n*m) := by
  obtain ⟨r,u,iz,de⟩ := a
  obtain ⟨s,v,iz',de'⟩ := b
  refine ⟨fun z => s z.2 + m * r z.1, fun i => (u (i/m),v (i%m)), ?_, ?_⟩
  · rintro ⟨x,y⟩ ⟨hx,hy⟩
    obtain ⟨hs,hd,ht⟩ := MeasuredBlock.radixStep (iz x hx).1 (iz' y hy).1
    exact ⟨hs,Prod.ext ((congrArg u hd).trans (iz x hx).2)
      ((congrArg v ht).trans (iz' y hy).2)⟩
  · intro i hi
    have hm : m > 0 := by cases m with | zero => simp at hi | succ => omega
    obtain ⟨hd,ht,hz⟩ := MeasuredBlock.radixInverse hm hi
    exact ⟨⟨(de _ hd).1,(de' _ ht).1⟩,by simp only [(de _ hd).2,(de' _ ht).2,hz]⟩

theorem unir (a : Cuenta P n) (b : Cuenta Q m) (dis : ∀ x, P x → ¬ Q x) :
    Cuenta (fun x => P x ∨ Q x) (n+m) := by
  classical
  obtain ⟨r,u,iz,de⟩ := a
  obtain ⟨s,v,iz',de'⟩ := b
  refine ⟨fun x => if P x then r x else n+s x, fun i => if i < n then u i else v (i-n), ?_, ?_⟩
  · rintro x (hx|hy)
    · have h := iz x hx
      simp only [ite_eq_left hx,ite_eq_left h.1,h.2]
      exact ⟨by omega,trivial⟩
    · have nh : ¬ P x := fun hx => dis x hx hy
      have h := iz' x hy
      simp only [ite_eq_right nh,ite_eq_right (show ¬ n+s x < n by omega),Nat.add_sub_cancel_left,h.2]
      exact ⟨by omega,trivial⟩
  · intro i hi
    by_cases h : i < n
    · have z := de i h
      simp [h,z.1,z.2]
    · have z := de' (i-n) (by omega)
      have nh : ¬ P (v (i-n)) := fun hx => dis _ hx z.1
      simp only [ite_eq_right h,ite_eq_right nh,z.2]
      exact ⟨Or.inr z.1,by omega⟩

def suma (c : Nat → Nat) : Nat → Nat
  | 0 => 0
  | i+1 => suma c i + c i

theorem particion [Inhabited X] (f : X → Nat) (c : Nat → Nat)
    (p : ∀ i, i < n → Cuenta (fun x => P x ∧ f x = i) (c i))
    (h : ∀ x, P x → f x < n) : Cuenta P (suma c n) := by
  suffices aux : ∀ j, j ≤ n → Cuenta (fun x => P x ∧ f x < j) (suma c j) from
    equivCuenta (aux n (by omega)) (fun x => ⟨And.left,fun hx => ⟨hx,h x hx⟩⟩)
  intro j
  induction j with
  | zero => exact fun _ => vacio (by simp)
  | succ j ih =>
    intro hj
    apply equivCuenta (unir (ih (by omega)) (p j hj) (by rintro x ⟨_,u⟩ ⟨_,v⟩; omega))
    intro x
    exact ⟨by rintro (⟨e,t⟩|⟨e,t⟩) <;> exact ⟨e,by omega⟩,
      fun ⟨e,t⟩ => if u : f x < j then Or.inl ⟨e,u⟩ else Or.inr ⟨e,by omega⟩⟩

def lote {I : Type} (F : I → X → Prop) : List I → List X → Prop
  | [],xs => xs = []
  | _::_,[] => False
  | i::is,x::xs => F i x ∧ lote F is xs

theorem lote_exacto {I : Type} [Inhabited X] (F : I → X → Prop)
    (c : I → Nat) (h : ∀ i, Cuenta (F i) (c i)) (is : List I) :
    Cuenta (lote F is) (is.map c).prod := by
  induction is with
  | nil => exact unico []
  | cons i is ih =>
    simp only [List.map_cons,List.prod_cons]
    apply transportar (producto (h i) ih) (fun z => z.1::z.2)
      (fun xs => (xs.headD default,xs.tail))
    · rintro ⟨x,xs⟩ hx
      exact ⟨hx,rfl⟩
    · intro ys hy
      cases ys with
      | nil => exact False.elim hy
      | cons x xs => exact ⟨hy,rfl⟩

theorem repetir [Inhabited X] (h : Cuenta P n) (veces : Nat) :
    Cuenta (fun xs : List X => xs.length = veces ∧ ∀ x ∈ xs, P x) (n ^ veces) := by
  induction veces with
  | zero =>
    simp only [Nat.pow_zero]
    exact equivCuenta (unico []) (by intro xs; simp; rintro rfl; simp)
  | succ j ih =>
    rw [Nat.pow_succ, Nat.mul_comm]
    apply transportar (producto h ih) (fun z => z.1::z.2) (fun xs => (xs.headD default,xs.tail))
    · rintro ⟨x,xs⟩ ⟨hx,hl,hxs⟩
      exact ⟨⟨by simpa using hl, by simpa using And.intro hx hxs⟩,rfl⟩
    · rintro (_|⟨x,xs⟩) hxs
      · simp at hxs
      · simp at hxs
        exact ⟨⟨hxs.2.1,hxs.1,hxs.2.2⟩,rfl⟩
end Vida
