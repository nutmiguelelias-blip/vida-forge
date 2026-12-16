import RoundPlan

/- Dos propiedades de la corrección prudente. No se añade ninguna hipótesis
   probabilística sobre los colores. La lectura se mantiene fija. -/

namespace Vida.SafeRound

variable {m l u k t : Int} {p q g z : V}

def Protects (m l u : Int) (p q : V) : Prop :=
  ∀ x, band m l u x → change p q x ≤ 0

def Repairable (m l u : Int) (p : V) : Prop :=
  ∃ q, band m l u q ∧ Protects m l u p q

-- Se cuantifica sobre cualquier cuádrupla de enteros, incluso fuera del cubo.
def Terminal (m l u : Int) (p : V) : Prop :=
  ∀ q, Protects m l u p q → q = p

structure Prudent (m l u : Int) (p q : V) : Prop where
  data : box m q
  safe : Protects m l u p q
  match_iff : band m l u q ↔ Repairable m l u p
  stop : Terminal m l u q

theorem stays (m l u : Int) (p : V) : Protects m l u p p :=
  fun _ _ => by simp [change]

theorem protectsTrans (a : Protects m l u p q) (b : Protects m l u q z) :
    Protects m l u p z := by
  intro x h
  have f := a x h
  have d := b x h
  unfold change at f d ⊢
  omega

private theorem positiveLoss (ne : q ≠ p) : 1 ≤ loss q p := by
  apply Classical.byContradiction
  intro no
  have d (i : I) := integerGap (q i-p i)
  have a := d 0
  have b := d 1
  have c := d 2
  have e := d 3
  simp only [loss,total] at no
  apply ne
  funext i
  have four : ∀ j : I, j=0 ∨ j=1 ∨ j=2 ∨ j=3 := by decide
  rcases four i with h|h|h|h <;> subst i <;> omega

theorem terminalHit (h : band m l u p) : Terminal m l u p := by
  intro r protect
  apply Classical.byContradiction
  intro ne
  have v := positiveLoss ne
  have k := protect p h
  have s : loss p p = 0 := by simp [loss,total]
  unfold change at k
  omega

-- Si se puede escoger entre tres casillas, alguna deja una pérdida positiva
-- para el rival. Los incrementos no tienen que sumar una cantidad determinada.
theorem spareAny (p q : V) (ne : q ≠ p) (ban : I) :
    ∃ i, i ≠ ban ∧ 2*(q i-p i) + 1 ≤ loss q p := by
  have big := positiveLoss ne
  apply Classical.byContradiction
  intro h
  have cap (i : I) : (if i=ban then 0 else loss q p) ≤ 2*(q i-p i)^2 := by
    have z := integerGap (q i-p i)
    split
    · omega
    · rename_i d
      have e : ¬ 2*(q i-p i)+1 ≤ loss q p := fun k => h ⟨i,d,k⟩
      omega
  have a := cap 0
  have b := cap 1
  have c := cap 2
  have d := cap 3
  have t : loss q p = (q 0-p 0)^2+(q 1-p 1)^2+(q 2-p 2)^2+(q 3-p 3)^2 := rfl
  have four : ∀ j : I, j=0 ∨ j=1 ∨ j=2 ∨ j=3 := by decide
  rcases four ban with k|k|k|k <;> subst ban <;> simp at a b c d <;> omega

private theorem witnessChange (p q : V) (j : I) :
    change p q (bump p j 1) = loss q p - 2*(q j - p j) := by
  have four : ∀ r : I, r=0 ∨ r=1 ∨ r=2 ∨ r=3 := by decide
  rcases four j with k|k|k|k <;> subst j <;> simp [change, loss, total, bump] <;> grind

theorem terminalGap (hp : box m p) (bound : total p + 1 = l) (cover : l ≤ u)
    (slots : ∃ i, ∀ j, p j=m → j=i) : Terminal m l u p := by
  intro r protects
  apply Classical.byContradiction
  intro ne
  obtain ⟨ban, cap⟩ := slots
  obtain ⟨j, free, large⟩ := spareAny p r ne ban
  have permitted : band m l u (bump p j 1) := by
    have s := bumpSum p j 1
    refine ⟨?_,by omega,by omega⟩
    intro i
    by_cases h : i=j
    · subst i
      have valid := hp j
      have room : p j ≠ m := fun h => free (cap j h)
      simp [bump]
      omega
    · simpa [bump,h] using hp i
  have trouble := protects _ permitted
  rw [witnessChange] at trouble
  omega

