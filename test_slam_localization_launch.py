"""Localization executable selection without ROS nodes or robot connections."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).parent / "launch/slam_toolbox_localization.launch.py"
spec = importlib.util.spec_from_file_location("mapping_localization_launch_test", PATH)
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)


class LocalizationLaunchTests(unittest.TestCase):
    def executable(self, root, relative):
        path = Path(root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/false\n")
        path.chmod(0o700)
        return path

    def test_default_uses_package_rotation_fix_and_preserves_parameters(self):
        with tempfile.TemporaryDirectory() as root:
            binary = self.executable(root, "rbnx-build/slam-graph-tool/map_slam_localization_node")
            with patch.dict(os.environ, {"MAPPING_SLAM_LOCALIZATION_EXECUTABLE": ""}), patch.object(launch, "_PKG_DIR", root), patch.object(launch, "Node", side_effect=lambda **kw: kw):
                params = {"minimum_travel_heading": .15, "base_frame": "robot_base", "map_start_pose": [1., 2., .3]}
                node = launch._localization_node(params)
                self.assertEqual(node["executable"], str(binary))
                self.assertIs(node["parameters"][0], params)
                self.assertEqual(node["name"], "slam_toolbox")

    def test_missing_default_fails_before_process_creation(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ, {"MAPPING_SLAM_LOCALIZATION_EXECUTABLE": ""}), patch.object(launch, "_PKG_DIR", root), patch.object(launch, "Node") as node:
                with self.assertRaisesRegex(RuntimeError, "build_slam_graph_tool"):
                    launch._localization_node({})
                node.assert_not_called()

    def test_legacy_deployment_override_cannot_replace_package_fix(self):
        with tempfile.TemporaryDirectory() as root:
            binary = self.executable(root, "rbnx-build/slam-graph-tool/map_slam_localization_node")
            with patch.dict(os.environ, {"MAPPING_SLAM_LOCALIZATION_EXECUTABLE": "/missing/legacy-node"}), patch.object(launch, "_PKG_DIR", root), patch.object(launch, "Node", side_effect=lambda **kw: kw):
                self.assertEqual(launch._localization_node({})["executable"], str(binary))

    def test_non_executable_default_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            binary = self.executable(root, "rbnx-build/slam-graph-tool/map_slam_localization_node")
            binary.chmod(0o600)
            with patch.dict(os.environ, {"MAPPING_SLAM_LOCALIZATION_EXECUTABLE": ""}), patch.object(launch, "_PKG_DIR", root), patch.object(launch, "Node") as node:
                with self.assertRaisesRegex(RuntimeError, "build_slam_graph_tool"):
                    launch._localization_node({})
                node.assert_not_called()
