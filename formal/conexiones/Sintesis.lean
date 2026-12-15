import Ley
import Consultas
import Inversor
import Niveles
namespace Vida

theorem firmasS (m : Nat) :
    Cuenta (fun s => ∃ x, ok m x ∧ total x=s) (4*m+1) := by
  have h := intervalo 0 (4*m)
  rw [show ((4*m:Int)-0+1).toNat=4*m+1 by omega] at h
  apply equivCuenta h
  intro s
  constructor
  · intro u
    refine ⟨(min s m, min (max 0 (s-m)) m,min (max 0 (s-2*m)) m, max 0 (s-3*m)),?_⟩
    simp only [ok,Caja,MeasuredBlock.valid,total]
    omega
  · rintro ⟨x,t,rfl⟩
    unfold ok Caja MeasuredBlock.valid at t
    unfold total
    omega

theorem firmasR (m : Nat) :
    Cuenta (fun y => ∃ x, ok m x ∧ R x=y) ((2*m+1)^2) := by
  have h := intervalo 0 (2*m)
  rw [show ((2*m:Int)-0+1).toNat=2*m+1 by omega] at h
  rw [Nat.pow_two]
  apply transportar (producto h h) (fun p => (p.1+p.2,p.1)) (fun p => (p.2,p.1-p.2))
  · rintro ⟨r,t⟩ u
    refine ⟨⟨(min r m,r-min r m,min t m,t-min t m),?_⟩,?_⟩
    · simp only [ok,Caja,MeasuredBlock.valid,R,C,MeasuredBlock.measure,Prod.mk.injEq]
      omega
    exact Prod.ext rfl (show r+t-r=t by omega)
  · rintro _ ⟨x,t,rfl⟩
    simp only [ok,Caja,MeasuredBlock.valid,R,C,MeasuredBlock.measure,Prod.mk.injEq,and_true] at *
    omega

theorem firmasD (m : Nat) : Cuenta (fun y => ∃ x, ok m x ∧ D x=y) ((m+1)^4) := by
  have h := cuentaBloques m
  rw [show ((m:Int)+1).toNat=m+1 by omega] at h
  let volver := fun y : Firma × Int =>
    restaurar y.1 ((y.1.2.1+y.1.2.2+y.2-y.1.1)/2)
  have inv : ∀ x, volver (D x)=x := fun x => MeasuredBlock.exactD x.1 x.2.1 x.2.2.1 x.2.2.2
  apply transportar h D volver
  · exact fun x hx => ⟨⟨x,hx,rfl⟩,inv x⟩
  · rintro _ ⟨x,hx,rfl⟩
    rw [inv]
    exact ⟨hx,rfl⟩

theorem cuatro_firmas :
    Cuenta (fun s => ∃ x, ok 1 x ∧ total x=s) 5 ∧
    Cuenta (fun y => ∃ x, ok 1 x ∧ R x=y) 9 ∧
    Cuenta (fun y => ∃ x, ok 1 x ∧ C x=y) 15 ∧
    Cuenta (fun y => ∃ x, ok 1 x ∧ D x=y) 16 :=
  ⟨firmasS 1,firmasR 1,firmasC 1,firmasD 1⟩

theorem picos_binarios :
    (∀ s : Nat, s ≤ 4 → valorS 1 s ≤ 6) ∧ valorS 1 2=6 ∧
    (∀ s r y, pares 1 r * pares 1 (s-r) ≤ 4 ∧ ancho 1 y ≤ 2) ∧
    pares 1 1*pares 1 1=4 ∧ ancho 1 (2,1,1)=2 ∧ valorQ 1 0 = 15 := by
  refine ⟨?_,by decide +kernel,?_,by decide,by decide,by decide +kernel⟩
  · intro s h
    exact of_decide_eq_true (caso (p:=fun j => decide (valorS 1 j ≤ 6))
      (n:=5) (by decide +kernel) s (by omega))
  · intro s r y
    have a := picoRC 1 s r y
    exact ⟨a.1,a.2.2.1⟩

def mejorPeso (m : Nat) : Int :=
  (cota m:Int) + (if 5 ≤ m ∧ m%4=1 then 2 else 0)

