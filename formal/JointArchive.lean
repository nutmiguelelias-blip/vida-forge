import Ficha

/-!
Archivo conjunto posterior a la medición.
Las lecturas llegan juntas al archivador. Los dos errores son enteros
independientes de radio uno y los extremos se conservan sin saturación.
La prueba no cambia las cotas de dos campos separados.
-/
namespace Vida.Archivo

abbrev Caso := Bloque × Int × Int
abbrev Par := Int × Int

def valido (z : Caso) : Prop :=
  ok 255 z.1 ∧ (-1 ≤ z.2.1 ∧ z.2.1 ≤ 1) ∧ (-1 ≤ z.2.2 ∧ z.2.2 ≤ 1)

def medir (f : Bloque → Int) (z : Caso) : Par :=
  (total z.1 + z.2.1, f z.1 + z.2.2)

def posible (f : Bloque → Int) (w : Par) : Prop :=
  ∃ z, valido z ∧ medir f z = w

theorem casos : Cuenta valido 38654705664 := by
  exact producto (cuentaBloques 255) (producto (intervalo (-1) 1) (intervalo (-1) 1))

/-- El mismo par solo es posible para el mismo bloque y los mismos errores. -/
theorem separa {f : Bloque → Int} (hf : distingue 1 1 f)
    {a b : Caso} (ha : valido a) (hb : valido b) (he : medir f a = medir f b) :
    a = b := by
  rcases a with ⟨x, da, ea⟩
  rcases b with ⟨y, db, eb⟩
  simp only [valido, medir, Prod.mk.injEq] at ha hb he
  have hxy := hf x y ha.1 hb.1 da db ea eb
    ha.2.1.1 ha.2.1.2 hb.2.1.1 hb.2.1.2 he.1
    ha.2.2.1 ha.2.2.2 hb.2.2.1 hb.2.2.2 he.2
  subst y
  have hd : da = db := Int.add_left_cancel he.1
  have hk : ea = eb := Int.add_left_cancel he.2
  rw [hd, hk]

/-- La función inversa se usa para contar. El programa usa las tablas acumuladas. -/
theorem cantidad {f : Bloque → Int} (hf : distingue 1 1 f) :
    Cuenta (posible f) 38654705664 := by
  classical
  let leer (w : Par) : Caso :=
    if hw : posible f w then Classical.choose hw else default
  have h (w : Par) (hw : posible f w) :
      valido (leer w) ∧ medir f (leer w) = w := by
    unfold leer
    rw [dite_eq_left hw]
    exact Classical.choose_spec hw
  apply transportar casos (medir f) leer
  · intro z hz
    have p : posible f (medir f z) := ⟨z,hz,rfl⟩
    have q := h _ p
    exact ⟨p, separa hf q.1 hz q.2⟩
  · exact h

theorem minimo36 {f : Bloque → Int} (hf : distingue 1 1 f) :
    Minimo (posible f) 36 := by
  apply minimo (cantidad hf)
  unfold Umbral
  decide +kernel

theorem grupo {f : Bloque → Int} (hf : distingue 1 1 f) (n k : Nat) :
    Cabe (fun xs : List Par => xs.length = n ∧ ∀ w ∈ xs, posible f w) k ↔
      38654705664^n ≤ 2^k :=
  capacidad (repetir (cantidad hf) n)

theorem cinco_en_22_bytes {f : Bloque → Int} (hf : distingue 1 1 f) :
    Minimo (fun xs : List Par => xs.length = 5 ∧ ∀ w ∈ xs, posible f w) (22*8) := by
  apply minimo (repetir (cantidad hf) 5)
  unfold Umbral
  decide +kernel

/-- Ejemplo concreto. La máscara lineal de VIDA satisface la hipótesis. -/
theorem lineal : Minimo (posible (segunda 3 1146 2307 443523)) 36 :=
  minimo36 (dos_a_campos doble_error)

/-- También existe un sensor con el mínimo de niveles auxiliares y archivo de 36 bits. -/
theorem niveles_y_archivo :
    ∃ f, distingue 1 1 f ∧ niveles f 1 100662528 ∧ Minimo (posible f) 36 := by
  obtain ⟨f,h,v⟩ := (foto_minimo 1 100662528).mpr (by decide +kernel)
  exact ⟨f,h,v,minimo36 h⟩

end Vida.Archivo

#print axioms Vida.Archivo.casos
#print axioms Vida.Archivo.separa
#print axioms Vida.Archivo.cantidad
#print axioms Vida.Archivo.minimo36
#print axioms Vida.Archivo.grupo
#print axioms Vida.Archivo.cinco_en_22_bytes
#print axioms Vida.Archivo.lineal
#print axioms Vida.Archivo.niveles_y_archivo
