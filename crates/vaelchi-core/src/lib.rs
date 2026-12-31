//! Numerical kernels. Rows are observations in step-major, feature-minor order.
pub mod distance;
pub mod fit;
pub mod pam;
pub type Rows = Vec<Vec<f64>>;
pub type Checked<T> = Result<T, &'static str>;

pub fn finite(x: f64) -> Checked<f64> {
    x.is_finite()
        .then_some(x)
        .ok_or("value outside floating-point range")
}
pub fn width(x: &[Vec<f64>]) -> Checked<usize> {
    let p = x.first().ok_or("empty data")?.len();
    if p == 0
        || x.iter()
            .any(|r| r.len() != p || r.iter().any(|v| !v.is_finite()))
    {
        return Err("expected rectangular finite observations");
    }
    Ok(p)
}
pub fn validate(x: &[Vec<f64>], w: &[f64]) -> Checked<usize> {
    let p = width(x)?;
    if x.len() != w.len()
        || w.iter().any(|v| *v < 0. || !v.is_finite())
        || finite(w.iter().sum())? <= 0.
    {
        return Err("invalid observation weights");
    }
    Ok(p)
}
pub fn norm(x: &[f64], y: &[f64]) -> f64 {
    x.iter().zip(y).fold(0f64, |d, (a, b)| d.hypot(a - b))
}
fn mean(x: &[Vec<f64>], w: &[f64]) -> Vec<f64> {
    let total: f64 = w.iter().sum();
    let mut m = vec![0.; x[0].len()];
    for (r, a) in x.iter().zip(w) {
        for (v, b) in m.iter_mut().zip(r) {
            *v += b * a;
        }
    }
    m.iter().map(|v| v / total).collect()
}
pub fn select(x: &[Vec<f64>], w: &[f64], method: &str) -> Checked<(Vec<f64>, Option<usize>)> {
    validate(x, w)?;
    let m = mean(x, w);
    if method == "centroid" {
        return Ok((m, None));
    }
    let mut best = (f64::INFINITY, 0);
    for (i, r) in x.iter().enumerate().filter(|(i, _)| w[*i] > 0.) {
        let cost = match method {
            "medoid" => x
                .iter()
                .zip(w)
                .filter(|(_, v)| **v > 0.)
                .map(|(s, v)| v * norm(r, s))
                .sum(),
            "nearest" => norm(r, &m),
            _ => return Err("unknown selector"),
        };
        if finite(cost)? < best.0 {
            best = (cost, i)
        }
    }
    Ok((x[best.1].clone(), Some(best.1)))
}

// SSE, absolute sum, signed sum, and maximum by feature.
pub fn errors(
    x: &[Vec<f64>],
    y: &[Vec<f64>],
    labels: &[usize],
    w: &[f64],
    f: usize,
) -> Checked<Rows> {
    let p = validate(x, w)?;
    if width(y)? != p
        || f == 0
        || !p.is_multiple_of(f)
        || labels.len() != x.len()
        || labels.iter().any(|&l| l >= y.len())
    {
        return Err("invalid reconstruction shape");
    }
    let mut acc = vec![[0.; 4]; f];
    for ((r, &l), &a) in x.iter().zip(labels).zip(w) {
        if a == 0. {
            continue;
        }
        for (j, (u, v)) in r.iter().zip(&y[l]).enumerate() {
            let d = v - u;
            let z = &mut acc[j % f];
            z[0] += a * d * d;
            z[1] += a * d.abs();
            z[2] += a * d;
            z[3] = d.abs().max(z[3]);
        }
    }
    let n = w.iter().sum::<f64>() * (p / f) as f64;
    let mut all = [0.; 4];
    for z in &acc {
        for j in 0..3 {
            all[j] += z[j]
        }
        all[3] = z[3].max(all[3]);
    }
    acc.push(all);
    acc.iter()
        .enumerate()
        .map(|(i, z)| {
            let count = finite(if i == f { n * f as f64 } else { n })?;
            let mse = z[0] / count;
            [z[0], mse, z[1] / count, mse.sqrt(), z[2] / count, z[3]]
                .into_iter()
                .map(finite)
                .collect()
        })
        .collect()
}

pub fn scale(rows: &mut [Vec<f64>], standard: bool) -> Checked<()> {
    width(rows)?;
    for r in rows {
        let (offset, divisor) = if standard {
            if r.iter().all(|v| *v == r[0]) {
                r.fill(0.);
                continue;
            }
            let m = r.iter().sum::<f64>() / r.len() as f64;
            let sd = (r.iter().map(|v| (v - m).powi(2)).sum::<f64>() / r.len() as f64).sqrt();
            (m, finite(sd)?)
        } else {
            let max = r.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            (
                0.,
                if max == 0. {
                    r.iter().fold(0f64, |a, b| a.max(b.abs()))
                } else {
                    max
                },
            )
        };
        for v in r {
            *v = if divisor == 0. {
                0.
            } else {
                finite((*v - offset) / divisor)?
            }
        }
    }
    Ok(())
}
