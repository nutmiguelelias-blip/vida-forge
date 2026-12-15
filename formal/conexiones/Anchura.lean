import Canales
import Rescate
namespace Vida

-- Cada lectura se guarda tal como llega, en su campo de ancho fijo.
-- Un desplazamiento constante permite incluir lecturas negativas.
def niveles (f : Bloque → Int) (e : Int) (n : Nat) :=
  ∃ t : Int, ∀ x, ok 255 x → ∀ i, -e ≤ i → i ≤ e →
    0 ≤ f x+i+t ∧ f x+i+t < (n:Int)

def bruto (f : Bloque → Int) (e : Int) (k : Nat) := niveles f e (2^k)

def total (x : Bloque) : Int := x.1+x.2.1+x.2.2.1+x.2.2.2

def segunda (a b c d : Int) (x : Bloque) :=
  a*x.1+b*x.2.1+c*x.2.2.1+d*x.2.2.2

def distingue (r e : Int) (f : Bloque → Int) :=
  ∀ x y, ok 255 x → ok 255 y →
    ∀ l k i j, -r ≤ l → l ≤ r → -r ≤ k → k ≤ r → total x+l=total y+k →
    -e ≤ i → i ≤ e → -e ≤ j → j ≤ e → f x+i=f y+j → x=y

theorem dos_a_campos {r e a b c d : Int} (h : DosRuidos 255 r e a b c d) :
    distingue r e (segunda a b c d) := by
  rintro ⟨u,v,w,t⟩ ⟨p,q,y,z⟩ hx hy l k i j l1 l2 k1 k2 su i1 i2 j1 j2 eq
  simp only [Prod.mk.injEq]
  exact h u v w t p q y z l k i j hx hy l1 l2 k1 k2 su i1 i2 j1 j2 eq

theorem uno_a_campos {e a b c d : Int} (h : Robusto 255 e a b c d) :
    distingue 0 e (segunda a b c d) := by
  apply dos_a_campos
  intro u v w t p q y z l k i j hx hy l1 l2 k1 k2 su i1 i2 j1 j2 eq
  exact h u v w t p q y z i j hx hy (by omega) i1 i2 j1 j2 eq

def aBloque : List Nat → Bloque
  | [a,b,c,d] => (a,b,c,d)
  | _ => (0,0,0,0)

def aLista (x : Bloque) := [x.1.toNat,x.2.1.toNat,x.2.2.1.toNat,x.2.2.2.toNat]

theorem sumaBloque (s : Nat) :
    Cuenta (fun x => ok 255 x ∧ total x=s) (valorS 255 s) := by
  apply transportar (catalogoS s) aBloque aLista
  · rintro (_|⟨a,(_|⟨b,(_|⟨c,(_|⟨d,(_|⟨e,xs⟩)⟩)⟩)⟩)⟩) h <;>
      simp [VectorValido,aBloque,aLista,ok,Caja,MeasuredBlock.valid,total] at *
    omega
  · rintro ⟨a,b,c,d⟩ h
    simp [aLista,aBloque,VectorValido,ok,Caja,MeasuredBlock.valid,total] at *
    omega

def centro (x : Bloque) :=
  (ok 255 x ∧ total x=509) ∨ (ok 255 x ∧ total x=510) ∨ (ok 255 x ∧ total x=511)

theorem tres_sumas : Cuenta centro 33554176 := by
  have u := unir (sumaBloque 509) (unir (sumaBloque 510) (sumaBloque 511)
    (by intro x h g; omega)) (by intro x h g; rcases g with g|g <;> omega)
  rw [show valorS 255 509+(valorS 255 510+valorS 255 511)=33554176 by decide +kernel] at u
  exact u

-- Cualquier fórmula, incluso no lineal. Si todos pueden dar la misma
-- primera lectura, el segundo campo debe separar también los errores.
theorem embudo_niveles {r e s : Int} {P : Bloque → Prop} {n k : Nat} {f : Bloque → Int}
    (cuenta : Cuenta P n) (comun : ∀ x, P x → ok 255 x ∧ -r ≤ s-total x ∧ s-total x ≤ r)
    (dist : distingue r e f) (rango : niveles f e k) :
    n*(e-(-e)+1).toNat ≤ k := by
  obtain ⟨t,h⟩ := rango
  obtain ⟨c,d,_,v⟩ := producto cuenta (intervalo (-e) e)
  let cod := fun i => (f (d i).1 + (d i).2 + t).toNat
  apply MeasuredBlock.capacity _ _ cod
  · intro i hi
    have p := (v _ hi).1
    have := h _ (comun _ p.1).1 _ p.2.1 p.2.2
    unfold cod
    omega
  · intro i j hi hj eq
    obtain ⟨⟨pi,li,ui⟩,ci⟩ := v _ hi
    obtain ⟨⟨pj,lj,uj⟩,cj⟩ := v _ hj
    obtain ⟨xi,lo,up⟩ := comun _ pi
    obtain ⟨xj,lo',up'⟩ := comun _ pj
    have a := h _ xi _ li ui
    have b := h _ xj _ lj uj
    unfold cod at eq
    have same := dist _ _ xi xj _ _ _ _ lo up lo' up' (by omega) li ui lj uj (by omega)
    have equal : d i = d j := Prod.ext same (by have := congrArg f same; omega)
    exact ci.symm.trans ((congrArg c equal).trans cj)

