"""Regression checks for validation before any changes in OpticStudio."""

import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock, patch

from system_design.lens_builder import (
    Design,
    build_design,
    coordinate_break,
    lens,
    stop,
    validate,
)
from system_design.session import ZemaxSession, ZemaxSessionError


class PreflightTests(unittest.TestCase):
    def test_surface_names_match_sequential_order(self):
        design = Design(
            surfaces=[coordinate_break(), stop(name="pivot"), lens(50, -50, 5)],
            ray_check_at=["pivot", 5],
        )
        checked = validate(design)
        self.assertEqual(checked.prescription.stop_index, 2)
        self.assertEqual(checked.prescription.names, {
            "S1": 1, "pivot": 2, "lens front": 3, "lens back": 4, "image": 5,
        })
        self.assertEqual(checked.ray_planes, {"pivot": 2, "S5": 5})

    def test_invalid_design_never_opens_a_connection(self):
        base = Design(surfaces=[stop()])
        cases = [
            (replace(base, aperture_type="wrong"), "aperture type"),
            (replace(base, fields=[90]), "angles"),
            (replace(base, wavelengths_um=[532]), "micrometres"),
            (replace(base, primary_wavelength=1.5), "whole number"),
            (replace(base, ray_check_at=["missing"]), "no surface named"),
            (replace(base, ray_check_at=[3]), "surface number"),
            (replace(base, surfaces=[stop(), stop()]), "Only one stop"),
            (replace(base, surfaces=[coordinate_break()]), "for the stop"),
        ]
        with patch("system_design.lens_builder.ZemaxSession") as connection:
            for design, message in cases:
                with self.subTest(message=message):
                    with self.assertRaisesRegex(ValueError, message):
                        build_design(design)
            connection.assert_not_called()


class SessionTests(unittest.TestCase):
    def test_dirty_extension_lens_is_never_reset(self):
        session = ZemaxSession()
        session.zos = object()
        reset = Mock()
        session.oss = SimpleNamespace(Mode="Sequential", NeedsSave=True, new=reset)

        with self.assertRaisesRegex(ZemaxSessionError, "unsaved changes"):
            session.new()
        reset.assert_not_called()

        session.oss.NeedsSave = False
        session.new()
        reset.assert_called_once_with()

    def test_nonsequential_lens_is_never_reset(self):
        session = ZemaxSession()
        session.zos = object()
        reset = Mock()
        session.oss = SimpleNamespace(Mode="NonSequential", NeedsSave=False, new=reset)

        with self.assertRaisesRegex(ZemaxSessionError, "sequential system"):
            session.new()
        reset.assert_not_called()


if __name__ == "__main__":
    unittest.main()
