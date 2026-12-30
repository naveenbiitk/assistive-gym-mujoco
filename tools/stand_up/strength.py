"""How strong a joint is: greatest torque at an angle and a speed, for people over 65.

Equation 9 and the mean values of Table 3 (age > 65) of PMC6820133, which gives the model of Anderson, Madigan and Nussbaum (2007).
Torques there are divided by body weight times height. Angles in rad, flexion positive, 0 standing; speed positive when the muscle shortens.
"""
import numpy as np

#                 C1     C2     C3      C4     C5     C6
TABLE = {
    'male': dict(hip_extension=(0.144, 0.896, 1.125, 1.561, 3.152, 0.477), hip_flexion=(0.101, 0.762, -0.269, 1.875, 3.819, 0.296),
                 knee_extension=(0.137, 1.310, 1.067, 1.141, 3.152, 0.386), knee_flexion=(0.069, 0.838, 0.437, 1.718, 4.476, 0.414),
                 plantar=(0.106, 1.465, 0.498, 0.490, 1.767, 0.571), dorsi=(0.029, 1.419, -0.174, 0.561, 1.558, 1.198)),
    'female': dict(hip_extension=(0.138, 0.707, 1.542, 1.613, 3.256, 0.360), hip_flexion=(0.081, 0.625, -0.422, 2.084, 4.245, 0.196),
                   knee_extension=(0.124, 1.347, 1.140, 1.066, 2.855, 0.464), knee_flexion=(0.060, 0.897, 0.445, 1.121, 2.922, 0.389),
                   plantar=(0.130, 1.305, 0.580, 0.448, 1.612, 0.393), dorsi=(0.023, 1.221, -0.369, 0.424, 1.177, 1.459))}


def most(gender, move, angle, speed, weight_height):
    """N m. ``angle``: joint flexion, rad; ``speed``: rad/s, positive when this muscle shortens; ``weight_height``: N m."""
    c1, c2, c3, c4, c5, c6 = TABLE[gender][move]
    iso = c1 * max(np.cos(np.clip(c2 * (angle - c3), -np.pi / 2, np.pi / 2)), 0.25)      # outside the measured angles the cosine would fall to nothing
    v = min(abs(speed), 0.98 * c5)
    fall = max((2 * c4 * c5 + v * (c5 - 3 * c4)) / (2 * c4 * c5 + v * (2 * c5 - 4 * c4)), 0.05)
    if speed < 0:                                                      # the muscle is stretched while it pulls: stronger, at most 1.4 times
        fall = min(max(fall * (1 + c6 * v), 1.0), 1.4)
    return float(iso * fall * weight_height)
