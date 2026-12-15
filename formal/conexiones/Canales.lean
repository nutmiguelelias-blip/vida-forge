import Limite
namespace Vida

abbrev Bloque := Int × Int × Int × Int
abbrev Firma := Int × Int × Int
def ok (m : Int) (x : Bloque) := Caja m x.1 x.2.1 x.2.2.1 x.2.2.2
def C (x : Bloque) := MeasuredBlock.measure x.1 x.2.1 x.2.2.1 x.2.2.2
def R (x : Bloque) := ((C x).1,(C x).2.1)
def diag (x : Bloque) := x.1+x.2.2.2
def D (x : Bloque) := (C x,diag x)
def L (m : Int) (y : Firma) := MeasuredBlock.lower m y.1 y.2.1 y.2.2
def U (m : Int) (y : Firma) := MeasuredBlock.upper m y.1 y.2.1 y.2.2
def restaurar (y : Firma) (i : Int) := MeasuredBlock.restore y.1 y.2.1 y.2.2 i
def ancho (m : Int) (y : Firma) := (U m y-L m y+1).toNat
def pares (m s : Int) := (min m s - max 0 (s-m)+1).toNat

theorem cuentaR (m s r : Int) : Cuenta (fun x => ok m x ∧ R x=(s,r))
    (pares m r * pares m (s-r)) := by
  apply transportar (producto (intervalo _ _) (intervalo _ _))
    (fun p : Int × Int => (p.1,r-p.1,p.2,s-r-p.2)) (fun x => (x.1,x.2.2.1))
  · rintro ⟨a,c⟩ h
    simp only [ok,Caja,MeasuredBlock.valid,R,C,MeasuredBlock.measure,Prod.mk.injEq] at *
    repeat' first | apply And.intro | trivial | omega
  · rintro ⟨a,b,c,d⟩ h
    simp only [ok,Caja,MeasuredBlock.valid,R,C,MeasuredBlock.measure,Prod.mk.injEq] at *
    repeat' first | apply And.intro | trivial | omega

theorem cuentaC (m : Int) (y : Firma) :
    Cuenta (fun x => ok m x ∧ C x=y) (ancho m y) := by
  obtain ⟨s,r,t⟩ := y
  apply transportar (intervalo _ _) (restaurar (s,r,t)) Prod.fst
  · intro i h
    exact ⟨⟨(MeasuredBlock.interval m s r t i).mpr h,MeasuredBlock.compatible s r t i⟩,rfl⟩
  · rintro ⟨a,b,c,d⟩ h
    simp only [L,U,ok,Caja,MeasuredBlock.valid,C,MeasuredBlock.measure,MeasuredBlock.lower,
      MeasuredBlock.upper,restaurar,MeasuredBlock.restore,Prod.mk.injEq] at *
    repeat' first | apply And.intro | trivial | omega

theorem posibleD (m s r t u : Int) :
    (∃ x, ok m x ∧ D x=((s,r,t),u)) ↔
    (r+t+u-s)%2=0 ∧ L m (s,r,t) ≤ (r+t+u-s)/2 ∧ (r+t+u-s)/2 ≤ U m (s,r,t) := by
  constructor
  · rintro ⟨⟨a,b,c,d⟩,h⟩
    simp only [L,U,ok,Caja,MeasuredBlock.valid,D,C,MeasuredBlock.measure,MeasuredBlock.lower,
      MeasuredBlock.upper,diag,Prod.mk.injEq] at *
    omega
  · rintro ⟨h,h1,h2⟩
    refine ⟨restaurar (s,r,t) ((r+t+u-s)/2), (MeasuredBlock.interval _ _ _ _ _).mpr ⟨h1,h2⟩,?_⟩
    simp only [D,C,MeasuredBlock.measure,restaurar,MeasuredBlock.restore,diag,Prod.mk.injEq]
    omega

theorem D_inyectiva {x y : Bloque} (h : D x=D y) : x=y := by
  obtain ⟨a,b,c,d⟩ := x
  obtain ⟨e,f,g,i⟩ := y
  simp only [D,C,MeasuredBlock.measure,diag,Prod.mk.injEq] at *
  omega

theorem cuentaD (m : Int) (z : Bloque) (h : ok m z) :
    Cuenta (fun x => ok m x ∧ D x = D z) 1 :=
  equivCuenta (unico z) (fun _ => ⟨fun e => e.symm ▸ And.intro h rfl,fun p => D_inyectiva p.2⟩)

theorem picoRC (m : Nat) (s r : Int) (y : Firma) :
    pares m r * pares m (s-r) ≤ (m+1)^2 ∧ pares m m * pares m m = (m+1)^2 ∧
    ancho m y ≤ m+1 ∧ ancho m (2*m,m,m) = m+1 := by
  have w (i : Int) : pares m i ≤ m+1 := by unfold pares; omega
  have t : pares m m = m+1 := by unfold pares; omega
  rw [Nat.pow_two,t]
  refine ⟨Nat.mul_le_mul (w _) (w _),rfl,?_⟩
  simp only [ancho,U,L,MeasuredBlock.upper,MeasuredBlock.lower]
  omega

theorem mismaCantidad {X : Type} {p : X → Prop} {n m : Nat}
    (a : Cuenta p n) (b : Cuenta p m) : n=m := by
  have f {i j : Nat} (h : Cuenta p i) (k : Cuenta p j) : i ≤ j := by
    obtain ⟨c,d,_,v⟩ := h
    obtain ⟨e,l,u,_⟩ := k
    apply MeasuredBlock.capacity i j (fun z => e (d z))
    · exact fun z hz => (u _ (v z hz).1).1
    intro x y hx hy eq
    have p := congrArg l eq
    rw [(u _ (v x hx).1).2,(u _ (v y hy).1).2] at p
    exact (v x hx).2.symm.trans ((congrArg c p).trans (v y hy).2)
  exact Nat.le_antisymm (f a b) (f b a)

