# The minimum largest weight in a second integer measurement

**VIDA Forge technical note** · [Spanish proof](MEDICIONES.md) · [Code](../vida_forge/coded.py) · [Tests](../tests/test_probes.py) · [Study log](FE.md)

Let $x=(a,b,c,d)$ have integer coordinates in $[0,M]$, $M\ge1$. An instrument gives the exact sum $s$ and one integer measurement $w\cdot x+\eta$, with $|\eta|\le e$ and no saturation. The fixed weights are nonnegative integers. Minimize their largest entry $W$ subject to exact recovery for every input and every allowed error. Since the sum is known, subtracting the smallest weight preserves distinguishability. Ordering is immaterial. Write the normalized weights as $(0,p,q,W)$, strictly increasing because of the four unit inputs.

**Claim.** Put $n=M+1$, $g=2e+1$, $L=n^2-\lfloor M^2/4\rfloor$. The optimal cost $F$ satisfies

$$F(M,0)=L+2\,\mathbf{1}_{M\ge5,\ M\equiv1\pmod4},\qquad
gL\le F(M,e)\le gF(M,0).$$

Thus the bounds coincide for even M, for M equal to one, and whenever n is divisible by four. The noisy exceptional class remains open in this analysis. With 8-bit samples the optimal largest weight is 49,280 without noise, and 147,840 with one unit of error in the second measurement.

## A bound by cyclic separation

Every pair of distinct centers at the same sum must differ by at least $g$, since otherwise the two integer noise intervals overlap. In particular $g\le p<q\le W-g$.

Consider the residues $pb+qc$ modulo $W$ for pairs in $[0,M]^2$. For two distinct pairs let $B,C$ be their coordinate differences. If $|B+C|\le n$, their residues must be separated by at least $g$ around the circle. Indeed, suppose $|pB+qC-Wt|<g$ for some integer $t$. When $|B+C|\le M$, both $(pB+qC)/W$ and $B+C-(pB+qC)/W$ lie in the convex hull of $0,B,C,B+C$. Both are in $[-M,M]$. The integers $t$ and $B+C-t$ are strictly less than one unit away and therefore also lie in that interval. In the remaining case reverse signs so $B+C=n$. Both coordinates are positive, hence $gn\le pB+qC\le (W-g)n$ and $1\le t\le n-1$. In either case the vector $(t-B-C,B,C,-t)$ has zero sum and entries of magnitude at most M. Its positive and negative parts are distinct admissible originals with overlapping measurement intervals, a contradiction.

Take $h=\lfloor(M-1)/2\rfloor$ and keep the band $h\le b+c\le h+n$ in the square. The two deleted corner triangles have side counts $h$ and $M-1-h$. Their combined size is $\lfloor M^2/4\rfloor$ by the triangular-number formula. The $L$ remaining residues are separated around the circle. Summing the gaps proves $W\ge gL$.

## Construction

Take $p$ largest among the positive integers at most $n/2$ coprime to n, and set $Q=n^2-p(M-p)$. Use $g(0,p,n,Q)$. Integer division of the received value plus $e$ by $g$ gives the unscaled center $z$.

For $n=2$ the size-two subset sums of 0, 1, 2, 4 are exactly 1 through 6. The unit vectors and their complements are distinguished as well. Otherwise $p\le M/2$. Suppose two different blocks have the same center and sum. Denote their coordinate differences by $A,B,C,D$. If $D=0$, coprimality and $pB+nC=0$ imply $n\mid B$, hence $B=C=A=0$. Reverse signs as needed for $D>0$. Write $r=-B,t=-C$. Then $QD=pr+nt$, $r+t\le M+D$, $|r|,|t|\le M$. Consequently $(Q-p)D\le nM$. Since $Q-p=n^2-p(n-p)\ge3n^2/4$, only $D=1$ is possible. Reduction modulo n and cancellation of p yield $r\equiv p+1\bmod n$. If $r\ge p+1$, use $r+t\le n$ to get $pr+nt\le n^2-(n-p)(p+1)=Q-n$. If $r\le p+1-n$, use $t\le n-1$ to obtain the same upper bound. Both are contradictions.

