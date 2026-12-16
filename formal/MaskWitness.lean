import DualBand

/-!
Prueba del criterio matemático del buscador de empates del navegador.
El verificador ordena los pesos, usa B=A+p, C=A+q y D=A+w,
y rechaza de inmediato pesos con separación menor que tres.
Aquí se justifica el único candidato V por (T,U,d) cuando q ≥ 6.
-/
namespace Vida.BandaDoble

def candidatoV (A p q w T U d : Int) := (w*d+A*T-p*U+2)/q

def Pasa (A p q w : Int) :=
  ∀ T U d : Int, -2 ≤ T → T ≤ 2 → -255 ≤ U → U ≤ 255 → 0 ≤ d → d ≤ 255 →
    let V := candidatoV A p q w T U d
    let a := T+U+V-d
    (-255 ≤ V) → V ≤ 255 → -255 ≤ a → a ≤ 255 →
    -2 ≤ p*U+q*V-w*d-A*T → p*U+q*V-w*d-A*T ≤ 2 →
    a = 0 ∧ U = 0 ∧ V = 0 ∧ d = 0

variable {A p q w : Int}

theorem unico_cociente (hq : 6 ≤ q) {T U V d : Int}
    (e : -2 ≤ p*U+q*V-w*d-A*T ∧ p*U+q*V-w*d-A*T ≤ 2) :
    candidatoV A p q w T U d = V := by
  have h := show 0 < q by omega
  have low : V ≤ candidatoV A p q w T U d := by
    unfold candidatoV
    apply (Int.le_ediv_iff_mul_le h).mpr
    rw [Int.mul_comm V q]
    omega
  have high : candidatoV A p q w T U d < V+1 := by
    unfold candidatoV
    apply (Int.ediv_lt_iff_lt_mul h).mpr
    rw [Int.add_mul, Int.one_mul, Int.mul_comm V q]
    omega
  omega

theorem ecuacion (A p q w T U V d : Int) :
    A*(T+U+V-d)+(A+p)*(-U)+(A+q)*(-V)+(A+w)*d =
      -(p*U+q*V-w*d-A*T) := by grind

theorem completa (h : DosRuidos 255 1 1 A (A+p) (A+q) (A+w)) :
    Pasa A p q w := by
  intro T U d t1 t2 u1 u2 d1 d2 V a v1 v2 a1 a2 z1 z2
  have he := ecuacion A p q w T U V d
  have x := sin_colision h a (-U) (-V) d (by omega)
    (by unfold a; omega) (by unfold a; rw [he]; omega)
  omega

theorem descarta_diferencia (hq : 6 ≤ q) (h : Pasa A p q w)
    (a b c d : Int)
    (r : -255 ≤ a ∧ a ≤ 255 ∧ -255 ≤ b ∧ b ≤ 255 ∧
          -255 ≤ c ∧ c ≤ 255 ∧ 0 ≤ d ∧ d ≤ 255)
    (s : -2 ≤ a+b+c+d ∧ a+b+c+d ≤ 2)
    (e : -2 ≤ A*a+(A+p)*b+(A+q)*c+(A+w)*d ∧
         A*a+(A+p)*b+(A+q)*c+(A+w)*d ≤ 2) :
    a=0 ∧ b=0 ∧ c=0 ∧ d=0 := by
  let T := a+b+c+d
  have x : A*a+(A+p)*b+(A+q)*c+(A+w)*d =
      -(p*(-b)+q*(-c)-w*d-A*T) := by unfold T; grind
  have u : candidatoV A p q w T (-b) d = -c := unico_cociente hq (by omega)
  have y := h T (-b) d s.1 s.2 (by omega) (by omega) (by omega) (by omega)
  dsimp only at y
  rw [u] at y
  have z : T+ -b+ -c-d=a := by unfold T; omega
  rw [z] at y
  have k := y (by omega) (by omega) (by omega) (by omega) (by omega) (by omega)
  omega

theorem suficiente (hq : 6 ≤ q) (h : Pasa A p q w) :
    DosRuidos 255 1 1 A (A+p) (A+q) (A+w) := by
  intro a b c d x y z u l k i j t1 t2 l1 l2 k1 k2 s i1 i2 j1 j2 e
  unfold Caja MeasuredBlock.valid at t1 t2
  by_cases hd : u ≤ d
  · have eq : A*(a-x)+(A+p)*(b-y)+(A+q)*(c-z)+(A+w)*(d-u) = j-i := by grind
    have := descarta_diferencia hq h (a-x) (b-y) (c-z) (d-u)
        (by omega) (by omega) (by omega)
    omega
  · have eq : A*(x-a)+(A+p)*(y-b)+(A+q)*(z-c)+(A+w)*(u-d) = i-j := by grind
    have := descarta_diferencia hq h (x-a) (y-b) (z-c) (u-d)
        (by omega) (by omega) (by omega)
    omega

theorem criterio_visor (hq : 6 ≤ q) :
    Pasa A p q w ↔ DosRuidos 255 1 1 A (A+p) (A+q) (A+w) :=
  ⟨suficiente hq,completa⟩

theorem casos_visor : 5*511*256=654080 := by decide +kernel

end Vida.BandaDoble

#print axioms Vida.BandaDoble.unico_cociente
#print axioms Vida.BandaDoble.ecuacion
#print axioms Vida.BandaDoble.completa
#print axioms Vida.BandaDoble.descarta_diferencia
#print axioms Vida.BandaDoble.suficiente
#print axioms Vida.BandaDoble.criterio_visor
#print axioms Vida.BandaDoble.casos_visor
