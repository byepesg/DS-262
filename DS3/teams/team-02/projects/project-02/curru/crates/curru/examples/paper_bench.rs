//! Experimentos del informe de Estructuras de Datos (Entrega 3).
//! `cargo run --release -p curru --example paper_bench -- <dsu|auto|rank|graph|all> [data/enterprise-attack.json]`
//! Cada medicion: 1 calentamiento + mediana de REP repeticiones. Los generadores usan una semilla fija (reproducible).
use curru::attack::Catalog;
use rayon::prelude::*;
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};
use std::time::Instant;

const REP: usize = 7;
fn lcg(s: &mut u64) -> u64 { *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); *s >> 33 }
fn median<F: FnMut() -> f64>(mut f: F) -> f64 { f(); let mut v: Vec<f64> = (0..REP).map(|_| f()).collect(); v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[REP / 2] }
fn ms<F: FnMut()>(mut f: F) -> f64 { median(|| { let t = Instant::now(); f(); t.elapsed().as_secs_f64() * 1e3 }) }

// ---------- Union-Find: copia aislada de la logica de correlate.rs (path halving) y variantes ----------
fn find_half(p: &mut [u32], mut x: u32) -> u32 { while p[x as usize] != x { p[x as usize] = p[p[x as usize] as usize]; x = p[x as usize]; } x }
fn find_none(p: &[u32], mut x: u32) -> (u32, u64) { let mut h = 0; while p[x as usize] != x { x = p[x as usize]; h += 1; } (x, h) }
fn dsu(n: usize, edges: &[(u32, u32)], mode: u8) -> (usize, u64) {
    // mode 0: path halving + union por tamano; 1: path halving sin rango; 2: sin compresion ni rango (ingenuo)
    let mut p: Vec<u32> = (0..n as u32).collect(); let mut sz = vec![1u32; n]; let mut hops = 0u64;
    for &(a, b) in edges {
        let (ra, rb) = if mode == 2 { let (x, h1) = find_none(&p, a); let (y, h2) = find_none(&p, b); hops += h1 + h2; (x, y) } else { (find_half(&mut p, a), find_half(&mut p, b)) };
        if ra == rb { continue }
        if mode == 0 { let (big, small) = if sz[ra as usize] >= sz[rb as usize] { (ra, rb) } else { (rb, ra) }; p[small as usize] = big; sz[big as usize] += sz[small as usize]; }
        else { p[ra as usize] = rb; }
    }
    let mut roots = 0; for i in 0..n { if p[i] == i as u32 { roots += 1 } }
    (roots, hops)
}
fn exp_dsu() {
    println!("\n== E-DSU: n elementos, m=1.5n uniones aleatorias (ms, mediana de {REP}) ==");
    println!("{:>9} | {:>12} | {:>12} | {:>12} | {:>8}", "n", "halving+rango", "halving", "ingenuo", "componentes");
    for n in [10_000usize, 100_000, 1_000_000, 4_000_000] {
        let mut s = 1u64; let m = n * 3 / 2;
        let e: Vec<(u32, u32)> = (0..m).map(|_| ((lcg(&mut s) % n as u64) as u32, (lcg(&mut s) % n as u64) as u32)).collect();
        let c = dsu(n, &e, 0).0;
        let a = ms(|| { std::hint::black_box(dsu(n, &e, 0)); });
        let b = ms(|| { std::hint::black_box(dsu(n, &e, 1)); });
        let (cn, hops) = if n <= 100_000 { dsu(n, &e, 2) } else { (c, 0) };
        let d = if n <= 100_000 { ms(|| { std::hint::black_box(dsu(n, &e, 2)); }) } else { f64::NAN };
        assert_eq!(c, cn);
        println!("{n:>9} | {a:>12.2} | {b:>12.2} | {d:>12.2} | {c:>8}  (saltos medios ingenuo por union: {:.1})", hops as f64 / m as f64);
    }
    exp_dsu_chain();
}
fn exp_dsu_chain() {
    // cadena adversa: uniones (i, i+1) -> el ingenuo con raiz fija degenera
    println!("-- cadena adversa: uniones (0,i) para i=1..n, n elementos --");
    for n in [2_000usize, 4_000, 8_000, 16_000] {
        let e: Vec<(u32, u32)> = (1..n as u32).map(|i| (0, i)).collect();
        let a = ms(|| { std::hint::black_box(dsu(n, &e, 0)); });
        let d = ms(|| { std::hint::black_box(dsu(n, &e, 2)); });
        println!("{n:>9} | con rango+halving {a:>8.3} ms | ingenuo {d:>9.3} ms | saltos {}", dsu(n, &e, 2).1);
    }
}

