//! Python boundary. All data crossing into the kernels is scoped to one call.
use pyo3::{exceptions::PyValueError, prelude::*};
use vaelchi_core::{self as core, finite, fit, norm, width, Rows};

#[pyfunction]
fn euclidean(x: Vec<f64>, y: Vec<f64>) -> PyResult<f64> {
    if x.is_empty() || x.len() != y.len() {
        return Err(PyValueError::new_err("expected matching nonempty vectors"));
    }
    finite(norm(&x, &y)).map_err(PyValueError::new_err)
}
#[pyfunction]
fn scale(mut x: Rows, standard: bool) -> PyResult<Rows> {
    core::scale(&mut x, standard).map_err(PyValueError::new_err)?;
    Ok(x)
}
#[pyfunction]
fn select(x: Rows, w: Vec<f64>, method: &str) -> PyResult<(Vec<f64>, Option<usize>)> {
    core::select(&x, &w, method).map_err(PyValueError::new_err)
}
#[pyfunction]
fn errors(x: Rows, y: Rows, labels: Vec<usize>, w: Vec<f64>, features: usize) -> PyResult<Rows> {
    core::errors(&x, &y, &labels, &w, features).map_err(PyValueError::new_err)
}
type Output = (
    Vec<usize>,
    f64,
    Vec<usize>,
    usize,
    Option<bool>,
    usize,
    usize,
);
fn output(f: core::Checked<fit::Fit>) -> PyResult<Output> {
    let f = f.map_err(PyValueError::new_err)?;
    Ok((
        f.labels,
        f.objective,
        f.medoids,
        f.iterations,
        f.converged,
        f.starts,
        f.successes,
    ))
}
#[pyfunction]
fn kmeans(
    x: Rows,
    w: Vec<f64>,
    draws: Rows,
    limit: usize,
    tol: f64,
    allow: bool,
) -> PyResult<Output> {
    output(fit::kmeans(&x, &w, &draws, limit, tol, allow))
}
#[pyfunction]
fn ward(x: Rows, w: Vec<f64>, k: usize) -> PyResult<Output> {
    output(fit::ward(&x, &w, k))
}
#[pyfunction]
fn pam(
    values: Vec<f64>,
    rows: Vec<usize>,
    n: usize,
    w: Vec<f64>,
    k: usize,
    limit: usize,
    allow: bool,
) -> PyResult<Output> {
    output(
        core::pam::Costs {
            values: &values,
            rows: &rows,
            n,
        }
        .fit(&w, k, limit, allow),
    )
}
#[pyfunction]
fn pairwise(x: Rows, condensed: bool) -> PyResult<Vec<f64>> {
    width(&x).map_err(PyValueError::new_err)?;
    let mut result = vec![];
    for (i, r) in x.iter().enumerate() {
        let start = if condensed { i + 1 } else { 0 };
        for s in &x[start..] {
            result.push(finite(norm(r, s)).map_err(PyValueError::new_err)?)
        }
    }
    Ok(result)
}
struct Error(PyErr);
impl From<&'static str> for Error {
    fn from(s: &'static str) -> Self {
        Self(PyValueError::new_err(s))
    }
}
#[pyfunction]
#[pyo3(signature=(x,y,window,matrix,callback))]
fn dtw(
    x: Rows,
    y: Rows,
    window: Option<usize>,
    matrix: bool,
    callback: Option<&Bound<'_, PyAny>>,
) -> PyResult<Rows> {
    if width(&x).map_err(PyValueError::new_err)? != width(&y).map_err(PyValueError::new_err)? {
        return Err(PyValueError::new_err("different feature counts"));
    }
    core::distance::dtw(x.len(), y.len(), window, matrix, |i, j| {
        if let Some(f) = callback {
            f.call1((i, j)).and_then(|v| v.extract()).map_err(Error)
        } else {
            Ok(norm(&x[i], &y[j]))
        }
    })
    .map_err(|e| e.0)
}
#[pyfunction]
fn path(a: Rows) -> PyResult<Vec<[usize; 2]>> {
    core::distance::path(&a).map_err(PyValueError::new_err)
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(euclidean, m)?)?;
    m.add_function(wrap_pyfunction!(scale, m)?)?;
    m.add_function(wrap_pyfunction!(select, m)?)?;
    m.add_function(wrap_pyfunction!(errors, m)?)?;
    m.add_function(wrap_pyfunction!(ward, m)?)?;
    m.add_function(wrap_pyfunction!(kmeans, m)?)?;
    m.add_function(wrap_pyfunction!(pam, m)?)?;
    m.add_function(wrap_pyfunction!(pairwise, m)?)?;
    m.add_function(wrap_pyfunction!(dtw, m)?)?;
    m.add_function(wrap_pyfunction!(path, m)?)?;
    Ok(())
}
