/- G29. Cada posición tiene un riesgo natural (por ejemplo, el numerador
   antes de dividir por 24). La pérdida total es la suma de pérdidas locales.
   Cada consulta cuesta una unidad y su respuesta exacta anula ese término.
   Las pérdidas posibles se combinan libremente entre posiciones. Esto es
   independencia de restricciones, sin hipótesis sobre probabilidades.
   No se verifica aquí el cálculo de los máximos ni la ordenación de NumPy. -/
import Init

namespace AskLargest

structure Block where
  possible : Nat → Prop
  risk : Nat
  attained : possible risk
  upper : ∀ n, possible n → n ≤ risk

-- Se permiten datos repetidos. La etiqueta distingue posiciones con empate.
structure Site extends Block where
  index : Nat

abbrev Query := Site → Bool

def count (q : Query) : List Site → Nat
  | [] => 0
  | b :: bs => (if q b then 1 else 0) + count q bs

def residual (q : Query) : List Site → Nat
  | [] => 0
  | b :: bs => (if q b then 0 else b.risk) + residual q bs

-- El conjunto de totales se construye con todas las combinaciones locales.
def feasible (q : Query) : List Site → Nat → Prop
  | [], n => n = 0
  | b :: bs, n => ∃ x y, b.possible x ∧ feasible q bs y ∧
      n = (if q b then 0 else x) + y

theorem exactWorst (q : Query) (bs : List Site) :
    feasible q bs (residual q bs) ∧
    ∀ n, feasible q bs n → n ≤ residual q bs := by
  induction bs with
  | nil => simp [feasible, residual]
  | cons b bs ih =>
    constructor
    · exact ⟨b.risk, residual q bs, b.attained, ih.1, rfl⟩
    · intro n hn
      obtain ⟨x, y, hx, hy, rfl⟩ := hn
      apply Nat.add_le_add _ (ih.2 y hy)
      split
      · exact Nat.le_refl _
      · exact b.upper x hx

-- Un umbral común caracteriza la selección de los mayores. En caso de
-- empate con el umbral, cualquiera de las dos decisiones es admisible.
def Largest (q : Query) (t : Nat) (bs : List Site) : Prop :=
  ∀ b ∈ bs, if q b then t ≤ b.risk else b.risk ≤ t

-- Al cobrar t por consulta, la decisión óptima se toma sitio por sitio.
theorem charged (q other : Query) (t : Nat) (bs : List Site)
    (h : Largest q t bs) :
    residual q bs + count q bs * t ≤ residual other bs + count other bs * t := by
  induction bs with
  | nil => simp [residual, count]
  | cons b bs ih =>
    have hb := h b (by simp)
    have tail := ih (fun a ha => h a (List.mem_cons_of_mem _ ha))
    simp only [residual, count, Nat.add_mul]
    cases eq : q b <;> cases other b <;>
      simp [eq] at hb ⊢ <;> omega

-- Cubre también rivales que gastan menos de las k consultas disponibles.
theorem minimax (q other : Query) (t k : Nat) (bs : List Site)
    (h : Largest q t bs) (spent : count q bs = k) (budget : count other bs ≤ k) :
    residual q bs ≤ residual other bs := by
  have a := charged q other t bs h
  have b := Nat.mul_le_mul_right t budget
  rw [spent] at a
  omega

#print axioms exactWorst
#print axioms charged
#print axioms minimax

end AskLargest