// ---------- Autocompletado: vector ordenado + partition_point (Curru) vs trie ----------
#[derive(Default)] struct Trie { kids: HashMap<u8, Box<Trie>>, ids: Vec<u32> }
impl Trie {
    fn insert(&mut self, k: &str, id: u32) { let mut n = self; for b in k.bytes() { n = n.kids.entry(b).or_default(); } n.ids.push(id); }
    fn collect(&self, out: &mut Vec<u32>, limit: usize) { if out.len() >= limit { return } out.extend(self.ids.iter().take(limit - out.len())); let mut ks: Vec<&u8> = self.kids.keys().collect(); ks.sort(); for k in ks { self.kids[k].collect(out, limit); if out.len() >= limit { return } } }
    fn prefix(&self, p: &str, limit: usize) -> Vec<u32> { let mut n = self; for b in p.bytes() { match n.kids.get(&b) { Some(c) => n = c, None => return vec![] } } let mut o = vec![]; n.collect(&mut o, limit); o }
}
fn exp_auto() {
    println!("\n== E-AUTO: vector ordenado+partition_point vs trie (cadenas aleatorias, 20 ids por clave) ==");
    println!("{:>9} | {:>10} {:>10} | {:>13} {:>13} | {:>10}", "claves", "build vec", "build trie", "consulta vec", "consulta trie", "iguales");
    for n in [1_000usize, 10_000, 100_000, 1_000_000] {
        let mut s = 9u64;
        let keys: Vec<String> = (0..n).map(|_| { let l = 6 + lcg(&mut s) % 14; (0..l).map(|_| (b'a' + (lcg(&mut s) % 26) as u8) as char).collect() }).collect();
        let bv = ms(|| { let mut v: Vec<(&str, u32)> = keys.iter().enumerate().map(|(i, k)| (k.as_str(), i as u32)).collect(); v.sort(); std::hint::black_box(&v); });
        let bt = ms(|| { let mut t = Trie::default(); for (i, k) in keys.iter().enumerate() { t.insert(k, i as u32); } std::hint::black_box(&t); });
        let mut v: Vec<(&str, u32)> = keys.iter().enumerate().map(|(i, k)| (k.as_str(), i as u32)).collect(); v.sort();
        let mut t = Trie::default(); for (i, k) in keys.iter().enumerate() { t.insert(k, i as u32); }
        let qs: Vec<&str> = (0..2000).map(|i| &keys[(i * 7919) % n][..3]).collect();
        let mut eq = true;
        for q in qs.iter().take(200) { let a: Vec<u32> = { let st = v.partition_point(|e| e.0 < *q); v[st..].iter().take_while(|e| e.0.starts_with(q)).take(20).map(|e| e.1).collect() }; let mut b = t.prefix(q, usize::MAX); b.sort(); let mut a2 = v[v.partition_point(|e| e.0 < *q)..].iter().take_while(|e| e.0.starts_with(q)).map(|e| e.1).collect::<Vec<_>>(); a2.sort(); eq &= a2 == b; let _ = a; }
        let qv = ms(|| { for q in &qs { let st = v.partition_point(|e| e.0 < *q); let r: Vec<u32> = v[st..].iter().take_while(|e| e.0.starts_with(q)).take(20).map(|e| e.1).collect(); std::hint::black_box(r); } }) / qs.len() as f64 * 1e3;
        let qt = ms(|| { for q in &qs { std::hint::black_box(t.prefix(q, 20)); } }) / qs.len() as f64 * 1e3;
        println!("{n:>9} | {bv:>8.1}ms {bt:>8.1}ms | {qv:>10.2} us {qt:>10.2} us | {eq:>10}");
    }
}

