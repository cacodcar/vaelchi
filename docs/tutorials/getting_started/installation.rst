Installation
============

Vaelchi requires Python 3.12 or newer. Its runtime dependencies are NumPy,
pandas, SciPy, and scikit-learn.

Install Vaelchi from PyPI in a virtual environment:

.. code-block:: console

   python -m venv .venv
   source .venv/bin/activate
   python -m pip install vaelchi==0.4.0
   python -c "import vaelchi; print(vaelchi.__version__)"

Look for ``0.4.0``. On Windows, activate the
environment with ``.venv\Scripts\activate`` instead.

Next, :doc:`run the bicycle example <clustering>`.

Building from source
--------------------

Source builds require stable Rust and Cargo. Clone the repository and install the
optional tools:

.. code-block:: console

   git clone https://github.com/cacodcar/vaelchi.git
   cd vaelchi
   python -m pip install -e '.[test,quality,docs]'

Build distributions
-------------------

.. code-block:: console

   python -m build

This creates a source distribution and a wheel under ``dist/``. The wheel
filename depends on the Python version, operating system and CPU architecture.
Activate a matching environment and use the filename from your build.
For example, the 0.4.0 release wheel for CPython 3.12 on 64-bit Windows
(x86-64) installs with the following command.

.. code-block:: console

   python -m pip install dist/vaelchi-0.4.0-cp312-cp312-win_amd64.whl

Building distributions does not publish them.
