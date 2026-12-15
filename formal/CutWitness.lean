import CertifiedChange

/- G29. Construcción entera del certificado. Las coordenadas se numeran desde 0. -/
namespace CertifiedChange

def weights (p q : Block) : Block := fun i => p i - q i

def descending (w : Block) : Prop :=
  w 0 ≥ w 1 ∧ w 1 ≥ w 2 ∧ w 2 ≥ w 3

-- Cada peso estrictamente positivo aporta M al total sin restricciones de suma.
def preferred (M : Int) (w : Block) : Int :=
  total fun i => if 0 < w i then M else 0

def budget (M L U : Int) (w : Block) : Int :=
  max L (min U (preferred M w))

def start (M : Int) (i : Fin 4) : Int := (i.val : Int) * M

def fill (M s : Int) : Block := fun i => max 0 (min M (s - start M i))

-- En una frontera interior se toma la celda siguiente. En 4M se toma la última.
def pivot (M s : Int) : Fin 4 :=
  if s < M then 0 else if s < 2*M then 1 else if s < 3*M then 2 else 3

def threshold (M s : Int) (w : Block) : Int :=
  if s = preferred M w then 0 else w (pivot M s)

variable {M L U s : Int} {w p q : Block}

private theorem finite4 (i : Fin 4) : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 := by omega

