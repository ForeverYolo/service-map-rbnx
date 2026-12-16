from unittest.mock import patch
from mapping_rbnx import map_ops


def test_working_grid_visible_without_checkpoint_parent():
    baseline = object()
    for mode, expected in [('localization', baseline), ('mapping', None)]:
        with patch.object(map_ops, '_SLAM_REENTRY', {'mode':'mapping', 'baseline':baseline}), patch.object(map_ops.lifecycle, 'current', return_value={'mode':mode}):
            assert map_ops.checkpoint_restore_preview_grid() is expected

