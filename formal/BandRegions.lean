import BandTools

/-! Regiones centradas. La primera coordenada sin centrar es un octeto b.
    En cada fila se enumeran exactamente los enteros desde l(b) hasta h(b). -/
namespace Vida.BandaDoble
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000

def iz (b : Int) := max 0 (127-b)
def de (b : Int) := min 255 (383-b)
def chicoL (b : Int) := if b < 3 ∨ 252 < b then 256 else max 3 (131-b)
def chicoH (b : Int) := min 252 (379-b)
def filaH (b : Int) := min 255 (382-b)
def esquinaH (b : Int) := if b ≤ 128 then filaH b else de b
def oblicuaL (b : Int) := if b < 3 ∨ 252 < b then 256 else max 3 (133-2*b)
def oblicuaH (b : Int) := min 252 (632-2*b)
def movL (b : Int) := max 0 (126-b)
def movH (b : Int) := min 255 (381-b)
def borde (j b : Int) := if b ≤ j then filaH b else movH b
def seisL (b : Int) := if 124 ≤ b ∧ b ≤ 126 then movL b else iz b
def seisH (b : Int) := if 129 ≤ b ∧ b ≤ 131 then min 255 (384-b) else de b

theorem central_n : area iz de = 49280 := by decide +kernel
theorem chica_n : area chicoL chicoH = 46750 := by decide +kernel
theorem fila_n : area iz filaH = 49152 := by decide +kernel
theorem esquina_n : area iz esquinaH = 49279 := by decide +kernel
theorem oblicua_n : area oblicuaL oblicuaH = 54688 := by decide +kernel
theorem mov_n : area movL movH = 49150 := by decide +kernel
theorem casi_n : area movL (borde 253) = 49277 := by decide +kernel
theorem borde_n : area movL (borde 254) = 49278 := by decide +kernel
theorem seis_n : area seisL seisH = 49286 := by decide +kernel

def orden (A p q w : Int) :=
  3 ≤ A ∧ 3 ≤ p ∧ p+3 ≤ q ∧ q+3 ≤ w ∧
  387 ≤ q ∧ 387 ≤ w-p ∧ A+w ≤ 443522

def buenaX (A p q w : Int) := 255*(w-q)+(w-p) ≥ 2*A+3
def buenaY (A p q w : Int) := 255*p+q ≥ 2*(A+w)+3

variable {A p q w : Int}

theorem centro (o : orden A p q w) : Dentro A p q w iz de 0 := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,iz,de] at hz
  have ht : t = 0 := by omega
  subst t
  unfold orden at o
  apply caja 256 256 255 255 <;> (try dsimp) <;> omega

theorem centro_positivo (o : orden A p q w) (x : buenaX A p q w)
    (y : buenaY A p q w) : Dentro A p q w iz de 1 := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,iz,de] at hz
  have ht : t = 1 := by omega
  subst t
  unfold orden at o
  unfold buenaX at x
  unfold buenaY at y
  apply caja 256 256 255 255 <;> (try dsimp) <;> omega

theorem chica (o : orden A p q w) (w0 : 147840 ≤ w) (t : Int)
    (ht : t=0 ∨ t=1) : Dentro A p q w chicoL chicoH t := by
  rintro ⟨b,c,k⟩ hz
  simp only [fila3,chicoL,chicoH] at hz
  split at hz
  · omega
  unfold orden at o
  rcases ht with h | h <;> have he : k = t := hz.2.2.2.2 <;>
    subst k <;> subst t <;> apply caja 248 248 249 249 <;> (try dsimp) <;> omega

theorem recorte (o : orden A p q w) (w1 : 420750 ≤ w)
    (x : ¬ buenaX A p q w) : Dentro A p q w iz filaH 1 := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,iz,filaH] at hz
  have ht : t = 1 := by omega
  subst t
  unfold orden at o
  unfold buenaX at x
  apply caja 256 254 255 255 <;> (try dsimp) <;> omega

theorem esquina (o : orden A p q w) (w1 : 442752 ≤ w)
    (x : ¬ buenaX A p q w) : Dentro A p q w iz esquinaH 1 := by
  rintro ⟨b,c,t⟩ hz
  simp only [fila3,iz,esquinaH] at hz
  have ht : t = 1 := by omega
  subst t
  unfold orden at o
  unfold buenaX at x
  by_cases hb : b+c ≤ 382
  · have rng : 0 ≤ c ∧ c ≤ 255 := by split at hz <;> simp only [filaH,de] at hz <;> omega
    apply caja 256 254 255 255 <;> (try dsimp) <;> omega
  have rng : 0 ≤ c ∧ c ≤ 254 ∧ b+c ≤ 383 := by
    split at hz <;> simp only [filaH,de] at hz <;> omega
  apply caja 256 256 255 253 <;> (try dsimp) <;> omega

end Vida.BandaDoble
