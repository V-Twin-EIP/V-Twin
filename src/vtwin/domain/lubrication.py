"""SI records for an illustrative, rigid, steady linear slider bearing."""

from dataclasses import dataclass

from vtwin.domain.numerics import FloatArray


@dataclass(frozen=True)
class Wedge:
    """Prescribed film: h(x) = outlet_film_m + inlet_rise_m * (1 - x / length_m)."""

    length_m: float
    width_m: float
    viscosity_pa_s: float
    sliding_speed_m_s: float
    outlet_film_m: float
    inlet_rise_m: float


@dataclass(frozen=True)
class LubricationResult:
    """Gauge pressure and signed resisting traction on the moving lower wall.

    Film thickness is an input to the field solve. Only balance_load determines
    outlet_film_m from an applied load, conditional on all other prescribed inputs.
    """

    wedge: Wedge
    x_m: FloatArray
    film_m: FloatArray
    pressure_pa: FloatArray
    couette_shear_pa: FloatArray
    moving_wall_resisting_shear_pa: FloatArray
    flow_per_width_m2_s: FloatArray  # At cell faces, one fewer than nodal quantities.
    supported_load_n: float
    couette_friction_n: float
    moving_wall_friction_n: float
