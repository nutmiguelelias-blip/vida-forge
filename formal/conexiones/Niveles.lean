import Anchura

namespace Vida

-- Con la suma incierta se pueden reutilizar los mismos índices cada
-- tres sumas. Las dos sumas vecinas tienen 256 opciones menos.
def tramo (s : Nat) : Nat :=
  if s%3=0 then 0 else if s%3=1 then 11184896 else 22369536

def tope (s : Nat) : Nat := if s%3=0 then 11184896 else 11184640

set_option maxHeartbeats 5000000 in
set_option maxRecDepth 6500 in
theorem topes_exactos (s : Nat) (h : s ≤ 1020) : valorS 255 s ≤ tope s := by
  have u : todos (fun j => decide (valorS 255 j ≤ tope j)) 1021=true := by decide +kernel
  exact of_decide_eq_true (caso u s (by omega))

theorem tramo_cabe {s i : Nat} (h : i < tope s) : tramo s+i < 33554176 := by
  unfold tramo tope at *
  split at h <;> (repeat' first | split) <;> omega

theorem separa_tramos {s t i j : Nat} (lo : s ≤ t+2) (hi : t ≤ s+2)
    (a : i < tope s) (b : j < tope t) (h : tramo s+i = tramo t+j) :
    s=t ∧ i=j := by
  unfold tramo tope at *
  split at a <;> split at b <;> (repeat' first | split at h) <;> omega

-- Escogemos una numeración en cada suma. Aquí solo importa que existe.
theorem agenda :
    ∃ f : Bloque → Nat, (∀ x, ok 255 x → f x < 33554176) ∧
      ∀ x y, ok 255 x → ok 255 y → total x ≤ total y+2 → total y ≤ total x+2 →
        f x=f y → x=y := by
  let enc := fun s => Classical.choose (sumaBloque s)
  have info (s : Nat) : ∃ d : Nat → Bloque,
      ∀ x, ok 255 x ∧ total x=s → enc s x < valorS 255 s ∧ d (enc s x)=x := by
    obtain ⟨d,a,_⟩ := Classical.choose_spec (sumaBloque s)
    exact ⟨d,a⟩
  let num := fun x => (total x).toNat
  have rango (x : Bloque) (h : ok 255 x) : total x=(num x:Int) ∧ num x ≤ 1020 := by
    unfold num total
    unfold ok Caja MeasuredBlock.valid at h
    omega
  have cota' (x : Bloque) (h : ok 255 x) : enc (num x) x < tope (num x) := by
    obtain ⟨_,g⟩ := info (num x)
    exact Nat.lt_of_lt_of_le (g x ⟨h,(rango x h).1⟩).1 (topes_exactos _ (rango x h).2)
  refine ⟨fun x => tramo (num x) + enc (num x) x,fun x h => tramo_cabe (cota' x h),?_⟩
  intro x y hx hy lo hi h
  have a := (rango x hx).1
  have b := (rango y hy).1
  obtain ⟨e,u⟩ := separa_tramos (by omega) (by omega) (cota' x hx) (cota' y hy) h
  rw [← e] at u b
  obtain ⟨d,g⟩ := info (num x)
  exact (g x ⟨hx,a⟩).2.symm.trans ((congrArg d u).trans (g y ⟨hy,b⟩).2)

theorem minimo_niveles (e : Int) (he : 0 ≤ e) :
    let n := 33554176*(2*e+1).toNat
    (∃ f, distingue 1 e f ∧ niveles f e n) ∧
    (∀ f k, distingue 1 e f → niveles f e k → n ≤ k) := by
  dsimp only
  constructor
  · obtain ⟨f,cap,sep⟩ := agenda
    refine ⟨fun x => (2*e+1)*(f x:Int),?_,e,?_⟩
    · intro x y hx hy l k i j l1 l2 k1 k2 su i1 i2 j1 j2 eq
      have h := redondeo e (f x) i he i1 i2
      rw [eq,redondeo e (f y) j he j1 j2] at h
      exact sep x y hx hy (by omega) (by omega) (by omega)
    · intro x hx i lo hi
      have a := cap x hx
      have b := Int.mul_nonneg (show 0 ≤ 2*e+1 by omega) (show 0 ≤ (f x:Int) by omega)
      have u := Int.mul_le_mul_of_nonneg_left (show (f x:Int) ≤ 33554175 by omega)
        (show 0 ≤ 2*e+1 by omega)
      simp only [Int.natCast_mul]
      omega
  · intro f k d h
    have z := embudo_niveles (s:=510) tres_sumas (e:=e) (r:=1) (k:=k) (f:=f)
    rw [show 2*e+1=e-(-e)+1 by omega]
    apply z _ d h
    rintro x (h|h|h) <;> exact ⟨h.1,by omega,by omega⟩

theorem exacto_100662528 :
    (∃ f, distingue 1 1 f ∧ niveles f 1 100662528) ∧
    (∀ f k, distingue 1 1 f → niveles f 1 k → 100662528 ≤ k) :=
  minimo_niveles 1 (by decide)

end Vida
