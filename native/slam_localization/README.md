# Rotation-aware SLAM Toolbox localization

SLAM Toolbox 2.6.10's localization callback calls `shouldProcessScan`, whose
outer motion gate checks translation but not heading. With insufficient
translation, a turn can be discarded before scan matching. This is independent
of robot model or drive type.

This package links a small localization subclass against the installed 2.6.10
libraries. It replaces the outer callback admission rule with translation OR
normalized heading change. The configured ROS parameters `minimum_travel_distance` and
`minimum_travel_heading` are read directly in metres and radians. This avoids
the degree-returning Karto heading getter in 2.6.10. Time interval, throttle, pause, first scan/reset and
five-callback warm-up behavior remain. Gate state belongs to each node.

Matching, candidate discovery, optimization, map loading, ROS interfaces,
subscription QoS and map redraw frequency stay in the upstream implementation.
Mapping executables and RTAB-Map are not replaced. Admitting a turn does not
guarantee a correct match or absolute localization accuracy.

## Build and use

With the deployment's ROS environment sourced:

```sh
bash scripts/build_slam_graph_tool.sh
ctest --test-dir rbnx-build/slam-graph-tool -R localization_ --output-on-failure
```

The normal package Docker build and native build (when slam_toolbox is present)
include this target. The localization launch defaults to
`rbnx-build/slam-graph-tool/map_slam_localization_node`. Missing binaries produce
an explicit build error rather than silently losing the fix. Installed SLAM
Toolbox must be exactly 2.6.10; other versions require reviewing the callback
and Karto API before extending support. No files under `/opt/ros` are modified.

The default belongs to the mapping service and needs no deployment-owned
executable, robot-specific path, or extra environment setting. The previous
uncommitted external-executable hook is removed. Building alone does not
replace a running process.

## Regression coverage

Pure C++ checks cover rotation, translation, angle wrapping, pause, throttle,
minimum interval, reset, invalid poses and independent node state.
Integration checks call the installed upstream callback and the fixed
callback with identical synthetic TF/scans: upstream skips pure rotation,
while the fixed callback admits it; a second heading threshold checks that ROS configuration is honored. Matching is intercepted at `addScan`;
these tests prove admission behavior, not scan-matching accuracy. They run in
an isolated local ROS domain with no robot connections or real map inputs.

Upstream reference:
https://github.com/SteveMacenski/slam_toolbox/blob/2.6.10/src/slam_toolbox_common.cpp#L462

## Source and dependencies

The admission policy, node adapter and synthetic tests are package-owned
MulanPSL-2.0 source. No upstream implementation/template or library binary is
vendored here. Installed SLAM Toolbox/Karto are dynamically linked dependencies;
their licenses and notices remain applicable to those dependencies and to
binary distribution. This source license does not relicense those libraries.
The package source is self-contained; no deployment patches are required.

Dependency sources and notices:
- https://github.com/SteveMacenski/slam_toolbox/tree/2.6.10
- https://github.com/SteveMacenski/slam_toolbox/blob/2.6.10/LICENSE
- https://github.com/SteveMacenski/slam_toolbox/blob/2.6.10/lib/karto_sdk/src/Mapper.cpp