def grande (m : Int) (x : Bloque) := ok m x ∧ L m (C x) < x.1
def chico (m : Int) (x : Bloque) := ok m x ∧ L m (C x) = x.1

theorem cuentaBloques (m : Int) : Cuenta (ok m) ((m+1).toNat^4) := by
  have p := intervalo 0 m
  rw [Int.sub_zero] at p
  rw [show (m+1).toNat^4=(m+1).toNat*((m+1).toNat*((m+1).toNat*(m+1).toNat)) by grind]
  apply equivCuenta (producto p (producto p (producto p p)))
  intro x
  unfold ok Caja MeasuredBlock.valid
  simp only [and_assoc]

theorem firmasC (m : Nat) :
    Cuenta (fun y => ∃ x, ok m x ∧ C x=y) ((m+1)^4-m^4) := by
  have todos := cuentaBloques m
  rw [show ((m:Int)+1).toNat=m+1 by omega] at todos
  have mas : Cuenta (grande m) (m^4) := by
    have menor := cuentaBloques ((m:Int)-1)
    rw [show ((m:Int)-1+1).toNat=m by omega] at menor
    apply transportar menor (fun ⟨a,b,c,d⟩ => (a+1,b,c,d+1)) (fun ⟨a,b,c,d⟩ => (a-1,b,c,d-1))
    · rintro ⟨a,b,c,d⟩ h
      simp only [grande,ok,Caja,MeasuredBlock.valid,C,L,MeasuredBlock.measure,MeasuredBlock.lower,
        Prod.mk.injEq] at *
      repeat' first | apply And.intro | trivial | omega
    · rintro ⟨a,b,c,d⟩ h
      simp only [grande,ok,Caja,MeasuredBlock.valid,C,L,MeasuredBlock.measure,MeasuredBlock.lower,
        Prod.mk.injEq] at *
      repeat' first | apply And.intro | trivial | omega
  -- Separar el representante mínimo de cada fibra de todos sus sucesores.
  have dividir {X : Type} [Inhabited X] {P Q : X → Prop} {n : Nat} (u : Cuenta P n)
      (test : ∀ x, Q x → P x) : ∃ k, Cuenta Q k := by
    classical
    obtain ⟨e,d,h,_⟩ := u
    have sub (i : Nat) : ∃ k, Cuenta (fun x => Q x ∧ e x < i) k := by
      induction i with
      | zero => exact ⟨0,vacio (by simp)⟩
      | succ i ih =>
        obtain ⟨k,v⟩ := ih
        by_cases ex : ∃ x, Q x ∧ e x=i
        · obtain ⟨x,q,g⟩ := ex
          refine ⟨k+1,equivCuenta (unir v (unico x) (by rintro y ⟨_,l⟩ rfl; omega)) ?_⟩
          intro y
          constructor
          · rintro (⟨r,l⟩|rfl)
            · exact ⟨r,by omega⟩
            exact ⟨q,by omega⟩
          · rintro ⟨r,l⟩
            by_cases z : e y<i
            · exact Or.inl ⟨r,z⟩
            right
            exact (h y (test _ r)).2.symm.trans ((congrArg d (show e y=e x by omega)).trans (h x (test _ q)).2)
        · refine ⟨k,equivCuenta v ?_⟩
          intro x
          by_cases r : Q x
          · have : e x ≠ i := fun ht => ex ⟨x,r,ht⟩
            exact ⟨fun ⟨r,z⟩ => ⟨r,by omega⟩,fun ⟨r,z⟩ => ⟨r,by omega⟩⟩
          simp [r]
    obtain ⟨k,v⟩ := sub n
    exact ⟨k,equivCuenta v (fun x => ⟨And.left, fun r => ⟨r,(h x (test _ r)).1⟩⟩)⟩
  obtain ⟨n,p⟩ := dividir todos (Q:=chico m) (fun _ h => h.1)
  have full := unir p mas (by rintro x ⟨_,e⟩ ⟨_,v⟩; omega)
  have same : Cuenta (ok m) (n + m^4) := by
    apply equivCuenta full
    rintro ⟨a,b,c,d⟩
    simp only [chico,grande,ok,Caja,MeasuredBlock.valid,C,L,MeasuredBlock.measure,MeasuredBlock.lower]
    omega
  have eq := mismaCantidad todos same
  rw [show (m+1)^4-m^4=n by omega]
  apply transportar p C (fun y => restaurar y (L m y))
  · rintro ⟨a,b,c,d⟩ ⟨h,e⟩
    refine ⟨⟨_,h,rfl⟩,?_⟩
    rw [e]
    simp only [C,MeasuredBlock.measure,restaurar,MeasuredBlock.restore,Prod.mk.injEq]
    repeat' first | apply And.intro | trivial | omega
  · rintro y ⟨⟨a,b,c,d⟩,h,rfl⟩
    have hy : C (restaurar (C (a,b,c,d)) (L m (C (a,b,c,d)))) = C (a,b,c,d) :=
      MeasuredBlock.compatible _ _ _ _
    refine ⟨⟨?_,by rw [hy]; rfl⟩,hy⟩
    simp only [ok,Caja,MeasuredBlock.valid,C,L,MeasuredBlock.measure,MeasuredBlock.lower,
      restaurar,MeasuredBlock.restore] at *
    omega

end Vida
