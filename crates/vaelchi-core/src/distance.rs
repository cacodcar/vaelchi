//! Closed-end DTW. Only retain earlier rows for matrix requests.
use crate::{finite, Checked, Rows};

pub fn dtw<E: From<&'static str>>(
    n: usize,
    m: usize,
    window: Option<usize>,
    matrix: bool,
    mut local: impl FnMut(usize, usize) -> Result<f64, E>,
) -> Result<Rows, E> {
    let band = window.unwrap_or(n.max(m));
    if n == 0 || m == 0 || band < n.abs_diff(m) {
        return Err("window prevents a complete alignment".into());
    }
    let mut previous = vec![f64::INFINITY; m + 1];
    previous[0] = 0.;
    let mut output = vec![];
    let mut row = vec![f64::INFINITY; m + 1];
    for i in 1..=n {
        let start = i.saturating_sub(band).max(1);
        let end = i.saturating_add(band).min(m);
        if matrix {
            row.fill(f64::INFINITY);
        }
        row[start - 1] = f64::INFINITY;
        for j in start..=end {
            let cost = local(i - 1, j - 1)?;
            if cost < 0. {
                return Err("negative distance".into());
            }
            row[j] = finite(cost + previous[j - 1].min(previous[j]).min(row[j - 1]))?;
        }
        if matrix {
            output.push(previous.clone())
        }
        std::mem::swap(&mut previous, &mut row);
    }
    if matrix {
        output.push(previous)
    } else {
        output.push(vec![previous[m]])
    }
    Ok(output)
}

pub fn path(a: &[Vec<f64>]) -> Checked<Vec<[usize; 2]>> {
    let n = a.len();
    let m = a.first().map_or(0, Vec::len);
    if n < 2
        || m < 2
        || a.iter().any(|r| r.len() != m)
        || a[0][0] != 0.
        || !a[n - 1][m - 1].is_finite()
    {
        return Err("invalid padded matrix or destination");
    }
    let band = a
        .iter()
        .enumerate()
        .flat_map(|(i, r)| {
            r.iter()
                .enumerate()
                .filter(|(_, v)| v.is_finite())
                .map(move |(j, _)| i.abs_diff(j))
        })
        .max()
        .unwrap_or(0);
    for (i, r) in a.iter().enumerate() {
        for (j, &v) in r.iter().enumerate() {
            if i == 0 && j == 0 {
                continue;
            }
            if i == 0 || j == 0 || i.abs_diff(j) > band {
                if v != f64::INFINITY {
                    return Err("invalid DTW boundary");
                }
            } else if !v.is_finite() || v < 0. {
                return Err("invalid DTW interior");
            }
        }
    }
    let (mut i, mut j) = (n - 1, m - 1);
    let mut result = vec![];
    while i > 0 && j > 0 {
        result.push([i - 1, j - 1]);
        (i, j) = [(i - 1, j - 1), (i - 1, j), (i, j - 1)]
            .into_iter()
            .min_by(|&(u, v), &(x, y)| a[u][v].total_cmp(&a[x][y]))
            .unwrap();
    }
    if i + j != 0 {
        return Err("incomplete path");
    }
    result.reverse();
    Ok(result)
}

/// Flat rows retain their feature stride. A row of f values has one step.
pub enum Metric {
    Euclidean,
    Dtw {
        features: usize,
        independent: bool,
        window: Option<usize>,
    },
}

impl Metric {
    pub fn cost(&self, x: &[f64], y: &[f64]) -> Checked<f64> {
        match *self {
            Self::Euclidean if x.len() == y.len() => finite(crate::norm(x, y)),
            Self::Euclidean => Err("incompatible observation shapes"),
            Self::Dtw {
                features,
                independent,
                window,
            } => {
                if features == 0
                    || !x.len().is_multiple_of(features)
                    || !y.len().is_multiple_of(features)
                {
                    return Err("incompatible feature counts");
                }
                let (n, m) = (x.len() / features, y.len() / features);
                if n == 1 && m == 1 && !independent {
                    return finite(crate::norm(x, y));
                }
                let mut total = 0.;
                let paths = if independent { features } else { 1 };
                for f in 0..paths {
                    let rows = dtw::<&str>(n, m, window, false, |i, j| {
                        let a = i * features;
                        let b = j * features;
                        Ok(if independent {
                            (x[a + f] - y[b + f]).abs()
                        } else {
                            crate::norm(&x[a..a + features], &y[b..b + features])
                        })
                    })?;
                    total = finite(total + rows[0][0])?;
                }
                Ok(total)
            }
        }
    }

    /// Emit directly in dense row-major or SciPy condensed order.
    pub fn pairwise(&self, x: &[Vec<f64>], condensed: bool) -> Checked<Vec<f64>> {
        crate::width(x)?;
        let n = x.len();
        let size = if condensed { n * (n - 1) / 2 } else { n * n };
        let mut out = Vec::with_capacity(size);
        for (i, r) in x.iter().enumerate() {
            for s in &x[if condensed { i + 1 } else { 0 }..] {
                out.push(self.cost(r, s)?)
            }
        }
        Ok(out)
    }
}
