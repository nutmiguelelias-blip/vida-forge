import Det
namespace Vida

theorem extremo {j k p q w a b : Int}
    (hk : 3 ≤ k) (odd : k=2*j+1) (hw : w=3*(k*k)+k)
    (hp : 0 < p) (hq : 0 < q) (wp : p < w) (wq : q < w)
    (first : 2*k*p-(k-1)*q=a*w) (second : 2*k*q-k*p=b*w)
    (sep : Separa (2*k-1) 1 0 p q w) : False := by
  have et : k*p+(k+1)*q=(a+b)*w := by grind
  have pos := Int.mul_pos (show 0<k by omega) hp
  have pos' := Int.mul_pos (show 0<k+1 by omega) hq
  have w0 : 0<w := by omega
  have low : 1 ≤ a+b := by
    by_cases h : a+b ≤ 0
    · have l := Int.mul_le_mul_of_nonneg_right h (Int.le_of_lt w0)
      rw [Int.zero_mul] at l
      omega
    omega
  have hi : a+b ≤ 2*k := by
    have t := Int.mul_lt_mul_of_pos_left wp (show 0<k by omega)
    have t' := Int.mul_lt_mul_of_pos_left wq (show 0<k+1 by omega)
    have u : (a+b)*w < (2*k+1)*w := by
      rw [show (2*k+1)*w=k*w+(k+1)*w by grind]; omega
    have := (Int.mul_lt_mul_right w0).mp u
    omega
  by_cases h1 : a+b=1
  · apply incompatible hk odd hw hp hq first _ sep
    rw [et,h1,Int.one_mul]
  by_cases h2 : a+b=2*k
  · apply incompatible hk odd hw (show 0<w-p by omega) (show 0<w-q by omega)
      (a:=k+1-a) _ _ (reflejar sep)
    · grind
    · rw [h2] at et
      grind
  have ev := sep (a+b-2*k-1) k (k+1) (-(a+b)) (by unfold Diferencia; omega)
  rw [Int.zero_mul,Int.mul_comm p k,Int.mul_comm q (k+1),Int.mul_neg,Int.mul_comm w (a+b)] at ev
  omega

theorem prohibido {m : Nat} {j k p q w : Int}
    (hm : (m:Int)=2*k-1) (hk : 3 ≤ k) (odd : k=2*j+1)
    (hc : (cota m:Int)=3*(k*k)+k) (hw : (cota m:Int) ≤ w ∧ w ≤ (cota m:Int)+1)
    (hp : 0 < p) (hq : 0 < q) (wp : p < w) (wq : q < w)
    (sep : Separa m 1 0 p q w) : False := by
  obtain ⟨u,a,hu,hu',ea⟩ := fuerza (by omega) hp hq wp wq sep (by omega)
  obtain ⟨v,b,hv,hv',eb⟩ := fuerza (by omega) hq hp wq wp (perm23 sep) (by omega)
  rw [show (m:Int)+1=2*k by omega] at ea eb
  have kuv := Int.mul_nonneg hu hv
  have uv1 := Int.mul_le_mul_of_nonneg_right (show u ≤ 2*k-1 by omega) hv
  have uv2 := Int.mul_le_mul_of_nonneg_left (show v ≤ 2*k-1 by omega) (show 0 ≤ 2*k-1 by omega)
  have sq := Int.mul_nonneg (show 0 ≤ k by omega) (show 0 ≤ k by omega)
  have e' : (2*k-1)*(2*k-1) = 4*(k*k)-4*k+1 := by grind
  have e'' : 2*k*(2*k) = 4*(k*k) := by grind
  have det := determinante (by omega) hp hq wp wq sep ea eb (by omega)
  have prod : k*k-k-1 ≤ u*v := by omega
  have sq' := Int.mul_le_mul_of_nonneg_left hk (show 0≤k by omega)
  rw [Int.mul_comm k 3] at sq'
  have sum : u+v ≤ 2*k-1 := by
    by_cases z : 2*k ≤ u+v
    · have up : 1 ≤ u := by omega
      have vp : 1 ≤ v := by omega
      have eq : p*(2*k-v)+q*(2*k-u)+w*(-(a+b))+0=0 := by grind
      have := empaque (m:=m) (g:=1) (x:=p) (y:=q) (z:=w) (by omega)
        sep _ _ _ _ (by omega) (by decide) eq
      omega
    omega
  rw [hm] at sep
  rcases equilibra hk hu hv prod sum with ⟨eu,ev⟩|⟨eu,ev⟩
  · rw [eu] at ea; rw [ev] at eb
    apply extremo hk odd _ hp hq wp wq ea eb sep
    rw [eu,ev] at det
    grind
  · rw [eu] at ea; rw [ev] at eb
    apply extremo hk odd _ hq hp wq wp eb ea (perm23 sep)
    rw [eu,ev] at det
    grind

theorem excepcion (n : Nat) (hn : 1 ≤ n) :
    Optimo (4*n+1) 0 ((cota (4*n+1):Int)+2) := by
  let m := 4*n+1
  have hc : (cota m:Int)=3*((2*n+1:Int)*(2*n+1))+(2*n+1) := by
    unfold m
    rw [show 4*n+1=2*(2*n)+1 by omega,cota_impar]
    simp only [Int.natCast_mul]; grind
  constructor
  · have z := casi_uno_mod_cuatro n hn 0 (Int.le_refl _)
    simp only [Int.mul_zero,Int.zero_add,Int.one_mul] at z
    have sq := Int.mul_nonneg (show (0:Int) ≤ 2*n+1 by omega) (show (0:Int) ≤ 2*n+1 by omega)
    have sq' := Int.mul_le_mul_of_nonneg_left (show (1:Int) ≤ 2*n+1 by omega) (show (0:Int) ≤ 2*n+1 by omega)
    rw [Int.mul_one] at sq'
    unfold m at hc
    exact ⟨0,2*n-1,4*n+2,by omega,by omega,by omega,by omega,z⟩
  · intro A B C D W bd h
    obtain ⟨w,x,y,z,hw,hx,hy,hz,hw',hs⟩ := ordenar ((distancia _ _ _ _ _ _ (by decide)).mp h) bd
    change Separa m 1 w x y z at hs
    have gaps := saltos hs (by unfold m; omega) (by decide) ⟨hx,hy,hz⟩
    have sep : Separa m 1 0 (x-w) (y-w) (z-w) := by
      intro a b c d t
      have v := hs a b c d t
      have e := congrArg (fun r => w*r) t.2.2.2.2.2.2.2.2.1
      simp only [Int.mul_add,Int.mul_zero] at e
      simp only [Int.zero_mul,Int.sub_mul]
      omega
    have l := minimoSensor (m:=m) (W:=z-w) (by unfold m; omega)
      (by decide : (1:Int) ≤ 1) (by omega) sep
    rw [Int.mul_one] at l
    change (cota m:Int)+2 ≤ W
    by_cases hw2 : z-w ≤ (cota m:Int)+1
    · exact False.elim (prohibido (m:=m) (j:=n) (k:=2*n+1) (by unfold m; omega)
        (by omega) rfl hc ⟨l,hw2⟩ (by omega) (by omega) (by omega) (by omega) sep)
    omega

end Vida