For odd n choose $(n-1)/2$. For $n=2k$ with even $k$ choose $k-1$. For odd $k>1$ choose $k-2$, since $\gcd(k-2,2k)=\gcd(k-2,4)=1$. When $n=2$ use 1. Substitution gives $Q=L$ except for odd $k\ge3$, where $Q=L+2$.

For decoding use $-pM\le z-ps-(Q-p)d\le(n-p)M$. This leaves at most two possible integers d because $2(Q-p)>nM$. For each take $b=p^{-1}(z-Qd)\bmod n$, $c=(z-Qd-pb)/n$ and $a=s-b-c-d$. Return the unique in-range block. This requires a bounded number of arithmetic operations with a precomputed modular inverse.

## The exceptional noiseless class

Take $n=2k$, $k\ge3$ odd, $L=3k^2+k$. Suppose a noiseless solution exists with $W\le L+1$. We may take $\gcd(p,q,W)=1$, since dividing out a larger common factor would violate the lower bound.

Enlarge the square to $0\le b\le n,\ 0\le c<n$ with $k-1\le b+c\le k-1+n$. Its size is $n(n+1)-k^2=L+k$ by subtracting triangles of sizes $k(k-1)/2$ and $k(k+1)/2$. Two points have the same residue. By cyclic separation they must differ by n in the first coordinate. Orient their difference as $(n,-u)$ with $0\le u<n$. Swapping the rectangle axes gives $(-v,n)$ with $0\le v<n$. Hence $np-uq=\alpha W$ and $nq-vp=\beta W$ for integers $\alpha,\beta$. Elimination shows $W$ divides both $p(n^2-uv)$ and $q(n^2-uv)$. By joint coprimality it divides $n^2-uv$. This positive number is less than $2W$, so it equals W.

It follows that $uv$ equals $k^2-k$ or $k^2-k-1$. Both u and v are positive. Adding the two differences gives $(n-v,n-u)$ with residue zero. Both entries are between 1 and $n-1$. Separation forces $u+v\le2k-1$. If their sum is at most $2k-2$, the product is at most $(k-1)^2\le k^2-k-2$. At sum $2k-1$ the two largest possible products are $k^2-k$ and $k^2-k-2$. Therefore $W=L$ and, after interchanging the inner coordinates, $u=k-1,v=k$.

The combined difference has inner coordinates $k,k+1$ and center $tW$ with $t=\alpha+\beta$ and $1\le t\le n$. If $2\le t\le n-1$, the difference $(t-n-1,k,k+1,-t)$ gives a collision. Thus $t=1$ or $t=n$. Reflect all weights about $W/2$ and exchange the two extreme coordinates if needed. This preserves the problem and replaces t by $n+1-t$, so take $t=1$. Solving the two equations gives $p=u+(n-u)\alpha$, $q=n-(n-v)\alpha$. Positivity implies $\alpha=0$ or 1. Thus $(p,q)$ is $(k-1,2k)$ or $(2k,k)$. Either pair has greatest common divisor $r\ge2$ since k is odd. Now $((p-q)/r,q/r,-p/r,0)$ is a nonzero admissible difference of sum and center zero. This rules out both remaining costs and proves the formula.

## Scope and evidence

[The difference certificate](../results/critical-probe.json) checked all 261,121 inner differences for 8-bit pixels by computing the exact feasible interval for the last difference. This covers all 4,294,967,296 possible inputs without enumerating them individually. One million seeded test blocks with uniform integer noise in $[-1,1]$ had zero reconstruction errors. Lowering 49,280 by one with the other weights unchanged makes (0,1,192,0) and (192,0,0,1) share both observations. A wrong sum can cause silent failure even at the correct weights.

This model requires a custom measurement. The noiseless auxiliary channel can require 24 bits and the sum another 10 for a block of four 8-bit values. Its use is identifying missing information under specified measurement constraints, with no general storage advantage. Ordinary photos do not carry this channel. The mathematical argument has not been peer reviewed. Related topics include [spring-scale weighing](https://www.cs.mcgill.ca/~colt2009/papers/004.pdf) and [Sidon sets and lattice packing](https://arxiv.org/abs/1610.01341). We make no priority claim.
