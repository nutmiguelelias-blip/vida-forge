import Sintesis

namespace Vida

abbrev Octeto := BitVec 8

def xorFicha : List Octeto → List Octeto → List Octeto
  | [], _ => []
  | x::xs, [] => x::xs
  | x::xs, y::ys => (x ^^^ y)::xorFicha xs ys

theorem xor_vuelve (original editado : List Octeto) :
    xorFicha (xorFicha original editado) editado = original := by
  induction original generalizing editado with
  | nil => simp [xorFicha]
  | cons x xs ih =>
    cases editado with
    | nil => rfl
    | cons y ys =>
      have h : x ^^^ y ^^^ y=x := by rw [BitVec.xor_assoc,BitVec.xor_self,BitVec.xor_zero]
      simp [xorFicha,h,ih]

theorem empalme (prefijo original edicion sufijo : List Octeto) :
    let y := prefijo ++ edicion ++ sufijo
    y.take prefijo.length ++ original ++ y.drop (y.length-sufijo.length)
      = prefijo ++ original ++ sufijo := by
  dsimp only
  have a : (prefijo ++ edicion ++ sufijo).take prefijo.length=prefijo := by
    rw [List.append_assoc,List.take_left]
  have b : (prefijo ++ edicion ++ sufijo).length-sufijo.length =
      (prefijo ++ edicion).length := by rw [List.length_append]; omega
  rw [a,b,List.drop_left]

def diferencias (previo : Octeto) : List Octeto → List Octeto
  | [] => []
  | x::xs => (x-previo)::diferencias x xs

def integrar (previo : Octeto) : List Octeto → List Octeto
  | [] => []
  | d::ds => (d+previo)::integrar (d+previo) ds

theorem fila_vuelve (xs : List Octeto) (p : Octeto) :
    integrar p (diferencias p xs) = xs := by
  induction xs generalizing p with
  | nil => rfl
  | cons x xs ih =>
    have h : x-p+p=x := BitVec.sub_add_cancel x p
    simp [diferencias,integrar,h,ih]

theorem canal_vuelve (x y : Octeto) : y+(x-y)=x := by rw [BitVec.add_comm,BitVec.sub_add_cancel]

-- Una salida plausible sigue siendo compatible con más de un original.
-- Una ficha adicional puede proporcionar justo la información que falta.
theorem crear_no_invierte :
    (∃ g : Firma → Bloque, ∀ y, (∃ x, ok 1 x ∧ C x=y) →
      ok 1 (g y) ∧ C (g y)=y) ∧
    (¬ ∃ g : Firma → Bloque, ∀ x, ok 1 x → g (C x)=x) ∧
    Minimo (fun x => ok 1 x ∧ C x=(2,1,1)) 1 := by
  constructor
  · refine ⟨fun y => restaurar y (L 1 y),?_⟩
    rintro y ⟨⟨a,b,c,d⟩,h,rfl⟩
    refine ⟨?_,MeasuredBlock.compatible _ _ _ _⟩
    simp only [ok,Caja,MeasuredBlock.valid,C,L,MeasuredBlock.measure,MeasuredBlock.lower,
      restaurar,MeasuredBlock.restore] at *
    omega
  constructor
  · rintro ⟨g,h⟩
    have a := h (1,0,0,1) (by unfold ok Caja MeasuredBlock.valid; decide)
    have b := h (0,1,1,0) (by unfold ok Caja MeasuredBlock.valid; decide)
    change g (2,1,1)=_ at a b
    rw [a] at b
    contradiction
  · apply minimo (cuentaC 1 (2,1,1))
    unfold Umbral
    decide +kernel

theorem foto_minimo (e k : Nat) :
    (∃ f, distingue 1 e f ∧ niveles f e k) ↔ 33554176*(2*e+1) ≤ k := by
  rw [show (1:Int)=((1:Nat):Int) by rfl, ley_foto 1 e k]
  constructor
  · intro h
    have u := h 509
    rw [peor_ventana.1] at u
    exact u
  exact fun h i => Nat.le_trans (Nat.mul_le_mul_right _ (peor_ventana.2 i)) h

end Vida
