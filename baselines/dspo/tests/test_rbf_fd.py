"""Analytic polynomial checks for the RBF-FD value and implicit derivatives."""
from pathlib import Path
import importlib.util
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("standalone_rbffd", ROOT/"rbf_fd.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class RBFTests(unittest.TestCase):
    def test_one_dimensional_polynomial_and_derivative(self):
        x = np.linspace(0, 1, 40)
        nodes = np.column_stack((x, np.full_like(x, .5)))
        query = np.array([[.2,.5],[.7,.5]])
        values, derivative = module.RBFFD(25, 3).evaluate(nodes, (2+3*x+4*x*x)[:,None], query)
        np.testing.assert_allclose(values[:,0], 2+3*query[:,0]+4*query[:,0]**2, atol=1e-8)
        np.testing.assert_allclose(derivative[:,0,0], 3+8*query[:,0], atol=1e-8)
        np.testing.assert_allclose(derivative[:,0,1], 0, atol=1e-10)

    def test_two_dimensional_polynomial_and_derivative(self):
        nodes = np.random.default_rng(0).random((100,2))
        query = np.array([[.3,.4],[.6,.7]])
        values, derivative = module.RBFFD(50,3).evaluate(nodes,
            (nodes[:,0]**2+3*nodes[:,1])[:,None], query)
        np.testing.assert_allclose(values[:,0], query[:,0]**2+3*query[:,1], atol=1e-8)
        np.testing.assert_allclose(derivative[:,0], np.column_stack((2*query[:,0],np.full(2,3))), atol=1e-8)


if __name__ == "__main__":
    unittest.main()
