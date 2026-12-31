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
    pub fn fit(&self, w: &[f64], k: usize, limit: usize, allow: bool) -> Checked<Fit> {
        self.validate(w)?;
        self.solve(w, k, limit, allow)
    }
}

impl Dissimilarity<&'static str> for Costs<'_> {
    fn distance(&self, i: usize, j: usize) -> Checked<f64> {
        Ok(self.get(i, j))
    }
}

impl<E: From<&'static str>, F: Fn(usize, usize) -> Result<f64, E>> Dissimilarity<E> for F {
    fn distance(&self, i: usize, j: usize) -> Result<f64, E> {
        self(i, j)
    }
}

pub struct Nearest {
    slot: usize,
    cost: f64,
    second: f64,
}

/// One solver for supplied tables, native distances and fallible callbacks.
/// Keep one candidate column and the two best costs per observation.
pub trait Dissimilarity<E: From<&'static str>> {
    fn distance(&self, i: usize, j: usize) -> Result<f64, E>;

    fn column(&self, j: usize, n: usize) -> Result<Vec<f64>, E> {
        (0..n)
            .map(|i| {
                let cost = self.distance(i, j)?;
                if !cost.is_finite() || cost < 0. || (i == j && cost != 0.) {
                    return Err("expected nonnegative finite distances with zero diagonal".into());
                }
                Ok(cost)
            })
            .collect()
    }

    fn nearest(&self, medoids: &[usize], n: usize) -> Result<Vec<Nearest>, E> {
        let mut near: Vec<_> = (0..n)
            .map(|_| Nearest {
                slot: 0,
                cost: f64::INFINITY,
                second: f64::INFINITY,
            })
            .collect();
        for (slot, &m) in medoids.iter().enumerate() {
            for (i, (best, v)) in near.iter_mut().zip(self.column(m, n)?).enumerate() {
                // Anchor a selected source on a zero tie. Every other row
                // keeps the earliest minimum, since medoids are sorted.
                if v < best.cost || i == m {
                    best.second = best.cost;
                    best.cost = v;
                    best.slot = slot;
                } else {
                    best.second = best.second.min(v)
                }
            }
        }
        Ok(near)
    }

    fn build(&self, w: &[f64], k: usize) -> Result<Vec<usize>, E> {
        let mut chosen = vec![];
        let mut closest = vec![f64::INFINITY; w.len()];
        while chosen.len() < k {
            let mut best = f64::INFINITY;
            let mut winner = None;
            for j in (0..w.len()).filter(|j| w[*j] > 0. && !chosen.contains(j)) {
                let mut col = self.column(j, w.len())?;
                let mut improves = false;
                for ((v, &prev), &weight) in col.iter_mut().zip(&closest).zip(w) {
                    improves |= weight > 0. && *v < prev;
                    *v = v.min(prev);
                }
                if !improves {
                    continue;
                }
                let cost = crate::sum(col.iter().zip(w).map(|(d, a)| a * d));
                if cost < best {
                    best = cost;
                    winner = Some((j, col));
                }
            }
            let (j, col) = winner.ok_or("no distinct improving medoid with finite cost")?;
            chosen.push(j);
            closest = col;
        }
        chosen.sort_unstable();
        Ok(chosen)
    }

    fn solve(&self, w: &[f64], k: usize, limit: usize, allow: bool) -> Result<Fit, E> {
        check(w, k)?;
        if w.iter().any(|v| *v < 0. || !v.is_finite()) || limit == 0 {
            return Err("invalid weights or iteration budget".into());
        }
        // Positive rows are checked as BUILD candidates. Excluded rows
        // must also satisfy the same diagonal contract as a dense table.
        for (i, &a) in w.iter().enumerate() {
            if a == 0. && self.distance(i, i)? != 0. {
                return Err("expected zero diagonal".into());
            }
        }
        let mut medoids = self.build(w, k)?;
        let mut near = self.nearest(&medoids, w.len())?;
        for iterations in 1..=limit {
            let mut best = finite(crate::sum(near.iter().zip(w).map(|(r, a)| r.cost * a)))?;
            let mut improvement = None;
            for candidate in (0..w.len()).filter(|j| w[*j] > 0. && !medoids.contains(j)) {
                let col = self.column(candidate, w.len())?;
                for slot in 0..k {
                    let cost = crate::sum(near.iter().zip(&col).zip(w).map(|((r, &d), a)| {
                        let retained = if r.slot == slot { r.second } else { r.cost };
                        a * retained.min(d)
                    }));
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
                near = self.nearest(&medoids, w.len())?;
                if iterations < limit {
                    continue;
                }
                if !allow {
                    return Err("PAM did not converge within max_iter".into());
                }
            }
            let labels = near.iter().map(|r| r.slot).collect();
            let objective = finite(crate::sum(near.iter().zip(w).map(|(r, a)| r.cost * a)))?;
            return Ok(Fit {
                labels,
                objective,
                medoids,
                iterations,
                converged: Some(done),
                starts: 1,
                successes: usize::from(done),
            });
        }
        Err("invalid iteration budget".into())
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