// ---------- Ranking por riesgo: sort vs heap top-k vs select_nth vs AVL ----------
#[derive(Default)] struct Avl { root: Option<Box<N>>, rot: u64 }
struct N { k: (u64, u32), l: Option<Box<N>>, r: Option<Box<N>>, h: i32 }
fn h(n: &Option<Box<N>>) -> i32 { n.as_ref().map_or(0, |x| x.h) }
fn upd(n: &mut Box<N>) { n.h = 1 + h(&n.l).max(h(&n.r)); }
fn rot_r(mut y: Box<N>) -> Box<N> { let mut x = y.l.take().unwrap(); y.l = x.r.take(); upd(&mut y); x.r = Some(y); upd(&mut x); x }
fn rot_l(mut x: Box<N>) -> Box<N> { let mut y = x.r.take().unwrap(); x.r = y.l.take(); upd(&mut x); y.l = Some(x); upd(&mut y); y }
fn ins(n: Option<Box<N>>, k: (u64, u32), rot: &mut u64) -> Box<N> {
    let mut n = match n { None => return Box::new(N { k, l: None, r: None, h: 1 }), Some(n) => n };
    if k < n.k { n.l = Some(ins(n.l.take(), k, rot)) } else { n.r = Some(ins(n.r.take(), k, rot)) }
    upd(&mut n); let bal = h(&n.l) - h(&n.r);
    if bal > 1 { if k > n.l.as_ref().unwrap().k { n.l = Some(rot_l(n.l.take().unwrap())); *rot += 1 } *rot += 1; return rot_r(n) }
    if bal < -1 { if k < n.r.as_ref().unwrap().k { n.r = Some(rot_r(n.r.take().unwrap())); *rot += 1 } *rot += 1; return rot_l(n) }
    n
}
impl Avl {
    fn insert(&mut self, k: (u64, u32)) { let r = self.root.take(); let mut rot = self.rot; self.root = Some(ins(r, k, &mut rot)); self.rot = rot; }
    fn top(&self, k: usize) -> Vec<u32> { fn go(n: &Option<Box<N>>, k: usize, o: &mut Vec<u32>) { if o.len() >= k { return } if let Some(x) = n { go(&x.r, k, o); if o.len() < k { o.push(x.k.1) } go(&x.l, k, o); } } let mut o = vec![]; go(&self.root, k, &mut o); o }
    fn height(&self) -> i32 { h(&self.root) }
}
fn exp_rank() {
    println!("\n== E-RANK: top-20 por riesgo entre n incidentes (ms, mediana de {REP}); riesgo = u64 pseudoaleatorio ==");
    println!("{:>9} | {:>10} {:>10} {:>10} {:>10} {:>10} {:>10} | {:>6} {:>6}", "n", "sort", "par_sort", "heap top20", "select_nth", "AVL build", "AVL top20", "altura", "log2n");
    for n in [1_000usize, 10_000, 100_000, 1_000_000] {
        let mut s = 5u64; let v: Vec<(u64, u32)> = (0..n).map(|i| (lcg(&mut s), i as u32)).collect();
        let reference: Vec<u32> = { let mut w = v.clone(); w.sort_by(|a, b| b.cmp(a)); w.iter().take(20).map(|x| x.1).collect() };
        let t_sort = ms(|| { let mut w = v.clone(); w.sort_by(|a, b| b.cmp(a)); std::hint::black_box(&w); });
        let t_par = ms(|| { let mut w = v.clone(); w.par_sort_by(|a, b| b.cmp(a)); std::hint::black_box(&w); });
        let t_heap = ms(|| { let mut hp: BinaryHeap<Reverse<(u64, u32)>> = BinaryHeap::with_capacity(21); for &x in &v { hp.push(Reverse(x)); if hp.len() > 20 { hp.pop(); } } std::hint::black_box(&hp); });
        let t_sel = ms(|| { let mut w = v.clone(); w.select_nth_unstable_by(19, |a, b| b.cmp(a)); w[..20].sort_by(|a, b| b.cmp(a)); std::hint::black_box(&w); });
        let (t_avl, hh, ok) = if n <= 1_000_000 { let mut a = Avl::default(); for &x in &v { a.insert(x); } let top = a.top(20); let hh = a.height();
            let t = ms(|| { let mut a = Avl::default(); for &x in &v { a.insert(x); } std::hint::black_box(&a); }); (t, hh, top == reference) } else { (f64::NAN, 0, true) };
        let mut a = Avl::default(); for &x in &v { a.insert(x); }
        let t_top = ms(|| { std::hint::black_box(a.top(20)); });
        println!("{n:>9} | {t_sort:>10.3} {t_par:>10.3} {t_heap:>10.3} {t_sel:>10.3} {t_avl:>10.3} {:>9.5} | {hh:>6} {:>6.1} {}", t_top, (n as f64).log2(), if ok { "" } else { "TOP DISTINTO!" });
    }
    println!("-- actualizacion incremental: n incidentes ya ordenados + 1000 altas, lista siempre ordenada (ms total) --");
    for n in [1_000usize, 10_000, 100_000] {
        let mut s = 6u64; let base: Vec<u64> = (0..n).map(|_| lcg(&mut s)).collect(); let add: Vec<u64> = (0..1000).map(|_| lcg(&mut s)).collect();
        let t_resort = ms(|| { let mut w = base.clone(); w.sort(); for &x in &add { w.push(x); w.sort(); } std::hint::black_box(&w); });
        let t_binins = ms(|| { let mut w = base.clone(); w.sort(); for &x in &add { let p = w.partition_point(|y| *y < x); w.insert(p, x); } std::hint::black_box(&w); });
        let t_avl = ms(|| { let mut a = Avl::default(); for (i, &x) in base.iter().enumerate() { a.insert((x, i as u32)); } for (i, &x) in add.iter().enumerate() { a.insert((x, (n + i) as u32)); } std::hint::black_box(&a); });
        println!("{n:>9} | re-sort cada alta {t_resort:>10.2} | vector+insertar binario {t_binins:>8.2} | AVL (construir {n}+1000) {t_avl:>8.2}");
    }
}

