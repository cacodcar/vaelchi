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
pub fn width(x: &[impl AsRef<[f64]>]) -> Checked<usize> {
    let p = x.first().ok_or("empty data")?.as_ref().len();
    if p == 0
        || x.iter()
            .any(|r| r.as_ref().len() != p || r.as_ref().iter().any(|v| !v.is_finite()))
    {
        return Err("expected rectangular finite observations");
    }
    Ok(p)
}
pub fn validate(x: &[impl AsRef<[f64]>], w: &[f64]) -> Checked<usize> {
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
    if let ([a], [b]) = (x, y) {
        return (a - b).abs();
    }
    // Accumulate ordinary squared distances with a single square root.
    // Fall back to scaled hypot when squaring can lose the result.
    let squared: f64 = x.iter().zip(y).map(|(a, b)| (a - b).powi(2)).sum();
    if squared.is_finite() && squared >= f64::MIN_POSITIVE * x.len() as f64 {
        squared.sqrt()
    } else {
        x.iter().zip(y).fold(0f64, |d, (a, b)| d.hypot(a - b))
    }
}
/// Compensate for cancellation, including a small term between two large ones.
#[derive(Default, Clone, Copy)]
struct Sum {
    total: f64,
    correction: f64,
}
impl Sum {
    fn add(&mut self, v: f64) {
        let next = self.total + v;
        self.correction += if self.total.abs() >= v.abs() {
            (self.total - next) + v
        } else {
            (v - next) + self.total
        };
        self.total = next;
    }
    fn value(self) -> f64 {
        self.total + self.correction
    }
}
fn sum(values: impl Iterator<Item = f64>) -> f64 {
    let mut result = Sum::default();
    for v in values {
        result.add(v);
    }
    result.value()
}

/// Prefer the direct sum for ordinary data. Rescale before an intermediate
/// product or sum overflows, or a positive contribution underflows.
fn average(pairs: impl Iterator<Item = (f64, f64)> + Clone, mass: f64) -> Checked<f64> {
    let mut lost = false;
    let weighted = sum(pairs.clone().map(|(v, w)| {
        let product = v * w;
        lost |= product == 0. && v != 0. && w > 0.;
        product
    }));
    if !lost && weighted.is_finite() && (weighted / mass).is_finite() {
        return Ok(weighted / mass);
    }
    let scale = pairs
        .clone()
        .filter(|(_, w)| *w > 0.)
        .map(|(v, _)| v.abs())
        .fold(0., f64::max);
    if scale == 0. {
        return Ok(0.);
    }
    let normalized = sum(pairs
        .filter(|(_, w)| *w > 0.)
        .map(|(v, w)| (v / scale) * (w / mass)));
    finite(normalized.clamp(-1., 1.) * scale)
}

fn mean(x: &[impl AsRef<[f64]>], w: &[f64], members: &[usize]) -> Checked<Vec<f64>> {
    let mass = finite(sum(members.iter().map(|&i| w[i])))?;
    if mass <= 0. {
        return Err("empty cluster");
    }
    (0..x[0].as_ref().len())
        .map(|j| average(members.iter().map(|&i| (x[i].as_ref()[j], w[i])), mass))
        .collect()
}

fn memberships(labels: &[usize], w: &[f64], k: usize) -> Checked<Vec<Vec<usize>>> {
    if labels.len() != w.len() || k == 0 || k > w.len() {
        return Err("invalid partition");
    }
    let mut members = vec![vec![]; k];
    for (i, &label) in labels.iter().enumerate() {
        if label >= k {
            return Err("invalid label");
        }
        if w[i] > 0. {
            members[label].push(i)
        }
    }
    if members.iter().any(Vec::is_empty) {
        return Err("empty cluster");
    }
    Ok(members)
}

pub type Selection = (Vec<f64>, Option<usize>);

/// Select all representatives in source order with one membership pass.
pub fn represent(
    x: &[impl AsRef<[f64]>],
    w: &[f64],
    labels: &[usize],
    k: usize,
    method: &str,
) -> Checked<Vec<Selection>> {
    validate(x, w)?;
    memberships(labels, w, k)?
        .iter()
        .map(|members| select_members(x, w, members, method))
        .collect()
}

pub fn select(x: &[impl AsRef<[f64]>], w: &[f64], method: &str) -> Checked<Selection> {
    validate(x, w)?;
    let members: Vec<_> = (0..x.len()).filter(|&i| w[i] > 0.).collect();
    select_members(x, w, &members, method)
}

fn select_members(
    x: &[impl AsRef<[f64]>],
    w: &[f64],
    members: &[usize],
    method: &str,
) -> Checked<Selection> {
    let m = mean(x, w, members)?;
    if method == "centroid" {
        return Ok((m, None));
    }
    let mut best = (f64::INFINITY, 0);
    for &i in members {
        let r = x[i].as_ref();
        let cost = match method {
            "medoid" => members.iter().map(|&j| w[j] * norm(r, x[j].as_ref())).sum(),
            "nearest" => norm(r, &m),
            _ => return Err("unknown selector"),
        };
        if finite(cost)? < best.0 {
            best = (cost, i)
        }
    }
    Ok((x[best.1].as_ref().to_vec(), Some(best.1)))
}

// SSE, absolute sum, signed sum, and maximum by feature.
pub fn errors(
    x: &[impl AsRef<[f64]>],
    y: &[impl AsRef<[f64]>],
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
    let mut signed = vec![Sum::default(); f];
    for ((r, &l), &a) in x.iter().zip(labels).zip(w) {
        if a == 0. {
            continue;
        }
        for (j, (u, v)) in r.as_ref().iter().zip(y[l].as_ref()).enumerate() {
            let d = v - u;
            let z = &mut acc[j % f];
            z[0] += a * d * d;
            z[1] += a * d.abs();
            signed[j % f].add(a * d);
            z[3] = d.abs().max(z[3]);
        }
    }
    let n = w.iter().sum::<f64>() * (p / f) as f64;
    let mut all = [0.; 4];
    for (z, bias) in acc.iter_mut().zip(&signed) {
        z[2] = bias.value();
        for j in 0..2 {
            all[j] += z[j]
        }
        all[3] = z[3].max(all[3]);
    }
    all[2] = sum(signed.into_iter().map(Sum::value));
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
        let divisor = if standard {
            if r.iter().all(|v| *v == r[0]) {
                r.fill(0.);
                continue;
            }
            // Bound the residuals before squaring. This also handles opposite
            // signs near f64::MAX and deviations below sqrt(MIN_POSITIVE).
            let scale = r.iter().map(|v| v.abs()).fold(0., f64::max);
            let m = average(r.iter().map(|&v| (v, 1.)), r.len() as f64)?;
            for v in r.iter_mut() {
                let residual = *v - m;
                *v = if residual.is_finite() {
                    residual / scale
                } else {
                    *v / scale - m / scale
                };
            }
            let sd = (sum(r.iter().map(|v| v * v)) / r.len() as f64).sqrt();
            finite(sd)?
        } else {
            let max = r.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            if max == 0. {
                r.iter().fold(0f64, |a, b| a.max(b.abs()))
            } else {
                max
            }
        };
        for v in r {
            *v = if divisor == 0. {
                0.
            } else {
                finite(*v / divisor)?
            }
        }
    }
    Ok(())
}
