# 0019: Integrate sampled data by exact trapezoids

Status: implemented for the bounded v0.16 slice.

The first sampled-data quadrature operation computes the exact area under the
piecewise-linear interpolant through supplied rational coordinates and values.
It returns an ordinary guarded scalar, not a new numerical-result type. This is
not a certified estimate of the integral of an unknown underlying function, and
no convergence or error bound is claimed. Numerical quadrature for callable or
symbolic functions remains a separate future contract.

Use the existing checked vector and rational arithmetic, preserve inherited
requirements, bound input count and total rational bit size, and add no runtime
dependency. See [v0.16](../specs/v0.16.md) for the user-facing contract.