-- La selección calculada por el algoritmo de redondeo, incluso si el óptimo
-- compatible tiene que descartarse.
theorem selected (level : Level m l k p) (hu : u = min (4*m) (l+2)) (valid : l ≤ u)
    (proposal : best m l u p q t (band m l u)) :
    Prudent m l u p (if t ≤ 0 then q else grow m (chosen m l k p) p) := by
  have free := commonBest level valid
  have criterion : Repairable m l u p ↔ t ≤ 0 := safe_iff proposal
  split
  · rename_i ok
    exact ⟨proposal.1.1, fun x hx => Int.le_trans (proposal.2.1 x hx) ok,
           ⟨fun _ => criterion.mpr ok, fun _ => proposal.1⟩,terminalHit proposal.1⟩
  · rename_i fail
    let b := grow m (chosen m l k p) p
    have safe : Protects m l u p b := by
      obtain ⟨a,_,h⟩ := free.2.2 p level.hp
      have e : change p p a = 0 := by simp [change]
      rw [e] at h
      exact fun x hx => Int.le_trans (free.2.1 x hx) h
    have invalid : ¬ band m l u b := fun correct =>
      fail (criterion.mp ⟨b,correct,safe⟩)
    have gap : Terminal m l u b := by
      rcases classify level hu with yes|⟨low,_,h⟩
      · exact False.elim (invalid yes)
      · exact terminalGap free.1 low.symm valid h.slots
    exact ⟨free.1,safe,⟨fun ok => ⟨b,ok,safe⟩,
                fun can => False.elim (fail (criterion.mp can))⟩,gap⟩

private theorem reversal (m : Int) (r : V) : turn m (turn m r) = r := by
  funext i
  unfold turn
  omega

private theorem turnBox (m : Int) (x : V) (v : box m x) : box m (turn m x) := by
  intro i
  have h := v i
  unfold turn
  omega

theorem turnSafe (pr : Protects m l u p q) :
    Protects m (4*m-u) (4*m-l) (turn m p) (turn m q) := by
  intro x hx
  have old : band m l u (turn m x) := by
    apply (turn_band m l u (turn m x)).mp
    rwa [reversal]
  have k := pr _ old
  have e : change (turn m p) (turn m q) (turn m (turn m x)) = change p q (turn m x) := by
    simp only [change,turn_loss]
  rw [reversal] at e
  rwa [e]

private theorem unturnSafe (pr : Protects m (4*m-u) (4*m-l) (turn m p) q) :
    Protects m l u p (turn m q) := by
  have a := turnSafe pr
  rwa [reversal,show 4*m-(4*m-l)=l by omega,show 4*m-(4*m-u)=u by omega] at a

theorem turnPrudent (pr : Prudent m l u p q) :
    Prudent m (4*m-u) (4*m-l) (turn m p) (turn m q) := by
  refine ⟨turnBox m q pr.data,turnSafe pr.safe,?_,?_⟩
  · constructor
    · intro h
      exact ⟨turn m q,h,turnSafe pr.safe⟩
    · rintro ⟨r,hit,safe⟩
      have orig : band m l u (turn m r) := by
        apply (turn_band m l u (turn m r)).mp
        rwa [reversal]
      exact (turn_band m l u q).mpr (pr.match_iff.mpr ⟨_,orig,unturnSafe safe⟩)
  · intro r h
    have d := pr.stop (turn m r) (unturnSafe h)
    have a := congrArg (turn m) d
    rwa [reversal] at a

theorem upwardStop (hp : box m p) (low : total p ≤ l)
    (hu : u = min (4*m) (l+2)) (valid : l ≤ u) : ∃ z, Prudent m l u p z := by
  obtain ⟨n,lev,_,_,⟨r,hr⟩,_⟩ := rule hp low hu valid
  exact ⟨_, selected lev hu valid hr⟩

