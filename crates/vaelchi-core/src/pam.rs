//! Directed observation-to-medoid costs with BUILD and exhaustive SWAP.
use crate::{
    finite,
    fit::{check, Fit},
    Checked,
};
pub struct Costs<'a> {
    pub values: &'a [f64],
    pub rows: &'a [usize],
    pub n: usize,
}
impl Costs<'_> {
    fn get(&self, i: usize, j: usize) -> f64 {
        let (a, b) = (self.rows[i], self.rows[j]);
        if self.values.len() == self.n * self.n {
            return self.values[a * self.n + b];
        }
        if a == b {
            return 0.;
        }
        let (l, h) = (a.min(b), a.max(b));
        self.values[l * (2 * self.n - l - 1) / 2 + h - l - 1]
    }
    fn validate(&self, w: &[f64]) -> Checked<()> {
        let n = self.n;
        if n == 0
            || n.checked_mul(n).is_none()
            || self.rows.len() != w.len()
            || self.rows.iter().any(|&i| i >= n)
            || (self.values.len() != n * n && self.values.len() != n * (n - 1) / 2)
            || self.values.iter().any(|v| !v.is_finite() || *v < 0.)
            || (0..w.len()).any(|i| self.get(i, i) != 0.)
        {
            return Err("expected nonnegative finite distances with zero diagonal");
        }
        Ok(())
    }
    fn nearest(&self, medoids: &[usize]) -> Vec<(usize, f64, f64)> {
        (0..self.rows.len())
            .map(|i| {
                let mut best = (usize::MAX, f64::INFINITY, f64::INFINITY);
                for (j, &m) in medoids.iter().enumerate() {
                    let v = self.get(i, m);
                    if v < best.1 {
                        best = (j, v, best.1)
                    } else {
                        best.2 = best.2.min(v)
                    }
                }
                best
            })
            .collect()
    }
    fn build(&self, w: &[f64], k: usize) -> Checked<Vec<usize>> {
        let mut chosen = vec![];
        let mut closest = vec![f64::INFINITY; w.len()];
        while chosen.len() < k {
            let (j, cost) = (0..w.len())
                .filter(|j| w[*j] > 0. && !chosen.contains(j))
                .map(|j| {
                    let cost = w
                        .iter()
                        .enumerate()
                        .map(|(i, a)| a * closest[i].min(self.get(i, j)))
                        .sum::<f64>();
                    (j, cost)
                })
                .min_by(|a, b| a.1.total_cmp(&b.1))
                .ok_or("no eligible medoid")?;
            finite(cost)?;
            chosen.push(j);
            for (i, d) in closest.iter_mut().enumerate() {
                *d = d.min(self.get(i, j))
            }
        }
        chosen.sort_unstable();
        Ok(chosen)
    }
    pub fn fit(&self, w: &[f64], k: usize, limit: usize, allow: bool) -> Checked<Fit> {
        self.validate(w)?;
        check(w, k)?;
        if w.iter().any(|v| *v < 0. || !v.is_finite()) || limit == 0 {
            return Err("invalid weights or iteration budget");
        }
        let mut medoids = self.build(w, k)?;
        for iterations in 1..=limit {
            let near = self.nearest(&medoids);
            let objective = finite(near.iter().zip(w).map(|(r, a)| r.1 * a).sum())?;
            let mut best = objective;
            let mut improvement = None;
            for candidate in (0..w.len()).filter(|j| w[*j] > 0. && !medoids.contains(j)) {
                for slot in 0..k {
                    let cost = near
                        .iter()
                        .enumerate()
                        .map(|(i, &(j, d, second))| {
                            let retained = if j == slot { second } else { d };
                            w[i] * retained.min(self.get(i, candidate))
                        })
                        .sum::<f64>();
                    if cost < best {
                        best = cost;
                        improvement = Some((slot, candidate))
                    }
                }
            }
            let done = improvement.is_none();
            if let Some((slot, candidate)) = improvement {
                medoids[slot] = candidate;
                medoids.sort_unstable();
            }
            if !done && iterations < limit {
                continue;
            }
            if !done && !allow {
                return Err("PAM did not converge within max_iter");
            }
            let labels: Vec<_> = self.nearest(&medoids).iter().map(|v| v.0).collect();
            let mut totals = vec![0.; k];
            for (&l, &a) in labels.iter().zip(w) {
                totals[l] += a
            }
            if totals.contains(&0.) {
                return Err("empty cluster after PAM assignment");
            }
            return Ok(Fit {
                labels,
                objective: best,
                medoids,
                iterations,
                converged: Some(done),
                starts: 1,
                successes: usize::from(done),
            });
        }
        Err("invalid iteration budget")
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn swap() {
        let d = Costs {
            values: &[1., 2., 4., 5., 6., 1., 3., 4., 5., 2., 3., 4., 1., 2., 1.],
            rows: &[0, 1, 2, 3, 4, 5],
            n: 6,
        };
        assert_eq!(d.build(&[1.; 6], 2).unwrap(), [2, 4]);
        let f = d.fit(&[1.; 6], 2, 5, false).unwrap();
        assert_eq!(f.medoids, [1, 4]);
        assert_eq!(f.objective, 4.);
    }
}