theorem embudo_bruto {r e s : Int} {P : Bloque → Prop} {n k : Nat} {f : Bloque → Int}
    (cuenta : Cuenta P n) (comun : ∀ x, P x → ok 255 x ∧ -r ≤ s-total x ∧ s-total x ≤ r)
    (dist : distingue r e f) (rango : bruto f e k) :
    n*(e-(-e)+1).toNat ≤ 2^k := by
  exact embudo_niveles cuenta comun dist rango

theorem en_el_pico {e : Int} {f : Bloque → Int} {k : Nat}
    (dist : distingue 0 e f) (rango : bruto f e k) :
    11184896*(e-(-e)+1).toNat ≤ 2^k := by
  have u := sumaBloque 510
  rw [show valorS 255 510=11184896 by decide +kernel] at u
  exact embudo_bruto (s:=510) u (fun _ h => ⟨h.1,by omega,by omega⟩) dist rango

theorem coste_central {f : Bloque → Int} {k : Nat}
    (dist : distingue 1 1 f) (rango : bruto f 1 k) : 100662528 ≤ 2^k := by
  apply embudo_bruto (s:=510) tres_sumas _ dist rango
  rintro x (h|h|h) <;> exact ⟨h.1,by omega,by omega⟩

def Formato (r e : Int) (a b : Nat) :=
  bruto total r a ∧ ∃ f, distingue r e f ∧ bruto f e b

def OptimoFormato (r e : Int) (a b : Nat) :=
  Formato r e a b ∧ ∀ u v, Formato r e u v → a ≤ u ∧ b ≤ v

theorem suma_diez {r : Int} (hr : 0 ≤ r) (h : r ≤ 1) : bruto total r 10 := by
  refine ⟨r,fun x hx i hl hu => ?_⟩
  simp only [ok,Caja,MeasuredBlock.valid,total] at *
  omega

theorem diez_necesarios {r : Int} {k : Nat} (hr : 0 ≤ r) (h : bruto total r k) :
    10 ≤ k := by
  obtain ⟨t,ht⟩ := h
  have a := ht (0,0,0,0) (by unfold ok Caja MeasuredBlock.valid; decide) 0 (by omega) hr
  have b := ht (255,255,255,255) (by unfold ok Caja MeasuredBlock.valid; decide) 0 (by omega) hr
  simp only [total] at a b
  have w := menor_bits (n:=1021) (k:=k) (by omega)
  rw [show bits 1021=10 by decide +kernel] at w
  exact w

theorem formato34 : OptimoFormato 0 0 10 24 := by
  constructor
  · refine ⟨suma_diez (by decide) (by decide),_,uno_a_campos (ochoBits 0 (by decide)).2,0,?_⟩
    intro x hx i hl hu
    simp only [ok,Caja,MeasuredBlock.valid,segunda] at *
    omega
  · rintro u v ⟨a,f,d,b⟩
    have w := menor_bits (en_el_pico d b)
    rw [show bits (11184896*((0:Int)-(-0)+1).toNat)=24 by decide +kernel] at w
    exact ⟨diez_necesarios (by decide) a,w⟩

theorem formato36 : OptimoFormato 0 1 10 26 := by
  constructor
  · refine ⟨suma_diez (by decide) (by decide),_,uno_a_campos (ochoBits 1 (by decide)).2,1,?_⟩
    intro x hx i hl hu
    simp only [ok,Caja,MeasuredBlock.valid,segunda] at *
    omega
  · rintro u v ⟨a,f,d,b⟩
    have w := menor_bits (en_el_pico d b)
    rw [show bits (11184896*((1:Int)-(-1)+1).toNat)=26 by decide +kernel] at w
    exact ⟨diez_necesarios (by decide) a,w⟩

theorem formato37 : OptimoFormato 1 1 10 27 := by
  constructor
  · refine ⟨suma_diez (by decide) (by decide),_,dos_a_campos doble_error,1,?_⟩
    intro x hx i hl hu
    simp only [ok,Caja,MeasuredBlock.valid,segunda] at *
    omega
  · rintro u v ⟨a,f,d,b⟩
    have w := menor_bits (coste_central d b)
    rw [show bits 100662528=27 by decide +kernel] at w
    exact ⟨diez_necesarios (by decide) a,w⟩

theorem margen : 11184896*3=2^25+256 ∧ 33554176*3=100662528 ∧
    255*(3+1146+2307+443523)=113979645 ∧ 113979645+3 ≤ 2^27 := by decide +kernel

end Vida