theorem alwaysStops (m y : Int) (p : V) (hp : box m p)
    (hy : -1 ≤ y ∧ y ≤ 4*m + 1) :
    ∃ z, Prudent m (max 0 (y-1)) (min (4*m) (y+1)) p z := by
  let l := max 0 (y-1)
  let u := min (4*m) (y+1)
  have lohi : 0 ≤ total p ∧ total p ≤ 4*m := by
    have a := hp 0
    have b := hp 1
    have c := hp 2
    have d := hp 3
    unfold total
    omega
  have valid : l ≤ u := by unfold l u; omega
  change ∃ z, Prudent m l u p z
  by_cases low : total p < l
  · exact upwardStop hp (by omega) (by simp only [l,u] at *; omega) valid
  by_cases high : u < total p
  · have eq : total (turn m p) = 4*m-total p := by simp only [total,turn]; omega
    have upper : 4*m-l=min (4*m) (4*m-u+2) := by simp only [l,u] at *; omega
    obtain ⟨r,hr⟩ := upwardStop (turnBox m p hp) (l:=4*m-u) (by omega) upper (by omega)
    have hit := turnPrudent hr
    rw [reversal,show 4*m-(4*m-l)=l by omega,show 4*m-(4*m-u)=u by omega] at hit
    exact ⟨_,hit⟩
  · have h : band m l u p := ⟨hp,by omega,by omega⟩
    have ok := stays m l u p
    exact ⟨p,hp,ok,⟨fun _ => ⟨p,h,ok⟩,fun _ => h⟩,terminalHit h⟩

-- G conserva la propuesta o entrega un punto de la banda sin perjudicar.
structure Gate (m l u : Int) (p g : V) : Prop where
  safe : Protects m l u p g
  choice : g=p ∨ band m l u g

theorem fixedHit (h : band m l u g) (next : Prudent m l u g z) : z=g :=
  terminalHit h z next.safe

theorem composition (hg : Gate m l u p g) (next : Prudent m l u g z) :
    Prudent m l u p z := by
  rcases hg.choice with keep|inBand
  · subst g
    exact next
  · have hz := fixedHit inBand next
    subst z
    exact ⟨inBand.1,hg.safe,⟨fun _ => ⟨g,inBand,hg.safe⟩,fun _ => inBand⟩,
           terminalHit inBand⟩

theorem sameCoverage (hg : Gate m l u p g) (direct : Prudent m l u p q)
    (next : Prudent m l u g z) :
    band m l u z ↔ band m l u q :=
  (composition hg next).match_iff.trans direct.match_iff.symm

theorem idempotent (first : Prudent m l u p q) (again : Protects m l u q z) : z=q :=
  first.stop _ again

theorem protectsBoth (hg : Gate m l u p g) (next : Prudent m l u g z) :
    Protects m l u p z ∧ Protects m l u g z :=
  ⟨protectsTrans hg.safe next.safe, next.safe⟩

theorem decomposition (f : V → V) (hg : Gate m l u p g)
    (next : Prudent m l u g (f g)) (x : V) :
    loss g x - loss (f g) x =
    (if (∀ i, g i = p i) then loss p x - loss (f p) x else 0) := by
  split
  · rename_i same
    rw [show g=p from funext same]
  · rename_i diff
    have ne : g ≠ p := fun eq => diff (fun i => congrFun eq i)
    have h := fixedHit (hg.choice.resolve_left ne) next
    rw [h,Int.sub_self]

end Vida.SafeRound

#print axioms Vida.SafeRound.stays
#print axioms Vida.SafeRound.protectsTrans
#print axioms Vida.SafeRound.terminalHit
#print axioms Vida.SafeRound.spareAny
#print axioms Vida.SafeRound.terminalGap
#print axioms Vida.SafeRound.selected
#print axioms Vida.SafeRound.turnSafe
#print axioms Vida.SafeRound.turnPrudent
#print axioms Vida.SafeRound.upwardStop
#print axioms Vida.SafeRound.alwaysStops
#print axioms Vida.SafeRound.fixedHit
#print axioms Vida.SafeRound.composition
#print axioms Vida.SafeRound.sameCoverage
#print axioms Vida.SafeRound.idempotent
#print axioms Vida.SafeRound.protectsBoth
#print axioms Vida.SafeRound.decomposition
