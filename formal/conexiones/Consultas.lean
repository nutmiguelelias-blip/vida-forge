import Costes

namespace Vida.Consultas
open Vida

-- Un número de 0 a 15 codifica el bloque por sus cuatro bits.
def suma4 (x : Nat) := x%2 + (x/2)%2 + (x/4)%2 + (x/8)%2
def respuesta (x a : Nat) := suma4 (x &&& a)
def grupo (s : Nat) := (List.range 16).filter (fun x => suma4 x == s)
def rama (xs : List Nat) (q r : Nat) := xs.filter (fun x => respuesta x q == r)

theorem rango (x a : Nat) : respuesta x a < 5 := by unfold respuesta suma4; omega

/-- Exactitud en cada hoja, coste total sobre los candidatos y presupuesto
    de profundidad. Las ramas vacías cuestan cero. -/
inductive Plan : List Nat → Nat → Nat → Prop where
  | hoja {xs d} (h : xs.length ≤ 1) : Plan xs d 0
  | paso {xs d q} (hq : q < 16) (t : Nat → Nat)
      (h : ∀ r, r<5 → Plan (rama xs q r) d (t r)) : Plan xs (d+1) (xs.length+suma t 5)

theorem sumar {f g : Nat → Nat} {n : Nat} (h : ∀ i, i<n → f i ≤ g i) :
    suma f n ≤ suma g n := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih => exact Nat.add_le_add (ih (fun i hi => h i (by omega))) (h n (by omega))

theorem termino {f : Nat → Nat} {i n : Nat} (h : i<n) : f i ≤ suma f n := by
  induction n with
  | zero => omega
  | succ n ih =>
    rw [suma]
    by_cases e : i=n
    · subst i; omega
    have := ih (by omega)
    omega

theorem simple {xs d c} (h : Plan xs d c) (hx : 1 < xs.length) : xs.length ≤ c := by
  cases h with
  | hoja l => omega
  | paso => omega

def resuelve (xs : List Nat) (q : Nat) :=
  todos (fun r => decide ((rama xs q r).length ≤ 1)) 5
def dificil (xs : List Nat) := todos (fun q => !(resuelve xs q)) 16
def inferior (xs : List Nat) :=
  if xs.length ≤ 1 then 0 else xs.length + if dificil xs then 2 else 0

theorem certificar {p : Nat → Bool} {n : Nat} (h : ∀ i, i<n → p i = true) : todos p n = true := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [todos,Bool.and_eq_true]
    exact ⟨h n (by omega),ih (fun i hi => h i (by omega))⟩