// ---------- Grafo ATT&CK: carga, Dijkstra y BFS dentro de Catalog::expand ----------
fn exp_graph(path: &str) {
    println!("\n== E-GRAFO: catalogo ATT&CK ({path}) ==");
    let t = Instant::now(); let cat = Catalog::load(path).expect("catalogo"); let load = t.elapsed();
    let names = cat.technique_names();
    let mut ids: Vec<String> = names.keys().cloned().collect(); ids.sort();
    println!("carga+construccion: {:.0} ms | tecnicas con nombre: {} ", load.as_secs_f64() * 1e3, ids.len());
    let (mut with_route, mut reach, mut maxr) = (0, 0usize, 0usize);
    for id in &ids { if let Some(v) = cat.expand(&[id.clone()]) { if !v["ruta_a_mitigacion"].is_null() { with_route += 1 } let r = v["alcance_2_saltos"].as_u64().unwrap_or(0) as usize; reach += r; maxr = maxr.max(r); } }
    println!("expand() sobre todas: tecnicas con ruta Dijkstra a mitigacion = {with_route}; alcance medio a 2 saltos (BFS) = {:.0}, maximo = {maxr}", reach as f64 / ids.len() as f64);
    let t = ms(|| { for id in &ids { std::hint::black_box(cat.expand(&[id.clone()])); } });
    println!("expand() para las {} tecnicas: {t:.1} ms en total = {:.1} us por consulta", ids.len(), t * 1e3 / ids.len() as f64);
    let qs = ["pow", "t1", "cred", "lateral", "a"];
    for q in qs { let r = ms(|| { for _ in 0..1000 { std::hint::black_box(cat.autocomplete(q, 8)); } }) / 1000.0 * 1e3; println!("autocomplete({q:?}, 8): {r:.2} us ({} resultados)", cat.autocomplete(q, 8).len()); }
}


