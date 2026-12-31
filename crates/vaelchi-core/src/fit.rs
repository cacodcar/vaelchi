//! Weighted Lloyd iterations and adjacent Ward merging.
use crate::{finite, norm, validate, Checked, Rows};

#[derive(Debug)]
pub struct Fit {
    pub labels: Vec<usize>,
    pub objective: f64,
    pub medoids: Vec<usize>,
    pub iterations: usize,
    pub converged: Option<bool>,
    pub starts: usize,
    pub successes: usize,
}

pub fn check(w: &[f64], k: usize) -> Checked<()> {
    if k == 0 || w.iter().filter(|&&a| a > 0.).count() < k {
        return Err("need k positive-weight observations");
    }
    Ok(())
}
fn means(x: &[Vec<f64>], w: &[f64], labels: &[usize], k: usize) -> Checked<Rows> {
    crate::memberships(labels, w, k)?
        .iter()
        .map(|members| crate::mean(x, w, members))
        .collect()
}
fn sse(x: &[Vec<f64>], w: &[f64], labels: &[usize], means: &[Vec<f64>]) -> Checked<f64> {
    finite(
        x.iter()
            .zip(w)
            .zip(labels)
            .filter(|((_, a), _)| **a > 0.)
            .map(|((r, a), &l)| {
                let d = norm(r, &means[l]);
                a * d * d
            })
            .sum(),
    )
}
fn initial(x: &[Vec<f64>], w: &[f64], draws: &[f64]) -> Checked<Rows> {
    let mut centers = Rows::new();
    let mut nearest = vec![f64::INFINITY; w.len()];
    let mut costs = w.to_vec();
    for &u in draws {
        let total = finite(costs.iter().sum())?;
        if total == 0. {
            return Err("fewer than k distinct positive-weight profiles");
        }
        let mut left = u * total;
        let i = costs
            .iter()
            .position(|&a| {
                left -= a;
                left < 0.
            })
            .or_else(|| costs.iter().rposition(|a| *a > 0.))
            .ok_or("invalid initialization")?;
        centers.push(x[i].clone());
        if centers.len() == draws.len() {
            break;
        }
        // Normalize distances before squaring. Sampling probabilities
        // are unchanged and distinct tiny profiles remain distinguishable.
        let mut scale = 0f64;
        for (j, r) in x.iter().enumerate() {
            if w[j] > 0. {
                nearest[j] = nearest[j].min(norm(r, &x[i]));
                scale = scale.max(nearest[j]);
            }
        }
        if finite(scale)? == 0. {
            return Err("fewer than k distinct positive-weight profiles");
        }
        for j in 0..w.len() {
            if w[j] > 0. {
                let d = nearest[j] / scale;
                costs[j] = w[j] * d * d;
            }
        }
    }
    Ok(centers)
}
fn lloyd(x: &[Vec<f64>], w: &[f64], mut centers: Rows, limit: usize, tol: f64) -> Checked<Fit> {
    let mut previous = vec![];
    for iterations in 1..=limit {
        let labels: Vec<_> = x
            .iter()
            .map(|r| {
                centers
                    .iter()
                    .enumerate()
                    .map(|(i, m)| (i, norm(r, m)))
                    .min_by(|a, b| a.1.total_cmp(&b.1))
                    .unwrap()
                    .0
            })
            .collect();
        let next = means(x, w, &labels, centers.len())?;
        let shift = centers
            .iter()
            .zip(&next)
            .fold(0f64, |s, (a, b)| s.hypot(norm(a, b)));
        let size = centers.iter().flatten().fold(0f64, |s, &v| s.hypot(v));
        let done = labels == previous || finite(shift)? <= finite(tol * size.max(1.))?;
        if done || iterations == limit {
            let objective = sse(x, w, &labels, &next)?;
            return Ok(Fit {
                labels,
                objective,
                iterations,
                converged: Some(done),
                medoids: vec![],
                starts: 1,
                successes: usize::from(done),
            });
        }
        previous = labels;
        centers = next;
    }
    Err("max_iter must be positive")
}
fn choose(runs: impl Iterator<Item = Checked<Fit>>, allow: bool) -> Checked<Fit> {
    let mut best: Option<Fit> = None;
    let (mut starts, mut successes) = (0, 0);
    let mut failure = "no valid starts";
    let mut exhausted = false;
    for run in runs {
        starts += 1;
        let candidate = match run {
            Ok(f) => f,
            Err(e) => {
                failure = e;
                continue;
            }
        };
        if candidate.converged == Some(true) {
            successes += 1
        } else if !allow {
            exhausted = true;
            continue;
        }
        if best.as_ref().is_none_or(|b| {
            candidate.objective < b.objective
                || (candidate.objective == b.objective && candidate.converged > b.converged)
        }) {
            best = Some(candidate);
        }
    }
    let mut fit = best.ok_or(if exhausted {
        "no converged start within max_iter"
    } else {
        failure
    })?;
    fit.starts = starts;
    fit.successes = successes;
    Ok(fit)
}
pub fn kmeans(
    x: &[Vec<f64>],
    w: &[f64],
    draws: &[Vec<f64>],
    limit: usize,
    tol: f64,
    allow: bool,
) -> Checked<Fit> {
    validate(x, w)?;
    check(w, crate::width(draws)?)?;
    if tol < 0. || !tol.is_finite() {
        return Err("invalid tolerance");
    }
    choose(
        draws
            .iter()
            .map(|u| lloyd(x, w, initial(x, w, u)?, limit, tol)),
        allow,
    )
}
struct Block {
    start: usize,
    mass: f64,
    center: Vec<f64>,
}
impl Block {
    fn cost(&self, b: &Self) -> f64 {
        // The square root orders Ward increases without squaring the
        // distance. Divide the larger mass to keep the ratio in [0.5, 1].
        let small = self.mass.min(b.mass);
        let large = self.mass.max(b.mass);
        small.sqrt() * (large / (small + large)).sqrt() * norm(&self.center, &b.center)
    }
    fn merge(&mut self, b: Self) -> Checked<()> {
        let sum = self.mass + b.mass;
        for (a, v) in self.center.iter_mut().zip(b.center) {
            *a = crate::average([(*a, self.mass), (v, b.mass)].into_iter(), sum)?;
        }
        self.mass = sum;
        Ok(())
    }
}
pub fn ward(x: &[Vec<f64>], w: &[f64], k: usize) -> Checked<Fit> {
    validate(x, w)?;
    check(w, k)?;
    let positive: Vec<_> = (0..w.len()).filter(|&i| w[i] > 0.).collect();
    let mut blocks: Vec<_> = positive
        .iter()
        .map(|&i| Block {
            start: i,
            mass: w[i],
            center: x[i].clone(),
        })
        .collect();
    while blocks.len() > k {
        let (i, cost) = blocks
            .windows(2)
            .enumerate()
            .map(|(i, b)| (i, b[0].cost(&b[1])))
            .min_by(|a, b| a.1.total_cmp(&b.1))
            .unwrap();
        finite(cost)?;
        let right = blocks.remove(i + 1);
        blocks[i].merge(right)?;
    }
    let mut nearest = 0;
    let labels: Vec<_> = (0..x.len())
        .map(|i| {
            while nearest + 1 < positive.len()
                && i.abs_diff(positive[nearest + 1]) < i.abs_diff(positive[nearest])
            {
                nearest += 1
            }
            blocks.partition_point(|b| b.start <= positive[nearest]) - 1
        })
        .collect();
    let objective = sse(x, w, &labels, &means(x, w, &labels, k)?)?;
    Ok(Fit {
        labels,
        objective,
        medoids: vec![],
        iterations: positive.len() - k,
        converged: None,
        starts: 0,
        successes: 0,
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn restart_order() {
        let x: Rows = [0., 1., 4., 7., 8., 13.].map(|v| vec![v]).to_vec();
        let run = |a, b| lloyd(&x, &[1.; 6], vec![vec![a], vec![b]], 2, 0.);
        let a = run(4., 13.).unwrap();
        assert_eq!(
            (a.iterations, a.objective, a.converged),
            (1, 50., Some(true))
        );
        let b = run(0., 1.).unwrap();
        assert_eq!(
            (b.iterations, b.objective, b.converged),
            (2, 42.5, Some(false))
        );
        for reverse in [false, true] {
            for tie in [false, true] {
                for allow in [false, true] {
                    let mut runs = [run(4., 13.), run(0., 1.)];
                    if tie {
                        runs[1].as_mut().unwrap().objective = 50.
                    }
                    if reverse {
                        runs.reverse()
                    }
                    let f = choose(runs.into_iter(), allow).unwrap();
                    assert_eq!(f.converged, Some(tie || !allow));
                    assert_eq!(f.successes, 1);
                }
            }
        }
        assert!(choose([run(0., 1.)].into_iter(), false).is_err());
        assert!(choose([Err("invalid")].into_iter(), true).is_err());
    }
}