theorem dos_pasos {xs d c} (h : Plan xs d c) : inferior xs ≤ c := by
  unfold inferior
  split
  · omega
  next hl =>
    cases h with
    | hoja u => omega
    | @paso xs d q hq t sub =>
      split
      next hd =>
        by_cases hs : suma t 5 < 2
        · have hq' : resuelve xs q = true := by
            apply certificar
            intro i hi
            simp only [decide_eq_true_eq]
            have hi' := termino (f:=t) hi
            by_cases r : 1 < (rama xs q i).length
            · have := simple (sub i hi) r; omega
            omega
          have hn := caso hd q hq
          simp [hq'] at hn
        omega
      · omega

def piso (xs : List Nat) (q : Nat) := xs.length + suma (fun r => inferior (rama xs q r)) 5

theorem cota (xs : List Nat) {d c k : Nat} (h : Plan xs d c)
    (l : 1 < xs.length) (pr : todos (fun q => decide (k ≤ piso xs q)) 16 = true) : k ≤ c := by
  cases h with
  | hoja t => omega
  | @paso _ _ q hq t sub =>
    have v : k ≤ piso xs q := of_decide_eq_true (caso pr q hq)
    exact Nat.le_trans v (Nat.add_le_add_left (sumar (g:=t)
      (fun r hr => dos_pasos (sub r hr))) _)

set_option maxHeartbeats 2000000

theorem costes {d a b c : Nat} (h1 : Plan (grupo 1) d a) (h2 : Plan (grupo 2) d b)
    (h3 : Plan (grupo 3) d c) : 8 ≤ a ∧ 12 ≤ b ∧ 8 ≤ c :=
  ⟨cota _ h1 (by decide) (by decide +kernel),
   cota _ h2 (by decide) (by decide +kernel),
   cota _ h3 (by decide) (by decide +kernel)⟩

theorem sin_consulta {xs c} (h : Plan xs 0 c) : xs.length ≤ 1 := by
  cases h with | hoja l => exact l

theorem profundidad {xs d c} (h : Plan xs d c) (hd : d ≤ 1) (test : dificil xs = true) :
    xs.length ≤ 1 := by
  cases h with
  | hoja l => exact l
  | @paso _ d q hq t sub =>
    have e : d=0 := by omega
    subst d
    have r : resuelve xs q = true := by
      apply certificar
      intro i hi
      exact decide_eq_true (sin_consulta (sub i hi))
    have hn := caso test q hq
    simp [r] at hn

theorem tres_necesarias {d c} (h : Plan (grupo 2) d c) : 3 ≤ d := by
  have pr : todos (fun q => !(todos (fun r =>
    !dificil (rama (grupo 2) q r) || decide ((rama (grupo 2) q r).length ≤ 1)) 5)) 16 = true :=
    by decide +kernel
  cases h with
  | hoja l =>
      have : (grupo 2).length=6 := by decide
      omega
  | @paso _ j q hq t sub =>
    by_cases h : j ≤ 1
    · have bad := caso pr q hq
      have ok : todos (fun r =>
          !dificil (rama (grupo 2) q r) || decide ((rama (grupo 2) q r).length ≤ 1)) 5 = true := by
        apply certificar
        intro i hi
        by_cases u : dificil (rama (grupo 2) q i) = true
        · simp [profundidad (sub i hi) h u]
        · simp [u]
      simp [ok] at bad
    omega

-- Política explícita. Detenerse tan pronto como quede a lo sumo un candidato.
def gasto (xs : List Nat) : List Nat → Nat
  | [] => 0
  | q::qs => if xs.length ≤ 1 then 0 else xs.length + suma (fun r => gasto (rama xs q r) qs) 5
def valido (xs : List Nat) : List Nat → Bool
  | [] => decide (xs.length ≤ 1)
  | q::qs => decide (xs.length ≤ 1) ||
    (decide (q<16) && todos (fun r => valido (rama xs q r) qs) 5)

theorem politica (xs qs : List Nat) (h : valido xs qs = true) :
    Plan xs qs.length (gasto xs qs) := by
  induction qs generalizing xs with
  | nil => exact Plan.hoja (of_decide_eq_true h)
  | cons q qs ih =>
    rw [gasto,List.length_cons]
    split
    next e => exact Plan.hoja e
    next e =>
      simp only [valido,decide_eq_false e,Bool.false_or,Bool.and_eq_true,decide_eq_true_eq] at h
      exact Plan.paso h.1 _ (fun i hi => ih _ (caso h.2 i hi))

theorem fijas : valido (grupo 0) [3,5,1] = true ∧ valido (grupo 1) [3,5,1]=true ∧
    valido (grupo 2) [3,5,1]=true ∧ valido (grupo 3) [3,5,1]=true ∧
    valido (grupo 4) [3,5,1]=true := by decide +kernel

def Lograble (d total : Nat) :=
  ∃ a b c e f, Plan (grupo 0) d a ∧ Plan (grupo 1) d b ∧ Plan (grupo 2) d c ∧
    Plan (grupo 3) d e ∧ Plan (grupo 4) d f ∧ a+b+c+e+f=total

theorem adaptacion :
    Lograble 3 28 ∧ ∀ d total, Lograble d total → 3 ≤ d ∧ 28 ≤ total := by
  constructor
  · obtain ⟨h0,h1,h2,h3,h4⟩ := fijas
    exact ⟨_,_,_,_,_,politica _ _ h0,politica _ _ h1,politica _ _ h2,
      politica _ _ h3,politica _ _ h4, by decide +kernel⟩
  · rintro d total ⟨a,b,c,e,f,_,p,q,r,_,t⟩
    have := costes p q r
    exact ⟨tres_necesarias q,by omega⟩

theorem no_dos_fijas (p q : Nat) : valido (grupo 2) [p,q] ≠ true := by
  intro h
  have := tres_necesarias (politica _ _ h)
  simp at this

theorem grupos : (List.range 5).map (fun i => (grupo i).length) = [1,4,6,4,1] := by decide +kernel

end Vida.Consultas