// ---------- Interning a u32 vs claves de texto en la pasada "ultimo visto por clave" (como el paso link de correlate.rs) ----------
fn exp_intern() {
    use std::collections::HashMap;
    println!("\n== E-INTERN: pasada de enlace por clave (ms, 1 hilo). a) texto directo: HashMap<&str,u32>; b) interning previo + Vec<u32>; c) solo la pasada de b sin contar el interning ==");
    println!("{:>9} {:>9} | {:>10} {:>10} {:>10} | {:>12} {:>12}", "alertas", "claves", "a) texto", "b) intern", "c) vec", "pares a", "pares b");
    for (n, d) in [(100_000usize, 10_000usize), (1_000_000, 100_000), (1_000_000, 1_000)] {
        let mut s = 3u64;
        let pool: Vec<String> = (0..d).map(|i| format!("10.{}.{}.{}", (i >> 16) & 255, (i >> 8) & 255, i & 255)).collect();
        let ips: Vec<&str> = (0..n).map(|_| pool[(lcg(&mut s) % d as u64) as usize].as_str()).collect();
        let ts: Vec<i64> = (0..n as i64).collect();
        let window = 600i64;
        let run_a = || { let mut last: HashMap<&str, u32> = HashMap::with_capacity(d); let mut pairs = 0usize;
            for (i, ip) in ips.iter().enumerate() { if let Some(&j) = last.get(ip) { if ts[i] - ts[j as usize] <= window { pairs += 1 } } last.insert(ip, i as u32); } pairs };
        let intern = || -> Vec<u32> { let mut table: HashMap<&str, u32> = HashMap::with_capacity(d); ips.iter().map(|ip| { let l = table.len() as u32; *table.entry(ip).or_insert(l) }).collect() };
        let run_c = |ids: &[u32]| { let mut last = vec![u32::MAX; d]; let mut pairs = 0usize;
            for (i, &k) in ids.iter().enumerate() { let j = last[k as usize]; if j != u32::MAX && ts[i] - ts[j as usize] <= window { pairs += 1 } last[k as usize] = i as u32; } pairs };
        let pa = run_a(); let ids = intern(); let pb = run_c(&ids);
        let ta = ms(|| { std::hint::black_box(run_a()); });
        let tb = ms(|| { let ids = intern(); std::hint::black_box(run_c(&ids)); });
        let tc = ms(|| { std::hint::black_box(run_c(&ids)); });
        println!("{n:>9} {d:>9} | {ta:>10.2} {tb:>10.2} {tc:>10.2} | {pa:>12} {pb:>12}");
    }
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let w = a.first().map(|s| s.as_str()).unwrap_or("all");
    let path = a.get(1).cloned().unwrap_or("data/enterprise-attack.json".into());
    println!("hilos rayon: {}", rayon::current_num_threads());
    if w == "chain" { exp_dsu_chain(); return }
    if w == "intern" { exp_intern(); return }
    if w == "dsu" || w == "all" { exp_dsu() }
    if w == "auto" || w == "all" { exp_auto() }
    if w == "rank" || w == "all" { exp_rank() }
    if w == "graph" || w == "all" { exp_graph(&path) }
}