theorem sin_ruido (m : Nat) (hm : 1 ≤ m) : Optimo m 0 (mejorPeso m) := by
  by_cases b : m=1
  · subst m
    have h := binario_optimo 0 (by decide)
    refine ⟨⟨0,1,2,by decide,by decide,by decide,by decide,h.1⟩,?_⟩
    exact fun a b c d w t p => h.2 a b c d w p t
  by_cases even : m%2=0
  · have t := optimo_par (m/2) (by omega) 0 (by decide)
    rw [show 2*(m/2)=m by omega] at t
    unfold mejorPeso
    rw [ite_eq_right (by omega),Int.add_zero]
    simpa using t
  by_cases three : m%4=3
  · have t := optimo_tres_mod_cuatro (m/4) 0 (by decide)
    rw [show 4*(m/4)+3=m by omega] at t
    unfold mejorPeso
    rw [ite_eq_right (by omega),Int.add_zero]
    simpa using t
  have t := excepcion (m/4) (by omega)
  rw [show 4*(m/4)+1=m by omega] at t
  unfold mejorPeso
  rw [ite_eq_left (by omega)]
  exact t

theorem conteo_foto (s : Nat) :
    Cuenta (fun x => ok 255 x ∧ (total x).toNat=s) (valorS 255 s) := by
  apply equivCuenta (sumaBloque s)
  intro x
  unfold ok Caja MeasuredBlock.valid total
  omega

-- Conversión entre la convención de errores simétricos y la escala
-- desplazada, sin perder ni inventar un nivel en los extremos.
theorem trasladar (r e k : Nat) :
    (∃ g, Seguro (ok 255) (fun x => (total x).toNat) g r e k) ↔
    (∃ f, distingue r e f ∧ niveles f e k) := by
  have nn (x : Bloque) (h : ok 255 x) : 0 ≤ total x := by
    unfold ok Caja MeasuredBlock.valid at h
    unfold total
    omega
  constructor
  · rintro ⟨g,cap,inj⟩
    refine ⟨fun x => (g x:Int),?_,e,?_⟩
    · intro x y hx hy l t i j l1 l2 t1 t2 s i1 i2 j1 j2 z
      have := nn x hx
      have := nn y hy
      apply inj x y hx hy (l+r).toNat (t+r).toNat (i+e).toNat (j+e).toNat <;>
        dsimp only at * <;> omega
    · intro x hx i h1 h2
      dsimp only
      have := cap x hx (i+e).toNat (by omega)
      omega
  · rintro ⟨f,inj,t,cap⟩
    refine ⟨fun x => (f x+t-e).toNat,?_,?_⟩
    · intro x hx j hj
      dsimp only
      have u := cap x hx (-(e:Int)) (by omega) (by omega)
      have v := cap x hx (j-(e:Int)) (by omega) (by omega)
      omega
    · intro x y hx hy a b i j ha hb hi hj eq z
      have u := cap x hx (-(e:Int)) (by omega) (by omega)
      have v := cap y hy (-(e:Int)) (by omega) (by omega)
      have := nn x hx
      have := nn y hy
      apply inj x y hx hy (a-r) (b-r) (i-e) (j-e) <;> dsimp only at * <;> omega

theorem ley_foto (r e k : Nat) :
    (∃ f, distingue r e f ∧ niveles f e k) ↔
      ∀ i, carga (valorS 255) r i * (2*e+1) ≤ k :=
  (trasladar r e k).symm.trans (ley_ventanas conteo_foto r e k)

theorem carga_foto (i r : Nat) :
    Cuenta (fun x => ok 255 x ∧ i ≤ (total x).toNat ∧ (total x).toNat < i+(2*r+1))
      (carga (valorS 255) r i) := by
  unfold carga
  rw [Nat.add_assoc i]
  exact cuentaVentana conteo_foto i (2*r+1)

theorem peor_ventana :
    carga (valorS 255) 1 509=33554176 ∧ ∀ i, carga (valorS 255) 1 i ≤ 33554176 := by
  constructor
  · exact mismaCantidad (equivCuenta (carga_foto 509 1) (Q:=centro) (by
      intro x
      unfold centro
      by_cases h : ok 255 x
      · simp only [h,true_and]; omega
      simp [h])) tres_sumas
  · have a := (minimo_niveles 0 (by decide)).1
    have u := (ley_foto 1 0 33554176).mp a
    simpa using u

-- Contraejemplo a la idea de que basta amplificar el canal original
-- cuando también está sujeta a error la suma.
theorem escalar_no_basta (t : Int) :
    ¬ distingue 1 1 (segunda 0 (127*t) (256*t) (49280*t)) := by
  intro h
  have eq := h (0,0,0,0) (1,0,0,0) (by unfold ok Caja MeasuredBlock.valid; decide)
    (by unfold ok Caja MeasuredBlock.valid; decide) 1 0 0 0 (by decide) (by decide)
    (by decide) (by decide) (by unfold total; decide) (by decide) (by decide)
    (by decide) (by decide) (by simp [segunda])
  contradiction

theorem menos_del_triple :
    3*(11184896*3)-100662528=1536 ∧ 100662528 < 3*(11184896*3) := by decide +kernel

end Vida
