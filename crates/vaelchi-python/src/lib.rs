//! Python boundary. All data crossing into the kernels is scoped to one call.
use numpy::{IntoPyArray, PyArray1, PyReadonlyArray1, PyReadonlyArray2, PyUntypedArrayMethods};
use pyo3::{exceptions::PyValueError, prelude::*};
use vaelchi_core::{self as core, finite, fit, norm, width, Rows};
use vaelchi_core::{distance::Metric, pam::Dissimilarity};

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
// Python normalizes strides before calling. Keep the GIL and never
// call Python while borrowing these slices.
fn rows<'a>(x: &'a PyReadonlyArray2<'_, f64>) -> PyResult<Vec<&'a [f64]>> {
    let width = x.shape()[1];
    if width == 0 || !x.is_c_contiguous() {
        return Err(PyValueError::new_err("expected contiguous observations"));
    }
    Ok(x.as_slice()?.chunks_exact(width).collect())
}

#[pyfunction]
fn represent(
    x: PyReadonlyArray2<'_, f64>,
    w: Vec<f64>,
    labels: Vec<usize>,
    k: usize,
    method: &str,
) -> PyResult<Vec<core::Selection>> {
    core::represent(&rows(&x)?, &w, &labels, k, method).map_err(PyValueError::new_err)
}

#[pyfunction]
fn errors(
    x: PyReadonlyArray2<'_, f64>,
    y: PyReadonlyArray2<'_, f64>,
    labels: Vec<usize>,
    w: Vec<f64>,
    features: usize,
) -> PyResult<Rows> {
    core::errors(&rows(&x)?, &rows(&y)?, &labels, &w, features).map_err(PyValueError::new_err)
}

pyo3::create_exception!(_native, FitError, PyValueError);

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
    let f = f.map_err(FitError::new_err)?;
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
    values: PyReadonlyArray1<'_, f64>,
    rows: Vec<usize>,
    n: usize,
    w: Vec<f64>,
    k: usize,
    limit: usize,
    allow: bool,
) -> PyResult<Output> {
    output(
        core::pam::Costs {
            values: values.as_slice()?,
            rows: &rows,
            n,
        }
        .fit(&w, k, limit, allow),
    )
}
type Config = (usize, bool, Option<usize>);

fn metric((features, independent, window): Config) -> Metric {
    if features == 0 {
        Metric::Euclidean
    } else {
        Metric::Dtw {
            features,
            independent,
            window,
        }
    }
}

#[pyfunction]
#[pyo3(signature=(x,condensed,config=(0, false, None)))]
fn pairwise<'py>(
    py: Python<'py>,
    x: Rows,
    condensed: bool,
    config: Config,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let costs = metric(config)
        .pairwise(&x, condensed)
        .map_err(PyValueError::new_err)?;
    Ok(costs.into_pyarray(py))
}

#[pyfunction]
fn alignment_cost(x: Vec<f64>, y: Vec<f64>, config: Config) -> PyResult<f64> {
    metric(config).cost(&x, &y).map_err(PyValueError::new_err)
}

#[pyfunction]
#[pyo3(signature=(x,w,k,limit,allow,config,callback))]
fn pam_direct(
    x: Rows,
    w: Vec<f64>,
    k: usize,
    limit: usize,
    allow: bool,
    config: Config,
    callback: Option<&Bound<'_, PyAny>>,
) -> PyResult<Output> {
    core::validate(&x, &w).map_err(FitError::new_err)?;
    if let Some(f) = callback {
        let local = |i: usize, j: usize| {
            f.call1((i, j))
                .and_then(|v| v.extract::<f64>())
                .map_err(Error)
        };
        let fit = local.solve(&w, k, limit, allow).map_err(|e| e.0)?;
        output(Ok(fit))
    } else {
        let metric = metric(config);
        let local = |i: usize, j: usize| metric.cost(&x[i], &x[j]);
        output(local.solve(&w, k, limit, allow))
    }
}
struct Error(PyErr);
impl From<&'static str> for Error {
    fn from(s: &'static str) -> Self {
        Self(FitError::new_err(s))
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

// Keep borrowed NumPy buffers under the GIL on free-threaded Python too.
#[pymodule(gil_used = true)]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("FitError", m.py().get_type::<FitError>())?;
    m.add_function(wrap_pyfunction!(represent, m)?)?;
    m.add_function(wrap_pyfunction!(alignment_cost, m)?)?;
    m.add_function(wrap_pyfunction!(pam_direct, m)?)?;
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