private theorem preferredBounds (hm : 1 ≤ M) (hw : descending w) (i : Fin 4) :
    (0 < w i → start M i + M ≤ preferred M w) ∧
    (w i ≤ 0 → preferred M w ≤ start M i) := by
  unfold descending at hw
  rcases finite4 i with rfl | rfl | rfl | rfl <;>
    simp [start, preferred, total] <;> (repeat' split) <;> omega

private theorem pivotBounds (hs : 0 ≤ s) (he : s ≤ 4*M) :
    start M (pivot M s) ≤ s ∧ s ≤ start M (pivot M s) + M ∧
    (s < 4*M → s < start M (pivot M s) + M) := by
  unfold pivot
  (repeat' split) <;> simp [start] <;> omega

private theorem ordered (hm : 1 ≤ M) (hw : descending w) (i j : Fin 4)
    (h : w j < w i) : start M i + M ≤ start M j := by
  unfold descending at hw
  rcases finite4 i with rfl | rfl | rfl | rfl <;>
    rcases finite4 j with rfl | rfl | rfl | rfl <;> simp [start] <;> omega

theorem fill_total (hm : 1 ≤ M) (hs : 0 ≤ s) (he : s ≤ 4*M) :
    total (fill M s) = s := by
  simp [total, fill, start]
  omega

theorem sortedCut (hm : 1 ≤ M) (hl : 0 ≤ L) (hlu : L ≤ U) (hu : U ≤ 4*M)
    (hw : descending (weights p q)) :
    let w := weights p q
    let s := budget M L U w
    Cut M L U (threshold M s w) p q (fill M s) := by
  let w := weights p q
  let s := budget M L U w
  have b : L ≤ s ∧ s ≤ U := by unfold s budget; omega
  have pb := pivotBounds (M := M) (show 0 ≤ s by omega) (by omega)
  have tb := fill_total hm (show 0 ≤ s by omega) (by omega)
  have pref := preferredBounds hm hw (pivot M s)
  change (0 < w _ → _ ≤ preferred M w) ∧ (w _ ≤ 0 → preferred M w ≤ _) at pref
  have last : start M (pivot M s) + M ≤ 4*M := by
    rcases finite4 (pivot M s) with a | a | a | a <;> rw [a] <;> simp [start] <;> omega
  change Cut M L U (threshold M s w) p q (fill M s)
  constructor
  · refine ⟨fun i => ?_, by omega, by omega⟩
    unfold fill
    omega
  · intro i
    change threshold M s w < w i → _
    unfold threshold fill
    split
    · intro hi
      have k := (preferredBounds hm hw i).1 hi
      change _ ≤ preferred M w at k
      omega
    · intro hi
      have k := ordered hm hw i (pivot M s) hi
      omega
  · intro i
    change w i < threshold M s w → _
    unfold threshold fill
    split
    · intro hi
      have k := (preferredBounds hm hw i).2 (Int.le_of_lt hi)
      change preferred M w ≤ _ at k
      omega
    · intro hi
      have k := ordered hm hw (pivot M s) i hi
      omega
  · intro h
    unfold threshold at h
    have bd : s = max L (min U (preferred M w)) := rfl
    split at h <;> omega
  · intro h
    unfold threshold at h
    have bd : s = max L (min U (preferred M w)) := rfl
    split at h <;> omega

theorem sortedMaximum (hm : 1 ≤ M) (hl : 0 ≤ L) (hlu : L ≤ U) (hu : U ≤ 4*M)
    (hw : descending (weights p q)) {x : Block} (hx : compatible M L U x) :
    damage p q x ≤ damage p q (fill M (budget M L U (weights p q))) :=
  maximum (sortedCut hm hl hlu hu hw) hx


-- Red de ordenación de cuatro posiciones. Se deshacen los intercambios
-- en orden inverso para devolver el testigo a las coordenadas originales.
private def exchange (i j k : Fin 4) : Fin 4 :=
  if k = i then j else if k = j then i else k

private def arrange (i j : Fin 4) (w : Block) : Block :=
  if w i < w j then w ∘ exchange i j else w

private def solveStep (i j : Fin 4) (next : Block → Int × Block)
    (w : Block) : Int × Block :=
  let ans := next (arrange i j w)
  (ans.1, if w i < w j then ans.2 ∘ exchange i j else ans.2)

private def finish (M L U : Int) (w : Block) : Int × Block :=
  let s := budget M L U w
  (threshold M s w, fill M s)

def witness (M L U : Int) (p q : Block) : Int × Block :=
  solveStep 0 1 (solveStep 2 3 (solveStep 0 2 (solveStep 1 3 (solveStep 1 2
    (finish M L U))))) (weights p q)

private theorem network (w : Block) :
    descending (arrange 1 2 (arrange 1 3 (arrange 0 2 (arrange 2 3 (arrange 0 1 w))))) := by
  let a := arrange 0 1 w
  have ha : a 1 ≤ a 0 := by
    unfold a arrange
    split <;> (try simp [Function.comp, exchange]) <;> omega
  let b := arrange 2 3 a
  have hb : b 1 ≤ b 0 ∧ b 3 ≤ b 2 := by
    unfold b arrange
    split <;> (try simp [Function.comp, exchange]) <;> omega
  let c := arrange 0 2 b
  have hc : c 1 ≤ c 0 ∧ c 2 ≤ c 0 ∧ c 3 ≤ c 0 ∧
      (c 1 ≤ c 2 ∨ c 3 ≤ c 2) := by
    unfold c arrange
    split <;> (try simp [Function.comp, exchange]) <;> omega
  let d := arrange 1 3 c
  have hd : d 1 ≤ d 0 ∧ d 2 ≤ d 0 ∧ d 3 ≤ d 1 ∧ d 3 ≤ d 2 := by
    unfold d arrange
    split <;> (try simp [Function.comp, exchange]) <;> omega
  change descending (arrange 1 2 d)
  unfold descending arrange
  split <;> (try simp [Function.comp, exchange]) <;> omega

private def certified (M L U : Int) (w : Block) (answer : Int × Block) : Prop :=
  Cut M L U answer.1 w (fun _ => 0) answer.2

private theorem step (i j : Fin 4) {next : Block → Int × Block}
    (ht : ∀ z : Block, total (z ∘ exchange i j) = total z)
    (h : certified M L U (arrange i j w) (next (arrange i j w))) :
    certified M L U w (solveStep i j next w) := by
  dsimp only [certified, solveStep]
  split
  next lt =>
    have inv (k : Fin 4) : exchange i j (exchange i j k) = k := by
      unfold exchange
      grind
    have eq : ∀ k, arrange i j w (exchange i j k) = w k := by
      intro k
      simp [arrange, lt, Function.comp, inv]
    constructor
    · refine ⟨fun k => h.valid.1 (exchange i j k), ?_⟩
      rw [ht]
      exact h.valid.2
    · intro k hk
      have a := h.full (exchange i j k)
      rw [eq] at a
      exact a hk
    · intro k hk
      have a := h.empty (exchange i j k)
      rw [eq] at a
      exact a hk
    · intro hk
      rw [ht]
      exact h.upper hk
    · intro hk
      rw [ht]
      exact h.lower hk
  next ge =>
    simp only [arrange, ge, certified] at h ⊢
    exact h

theorem witnessCut (hm : 1 ≤ M) (hl : 0 ≤ L) (hlu : L ≤ U) (hu : U ≤ 4*M)
    (p q : Block) :
    Cut M L U (witness M L U p q).1 p q (witness M L U p q).2 := by
  have proof : certified M L U (weights p q) (witness M L U p q) := by
    unfold witness
    apply step 0 1 (by intro z; simp [total, Function.comp, exchange]; omega)
    apply step 2 3 (by intro z; simp [total, Function.comp, exchange]; omega)
    apply step 0 2 (by intro z; simp [total, Function.comp, exchange]; omega)
    apply step 1 3 (by intro z; simp [total, Function.comp, exchange]; omega)
    apply step 1 2 (by intro z; simp [total, Function.comp, exchange]; omega)
    have sorted := network (weights p q)
    generalize arrange 1 2 _ = v at sorted ⊢
    have e : weights v (fun _ => 0) = v := by funext i; simp [weights]
    have hw : descending (weights v (fun _ => 0)) := e.symm ▸ sorted
    have cert := sortedCut hm hl hlu hu hw
    dsimp only at cert
    rw [e] at cert
    exact cert
  refine ⟨proof.valid, ?_, ?_, proof.upper, proof.lower⟩
  · intro i hi
    exact proof.full i (by simpa only [weights, Int.sub_zero] using hi)
  · intro i hi
    exact proof.empty i (by simpa only [weights, Int.sub_zero] using hi)

theorem witnessMaximum (hm : 1 ≤ M) (hl : 0 ≤ L) (hlu : L ≤ U) (hu : U ≤ 4*M)
    (p q : Block) {x : Block} (hx : compatible M L U x) :
    damage p q x ≤ damage p q (witness M L U p q).2 :=
  maximum (witnessCut hm hl hlu hu p q) hx

theorem existsCut (hm : 1 ≤ M) (hl : 0 ≤ L) (hlu : L ≤ U) (hu : U ≤ 4*M)
    (p q : Block) :
    ∃ t z, Cut M L U t p q z ∧ ∀ x, compatible M L U x → damage p q x ≤ damage p q z :=
  ⟨_, _, witnessCut hm hl hlu hu p q, fun _ hx => witnessMaximum hm hl hlu hu p q hx⟩

-- Comprobaciones por reducción en el núcleo. Pesos en orden original (−1, 2, −2, 1).
private def exampleBlock : Block := fun i => if i = 0 then 1 else if i = 1 then 4
    else if i = 2 then 0 else 3

example :
    let r := witness 4 0 5 exampleBlock (fun _ => 2)
    (r.1, r.2 0, r.2 1, r.2 2, r.2 3) = (1, 0, 4, 0, 1) := by decide

example :
    let r := witness 4 13 16 exampleBlock (fun _ => 2)
    (r.1, r.2 0, r.2 1, r.2 2, r.2 3) = (-2, 4, 4, 1, 4) := by decide

#print axioms existsCut
#print axioms sortedCut
#print axioms sortedMaximum
#print axioms witnessCut
#print axioms witnessMaximum
end CertifiedChange
